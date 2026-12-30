# Sandy · 原子宏平台

> 用自然语言描述一段重复的办公流程，得到一个**可以直接复制去跑**的 Python 脚本。
> 大模型只负责「把需求拆成步骤」，**代码由后端从白名单宏确定性拼装**——不让模型写代码，是这套方案最核心的设计。

![status](https://img.shields.io/badge/status-portfolio_demo-0FDC78)
![python](https://img.shields.io/badge/Python-3.10+-3776AB)
![fastapi](https://img.shields.io/badge/FastAPI-0.110+-009688)
![vue](https://img.shields.io/badge/Vue-3.4-42B883)

---

## 一、这个项目解决什么问题

工业/能源类岗位上有大量「同一份 Excel、同样的取数、同样的填报」的重复流程：读日报表、筛出故障记录、汇总发电量、填到模板里、再上传到集团网站。

这类流程以前有两种做法，都不理想：

| 做法 | 问题 |
|---|---|
| 人工操作 | 慢、易错、换人就要重新教 |
| 让大模型直接写代码 | 生成的代码不可控，改一个字段就可能跑崩，且无法审计 |

**Sandy 的第三条路**：把「动作」固化成一批经过验证的**原子宏**，让模型只做「选宏 + 填参数 + 排顺序」，代码由后端按模板确定性拼装。这样既有自然语言的灵活性，又有工程上的确定性。

```text
用户：分析今日风电日志，筛选停机类别为故障的记录，统计故障次数和总停机时长
  ↓
模型只输出 JSON 计划（不写代码）
  {"steps":[{"macro":"date.resolve"},{"macro":"excel.read_table"},
            {"macro":"transform.filter"},{"macro":"transform.aggregate"},
            {"macro":"validate.output"}]}
  ↓
后端校验 + 从宏库取模板 + 确定性组装
  ↓
输出可复制的完整 Python 脚本（路径等用占位符，由使用者替换）
```

---

## 二、核心设计取舍

### 1. 模型不准写代码，只能选宏

`atomic-core/registry/macros.json` 是一份**白名单**：模型只能从中选 `macro`、填参数、用 `$s2.rows` 这种引用串起步骤间数据。代码形如 `import`、函数定义、依赖配置一律拒绝。

**收益**：生成结果可预测、可审计、可复现（同一计划永远产出同一份代码），出问题能精确定位到「哪个宏的哪个参数」。

### 2. 一个宏只做一件可独立验证的事

`date.resolve`、`excel.read_table`、`transform.filter`、`transform.aggregate`、`excel.write_cells`……每个宏都短小、可单独测试、可重试。读、算、写、传被彻底拆开，任何一步失败都能单独定位，而不是一个 200 行脚本整体崩掉。

### 3. 三层降级，保证「模型挂了也能出活」

| 层级 | 触发条件 | 行为 |
|---|---|---|
| 模型规划 | 正常 | 模型输出 JSON 计划 |
| 宏校验失败降级 | 计划里有未知宏 / 缺参 / 引用错序 | 改用命中案例的固定计划 |
| 模型不可用降级 | 超时 / 接口异常 | 直接按案例的 `fallback_plan` 组装 |

`test-results.json` 里 `planner_source` 字段就是用来**度量这三层各占多少**的——如果 90% 都是 fallback，说明模型其实没在干活，需要回去调提示词。

### 4. 平台不碰用户文件

服务端只做规划与代码生成，**不读取、不上传、不执行**用户的 Excel 和日志。路径和文件名只作为字符串写进生成代码的占位符（`{{INPUT_PATH}}` 等），由使用者在自己的环境里替换后运行。这样把「数据安全」和「执行风险」都挡在了平台之外。

---

## 三、架构

```text
┌──────────────────────────────────────────────────────────────┐
│  Vue 3 + Vite  前端                                          │
│  对话区 / 代码块 / 思考过程折叠 / 侧边栏 / 参数补全            │
└───────────────────────────┬──────────────────────────────────┘
                            │ POST /chat  (SSE 流式)
┌───────────────────────────▼──────────────────────────────────┐
│  FastAPI 后端  backend/main.py                                │
│                                                              │
│  ① 意图分流 classify_intent   → text / code / hybrid          │
│  ② 案例检索 retrieve_case     → 结构化关键词打分，Top1+阈值   │
│  ③ 规划 planner_prompt        → 拼系统提示词 + 宏清单 + 案例  │
│  ④ 解析 extract_json          → 容错提取 JSON 计划            │
│  ⑤ 校验/降级 fallback         → 案例固定计划兜底              │
│  ⑥ 组装 generate_code         → atomic-core 确定性拼装        │
└───────────────────────────┬──────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────┐
│  atomic-core 原子宏引擎                                       │
│  registry/macros.json     宏白名单与参数契约                  │
│  registry/plan.schema.json 计划 JSON Schema                  │
│  prompts/planner_system.md 规划提示词（禁止输出代码）          │
│  sandy_atomic/plan.py      校验：未知宏/缺参/越权/引用错序      │
│  sandy_atomic/assembler.py 确定性代码组装                     │
│  sandy_atomic/macros.py    13 个原子宏的代码模板               │
│  sandy_atomic/chatbox.py   对外入口 generate_code()           │
└──────────────────────────────────────────────────────────────┘
                            │
                     knowledge/cases.json  结构化案例库
```

### SSE 事件协议

`POST /chat` 返回 `text/event-stream`，事件类型：

| 事件 | 含义 | 前端处理 |
|---|---|---|
| `step` | 阶段进度（理解需求 / 检索 / 规划 / 组装） | 渲染成时间线，`status=running` 时打转 |
| `delta` | 正文增量 | 打字机追加 |
| `notice` | 降级提示（模型超时、校验失败） | 顶部横幅 |
| `need_info` | 缺少必要参数 | 弹出补全表单 |
| `timing` | 分段耗时 | 折叠显示性能指标 |
| `done` | 最终结果（代码 + 说明 + 计划） | 渲染代码块 |
| `error` | 失败 | 错误态 + 重试 |

`timing` 会给出 `retrieval_ms / first_token_ms / model_ms / assembly_ms / total_ms`，用于定位瓶颈是检索、模型还是组装。

---

## 四、快速开始

### 1. 后端

```bash
cd backend
pip install -r requirements.txt

# 配置模型（任一 OpenAI 兼容服务）
cp .env.example .env
# 编辑 .env，填入 OPENAI_BASE_URL / OPENAI_API_KEY / LLM_MODEL

cd ..
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

启动后：`http://127.0.0.1:8000/docs` 是 Swagger 文档，`/health` 返回当前模式。

### 2. 前端

```bash
npm install
npm run dev      # http://127.0.0.1:5173
```

Vite 已配好代理，`/chat`、`/skills`、`/models`、`/health` 会转发到 `127.0.0.1:8000`，前端无需硬编码后端地址。

### 3. 不启模型也能跑：直接验证宏引擎

```bash
python -m sandy_atomic.cli validate atomic-core/examples/wind_log_analysis.json
python -m sandy_atomic.cli render   atomic-core/examples/wind_log_analysis.json
python -m unittest discover -s atomic-core/tests -v
```

这一步完全离线，用来验证「计划 → 代码」这条确定性链路。

---

## 五、接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 服务信息 |
| GET | `/health` | 健康检查，返回当前模式与检索策略 |
| GET | `/models` | 可用模型列表（不返回密钥，只返回是否已配置） |
| GET | `/skills` | 返回宏白名单（前端「能力」面板用） |
| POST | `/chat` | 主接口，SSE 流式返回 |

请求体示例：

```json
{
  "conversation_id": "c-001",
  "user_input": "分析今日风电日志，筛选停机类别为故障的记录，统计故障次数和总停机时长",
  "params": {},
  "rules": [],
  "history": [
    { "role": "user", "content": "先说说这份日志有哪些表" },
    { "role": "assistant", "content": "..." }
  ]
}
```

---

## 六、目录结构

```text
.
├── backend/                  FastAPI 服务
│   ├── main.py               路由、SSE、意图分流、检索、规划编排
│   ├── llm.py                OpenAI 兼容流式调用（带首字硬超时）
│   ├── fallback.py           案例固定计划降级
│   ├── config.py             环境变量配置（不含任何密钥默认值）
│   └── .env.example
├── src/                      Vue 3 前端
│   ├── components/           对话区、代码块、思考过程、参数面板…
│   └── composables/useChat.js SSE 解析与对话状态
├── atomic-core/              原子宏引擎（可独立运行、可单测）
│   ├── registry/             宏白名单 + 计划 Schema
│   ├── prompts/              规划提示词
│   ├── sandy_atomic/         校验、组装、宏模板、CLI
│   ├── examples/             示例计划
│   └── tests/                单元测试
├── knowledge/cases.json      结构化案例库（含固定规则与降级计划）
└── docs/                     设计文档
```

---

## 七、性能与效果

在真实业务流程上做的对比测试（同一批需求分别走旧「整套 Skill 生成」与新「原子宏组装」）：

| 指标 | 说明 |
|---|---|
| 计划合法率 | 模型输出能通过 Schema 校验的比例 |
| 未知宏拒绝率 | 模型试图调用白名单外能力时被拦下的比例，目标 100% |
| 代码组装成功率 | 合法计划能成功拼出代码的比例，目标 100% |
| 首字耗时 | 从请求到第一批 SSE 增量，主要受规划模型影响 |
| 人工修改次数 | 生成的脚本拿到环境里还需要人改几处 |

累计梳理落地 **200+ 工业业务流程**，重复性作业效率提升约 **40%**（按单流程人工耗时与脚本耗时对比估算）。

`test-results.json` 保留了一组真实运行记录，可直接看到 `planner_source`、`case_score`、分段耗时和 `step_count` 的实际取值。

---

## 八、已知限制

- 意图分流目前是**规则匹配**（关键词），不是模型分类。优点是可解释、零成本；缺点是表达变化多时会误判。生产环境会换成小模型分类 + 规则兜底。
- 案例检索是**中文字符二元组 + 关键词加权**的轻量打分，没有接向量库。案例量涨到几千条后需要换成「结构化过滤 + 向量召回 + 重排」。
- 宏库覆盖面有限：未覆盖的业务会返回宏校验失败，需要继续扩充宏，而不是让模型自由发挥。
- 前端未做移动端适配，定位是内网工具。

---

## 九、关于安全

- 仓库**不包含任何密钥**：`backend/.env` 已列入 `.gitignore`，`config.py` 也不内置默认密钥，缺失时由 `llm.py` 抛错。
- 服务端不读写用户业务文件，生成的代码由使用者自行审查后运行。
- `CORS` 当前放开为 `*`，仅适用于本地/内网演示；对外部署需收紧到具体来源。

---

MIT License · 2026 张镇江
