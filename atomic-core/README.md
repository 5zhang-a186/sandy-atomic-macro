# Sandy 最小代码宏组装方案

本目录与原 WorkFile 并列，不修改原源码。它是 **Chatbox 代码生成方案**：平台接收自然语言，LLM 只返回 JSON 计划，后端从白名单选择固定原子宏并组装成完整代码文本，最后显示给工作人员复制。

平台不读取用户日志或 Excel，不连接用户文件，也不执行生成的 RPA 代码。案例中的文件读取、网页操作等能力只存在于最终交付的代码中，由工作人员复制到目标环境后使用。

## 运行

```powershell
python compare.py --request "分析今日风电日志"
python -m sandy_atomic.cli validate examples/wind_log_analysis.json
python -m sandy_atomic.cli render examples/wind_log_analysis.json
python -m unittest discover -s tests -v
```

## 目录职责

- registry/macros.json：唯一允许调用的宏及参数契约。
- prompts/planner_system.md：模型规划提示词，禁止输出代码。
- sandy_atomic/plan.py：拒绝未知宏、缺参、越权代码和错误引用。
- sandy_atomic/chatbox.py：接收 LLM 的 JSON 文本，返回供 Chatbox 展示的代码文本。
- sandy_atomic/assembler.py：在内存中确定性生成 Python，模型不能修改宏实现。
- sandy_atomic/macros.py：固定原子宏代码。
- compare.py：只读加载旧 Skills 元数据，与新方案并列展示。
- docs/方案设计.md：拆分原则、迁移方式和评估指标。

生产接入时，将 planner_system.md 作为系统提示词，把模型返回的 JSON 字符串传给 `generate_code()`，再把返回值中的 `code` 显示在 Chatbox 代码框中。此过程没有业务文件输入。

`build --output` 仅用于开发人员把生成结果保存为样例文件进行比对，不是 Chatbox 的生产运行方式。
