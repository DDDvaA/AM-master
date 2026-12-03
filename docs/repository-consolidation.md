# 仓库整合

统一入口：<https://github.com/DDDvaA/AM-master>。

原`amazon-product-research-standard`和本仓库服务于同一产品调研流程，分别承担规范和运行软件。规范已迁入`docs/research-standard/README.md`；原仓库保留历史并设置迁移说明，后续仅在AM-master维护。

迁入规范的原仓库提交：`5bf7f1464d52b5e26ea788d844c5924a32fe665e`。原文保留用于追溯；其中历史默认PPT、8–12张表等要求与新流程不一致时，以用户当前指令和`docs/review-evidence-workflow.md`为准。

核心入口：

- `app.py`：本地服务及独立报告历史。
- `research_reports.py`：类目筛选、来源国、编码验证、去重和排序。
- `category_profiles.py`：狗笼等品类边界、特征与开发任务。
- `review_voice.py`：真实评论主题聚合、证据引文和动作。
- `research_presentation.py`、`research_conclusions.py`：首页及章节结论。
- `research_export.py`：本地可重复运行的Excel导出。
- `docs/review-evidence-workflow.md`：跨品类可复用的原文归因流程。

账号、浏览器配置、评论原文缓存、个人路径和数据库不得提交至GitHub。数据继续保存在使用者指定的本地目录。
