# 架构与关键实现

本文说明 Sandy 的运行链路、模块边界，以及几个「看起来可以偷懒但故意没偷懒」的设计。

---

## 1. 一次请求的完整链路

```text
POST /chat
  │
  ├─ Pydantic 校验 ChatRequest（长度上限、字段白名单）
  │
  ├─ retrieve_case(user_input)          ~1–6 ms
  │    ├─ 读取 knowledge/cases.json
  │    ├─ 对每个案例算分：中文二元组交集数 + 关键词命中 ×10
  │    └─ 最高分 < MIN_CASE_SCORE(8) 视为未命中，返回 None
  │
  ├─ classify_intent(user_input)        规则分流
  │    ├─ 含「代码/脚本/宏/自动化」→ code
  │    ├─ 含「解释/是什么/规则/流程」→ text
  │    ├─ 两类都含 → hybrid
  │    └─ 含动作词（填写/统计/导入…）→ code，否则 text
  │
  ├─ 分支 A：text  → text_prompt → 流式生成 → done
  │
  └─ 分支 B：code / hybrid
       ├─ planner_prompt(system + 宏清单 + 案例 + 历史 + 需求)
       ├─ llm.stream_generate(temperature=0.0, max_tokens=1600)
       ├─ extract_json（容错：先找 ```json 围栏，再截取首个 { 到末个 }）
       ├─ 失败 → fallback.build_fallback_plan(案例的 fallback_plan)
       ├─ missing_inputs 非空 → 推 need_info，前端补参
       ├─ generate_code(plan)
       │    ├─ plan.py 校验：宏是否白名单、必填参数、引用顺序、越权代码
       │    └─ assembler.py 按模板确定性拼装
       ├─ PlanError → 再一次降级到案例计划
       └─ done（code + 说明 + plan + timing）
