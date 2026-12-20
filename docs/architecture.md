# 经纬志静态站点架构

经纬志只依赖本仓库的页面、标准库和一个固定摘要的 v2 资料包。构建进程不需要访问世界资料库的工作目录、采集原件、旧站、外部数据库或网络。

1. manage.py 接收资料包目录、清单摘要和新的输出目录。
2. src/jingweizhi/pipeline/library_import.py 校验格式、选集、校验和、目录完整性、统计投影和页面文件名约定。
3. src/jingweizhi/common/assets.py 从 web 下读取页面与共享资源。组装器把已验证的数据文件和页面放入临时目录，写入 SHA256SUMS.txt，再整体启用新目录。
4. src/jingweizhi/pipeline/verify.py 核查成品文件、链接、数据库约束、专题、GIS 图层和统计导出。backend_api.py 只查询生成站点。

上游世界资料库从对象库恢复允许的输入，通过 engine 生成数据和专题，完成原件核验，再由 release.py 交付 catalog.sqlite、assets 和清单。assets 内含可离线加载的数据脚本，因此只接收可信发布方提供且已核对摘要的包。经纬志不内置上游工作路径。浏览器读取静态文件，不直接打开原件或目录库。

旧版资料生成器的模块对应关系见 docs/modules.json，仅供追溯。正式构建只使用一个固定摘要的 v2 资料包，自行生成新输出目录。
