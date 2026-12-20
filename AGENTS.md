# AI 维护入口

本项目以 Python 生成可离线运行的静态图集。正式维护入口为 manage.py，先运行 --help 查看现有命令。

- 修改数据、分类或生成器时，阅读 docs/architecture.md 和 docs/workflows/maintenance.md。资料处理和源数据维护在独立的 world-library 项目，本仓库只消费 v2 资料包。
- 修改前端时，源文件在 web 的页面与 shared 子目录，发布资源名由 src/jingweizhi/common/assets.py 映射，阅读维护流程的前端验收部分。生成站点与旧候选目录保留作验证基准，修改源文件后组装新目录。
- 查找旧脚本实现时，先看 docs/modules.json。其中涉及资料处理的旧路径在 world-library/engine 中查找。
- 修改国家专题时，阅读 COUNTRY_SPEC.md，在世界资料库生成工作目录内独立验证 countries/。
- 发布时，阅读 docs/CLOUDFLARE_DEPLOYMENT.md。构建、测试与发布分开执行。
- 重构进度与剩余项见 docs/REFACTOR_STATUS.md，整体方案见 docs/AI_MAINTENANCE_REFACTOR_PLAN.md。

保持现有实体范围、缺失语义、来源和许可声明。用明确命令验证本次改动，记录未验证范围。历史材料先核对引用再归档，受限原件留在本地证据目录。