```

耗时被拆成四段分别上报：`retrieval_ms`、`first_token_ms`、`model_ms`、`assembly_ms`。这样瓶颈在哪一眼可见，而不是只有一个总耗时。

---

## 2. 模块职责边界

| 模块 | 只负责 | 明确不做 |
|---|---|---|
| `backend/main.py` | 路由、SSE、编排、提示词拼装 | 不实现宏逻辑，不拼代码 |
| `backend/llm.py` | 流式调用 + 首字/空闲超时 | 不解析业务、不管降级 |
| `backend/fallback.py` | 用案例固定计划做降级 | 不调模型 |
| `atomic-core/plan.py` | 校验计划的合法性与安全性 | 不生成代码 |
| `atomic-core/assembler.py` | 把合法计划拼成代码 | 不做业务判断 |
| `atomic-core/macros.py` | 每个宏的代码模板 | 不认识具体业务 |
| `atomic-core/chatbox.py` | 对外唯一入口 `generate_code()` | 不读文件、不执行 |

**为什么 `chatbox.py` 只暴露一个函数**：调用方（后端、CLI、测试）不应该知道校验和组装的分工。统一入口让「校验 → 组装」永远成对出现，避免只组装不校验。

---

## 3. 案例检索的打分

不是接向量库，而是一个可解释的轻量打分：

```python
# 中文按二元组切，英文数字按字符保留，做交集计数
def grams(text):
    compact = "".join(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", text.lower()))
    return {compact[i:i+2] for i in range(max(0, len(compact)-1))}

score = len(grams(query) & grams(haystack))     # 字面重合度
score += sum(10 for w in keywords if w in query) # 关键词强命中，权重高
```

**为什么不用余弦相似度**：案例只有几十条，业务词高度集中（「日报」「集运」「风场」），二元组 + 关键词加权已经能稳定命中，且**完全可解释**——能说清「为什么命中这条」。等案例量到几千条、表达变体变多时再引入向量召回，那时才有必要。

**阈值 `MIN_CASE_SCORE = 8`** 的作用：宁可判「没命中」，也不要拿一条不相干的案例去误导规划。误命中比不命中更危险。

---

## 4. 为什么代码必须由后端拼装

模型输出的是**计划**，不是**代码**：

```json
{
  "steps": [
    { "id": "s1", "macro": "date.resolve", "params": {"expression": "今日"} },
    { "id": "s2", "macro": "excel.read_table",
      "params": {"path": "{{INPUT_PATH}}", "sheet": "运行日志"} },
    { "id": "s3", "macro": "transform.filter",
      "params": {"rows": "$s2.rows", "conditions": [{"field":"停机类别","op":"eq","value":"故障"}]} },
    { "id": "s4", "macro": "transform.aggregate",
      "params": {"rows": "$s3.rows", "operations": {"次数":{"op":"count"},"时长":{"op":"sum","field":"停机时长"}}}},
    { "id": "s5", "macro": "validate.output", "params": {"path": "{{OUTPUT_PATH}}" } }
  ]
}
```

这段 JSON 会被 `plan.py` 逐项检查：

1. `macro` 是否在 `registry/macros.json` 白名单里 —— 不在直接拒绝（防越权）。
2. 必填参数是否齐全、类型是否对 —— 缺参拒绝。
3. `$s2.rows` 这类引用是否指向**前面**的步骤 —— 引用错序拒绝（防止执行时拿不到数据）。
4. 参数里是否夹带 `import`、`os.system`、`eval` 之类的代码片段 —— 拒绝（防模型偷偷塞代码）。

全部通过后，`assembler.py` 才按 `macros.py` 里的模板拼装。**同一份计划永远产出同一份代码**，这是可复现性的来源。

---

## 5. 三层降级

```text
模型规划 ──成功──> 校验通过 ──> 组装 ──> 输出
   │                │
   │                └─校验失败─> 用案例 fallback_plan 重新组装（只降一次，防死循环）
   │
   └─超时/异常/JSON 不合法──> 用案例 fallback_plan 组装
                                   │
                                   └─案例也没有─> 明确报错，不瞎编
```

`planner_source` 会记录本次走的是 `model`、`case-rule-fallback` 还是 `case-text-fallback`。这个字段的意义是**让「模型到底有没有在工作」变成可量化指标**——如果降级占比长期偏高，说明提示词或宏库需要改，而不是模型不行。

---

## 6. 超时设计

`llm.py` 用后台线程拉流 + 队列消费，设置两个超时：

- `FIRST_TOKEN_TIMEOUT = 120s`：首字等待上限。
- `IDLE_TIMEOUT = 120s`：两个增量之间的等待上限。

**为什么不直接用 `urlopen(timeout=)`**：那个超时只覆盖连接和单次读，模型「连上了但一直不吐字」的情况抓不住。用队列 + `get(timeout=)` 才能精确区分「首字超时」和「中途卡住」，并给出不同的错误文案。

---

## 7. 前端与 SSE

`useChat.js` 用 `fetch` + `ReadableStream` 手工解析 SSE（不用 `EventSource`，因为要 POST + 自定义 body）。按 `\n\n` 分帧、去 `data: ` 前缀、逐事件 dispatch 到对应处理函数。

- `step` 驱动左侧时间线，`status=running` 时显示进行中。
- `delta` 追加到当前消息，做打字机。
- `timing` 折叠成「性能」小面板。
- `notice` 用横幅提示「本次为降级结果」——**降级必须让用户看见**，否则他会以为模型真的规划对了。

---

## 8. 可扩展点

| 想加什么 | 改哪里 |
|---|---|
| 新增一种原子能力 | `registry/macros.json` 加定义 + `macros.py` 加模板 + 单测 |
| 换模型/加模型路由 | `config.py` 的 `PLANNER_*` 覆盖项 |
| 换意图分类为模型分类 | `main.py` 的 `classify_intent`，保持返回 `text/code/hybrid` 契约不变 |
| 案例检索升级为向量召回 | `retrieve_case`，保持返回 `(case, score)` 契约不变 |
| 加多轮工具调用 | `main.py` 的 `stream()` 内循环，SSE 事件协议不用动 |
