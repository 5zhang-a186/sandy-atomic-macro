# 最小代码宏方案设计

## 平台边界

Sandy 是代码生成 Chatbox。输入是工作人员的自然语言及后续补充的路径、文件名等文本参数；输出是可复制的完整代码。平台不上传、读取或执行工作人员的业务文件。路径和文件名只作为字符串写入生成代码的预留配置位置。

## 拆分原则

一个宏只完成一个可独立验证、可重试的动作。读数据、处理数据、写文件、网页上传和消息发送必须分开。业务名称属于流程计划，宏只按稳定动作命名，例如 excel.read_table、transform.aggregate、excel.write_cells。

模型只能决定宏 ID、参数和步骤间的数据引用。模型不得生成 Python、导入语句、函数名或依赖配置。Chatbox 后端只负责白名单校验、必填参数校验、引用顺序、代码组装和语法检查，然后返回代码文本。

不建议把每次鼠标点击拆成代码宏。网页 DOM 操作继续由 Cyclone/RPA 组件完成，原子宏只生成经过校验的导出或上传计划。

## 首批原子宏

| 层级 | 原子宏 |
|---|---|
| 资源 | date.resolve、file.find |
| 读取 | excel.read_table |
| 处理 | transform.filter、transform.aggregate、transform.unit_convert、transform.map_fields |
| 交付 | excel.write_cells、file.copy、browser.export_plan、browser.upload_plan、notify.email_plan |
| 校验 | validate.output |

## 现有流程迁移示例

| 现有流程 | 原子宏组合 |
|---|---|
| 省调月运行信息 | date.resolve → file.find → excel.read_table → transform.filter → transform.aggregate → transform.map_fields → excel.write_cells → validate.output |
| 各月指标统计 | date.resolve → excel.read_table → transform.aggregate → transform.unit_convert → excel.write_cells |
| 欧洲日报邮件提取 | date.resolve → browser.export_plan → excel.read_table → transform.map_fields → excel.write_cells |
| 集运日报导入 | file.find → validate.output → browser.upload_plan |

## 并列评估

用同一批需求分别请求旧方案和新方案，记录完整流程 Skill 命中、原子宏序列、参数完整率、代码组装成功率、人工修改次数和响应时间。生成代码的实际运行结果由工作人员在目标环境单独验收。

建议门槛：固定宏完整性 100%，未知宏拒绝率 100%，计划 Schema 合法率不低于 99%，模块选择准确率不低于 95%。
