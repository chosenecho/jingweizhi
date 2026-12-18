# v12 多视图与在线底图核验

2026-12-14。本记录针对 v11 站点副本、当次 v12 试分片和工作树前端的组合。v11 数据直接交给新源码 assemble 会因索引陈旧被拒绝。这里的浏览器证据与正式 integrate、交付包重验分别记录。

## 跨页使用

二维地图选中对象后，在详情中进入国家档案、目录或地球。直接返回二维地图可查看该对象，选择“恢复二维地图原筛选”可同时恢复原图层、空间与属性条件、地图视角和国家指标。地球显示对象点和线面定位锚点，不在地球绘制完整线面、还原二维样式或编辑选区。地球按共享专题选择设施图层，显式空图层优先于预设。目录保留原始记录及其导出范围，共享详情单独读取主对象。科研组织旧 ID 经索引 aliases 解析，原目录仍可查证旧记录。

地图的 id 是指标选中国家，country 是设施所在国筛选。跨页时 id 供目标页使用，mapId 保存二维选择。mapOrigin 只接收允许的地图参数，生成站内返回链接，保留关键字、日期、位置、状态、容量、空间条件和线面关系、预设、基础图层、顺序、透明度、定位锚点、指标和年份。自定义影像配置和令牌不写入链接。分片首次读取及缓存命中均恢复原目录稀疏字段，城市不套用科研机构来源默认值。

核心分片随离线站点提供，不把核心数据移到可选包。此次没有另制第三方离线瓦片包。需回退时保留 v11 整站并独立打开，勿混用两个版本的索引和分片。

## 在线增强

默认关闭。打开后所选服务商能获知 IP 地址、访问页面来源及当前视野。关闭后回到本地底图，在线底图的细节不随离线包提供。

- [OpenStreetMap 标准瓦片使用政策](https://operations.osmfoundation.org/policies/tiles/)要求浏览器正常发送 Referer，清晰显示[贡献者署名](https://www.openstreetmap.org/copyright)，遵循响应缓存头，禁止预取与批量离线下载。仅在 HTTP/HTTPS 提供该选项的实际访问，级别 0–19，无可用性承诺。
- [NASA GIBS 使用与致谢](https://nasa-gibs.github.io/gibs-api-docs/#data-use-guidance-and-acknowledgements)及[服务接口](https://nasa-gibs.github.io/gibs-api-docs/access-basics/)。感谢 NASA 地球科学数据与信息系统 ESDIS 的全球影像浏览服务 GIBS 提供影像。Terra MODIS 真彩色影像日期固定为 2024-05-03，使用 EPSG:3857 WMTS，级别 0–9。云层、缺景及区域尺度限制均须考虑，不能据此判断当前地表状态。
- 自备 HTTPS XYZ 模板须另行核实授权、日期、CORS、额度及许可。仅能填写可公开的客户端令牌。

## 测试与结果

在已准备 Playwright 与 Chromium 的工作树运行以下命令，$site 指向待测站点。

~~~powershell
node --test tests/map-online.test.cjs tests/map-view-links.test.cjs
python -X utf8 tests/integration/map_views_browser.py $site
python -X utf8 tests/integration/globe_facilities_browser.py $site
python -X utf8 tests/integration/map_extra_directory_browser.py $site
python -X utf8 tests/integration/map_online_browser.py $site
~~~

Node 7 项通过。HTTP 和断网 file 模式均验证二维法国指标、日本机场筛选进入日本档案、目录、地球后恢复原查询，包含 2024 年、零透明度、定位锚点和视角。四页均能解析同一科研组织旧 ID。东京矩形内城区与铁路区段相交 32 个、完整落入 20 个，两视图一致。日本机场两种地球引擎均为 108 个，带孔多部件筛选 23 个。扩展目录、分片失败重试通过。浏览器拦截分别验证文件模式、成功、403、429、CORS、断网、取消和超时，失败后仍可查询。未真实耗尽服务额度或制造第三方故障。

以下命令只用于明确联网核验，不加入日常自动化，按需选择 osm、gibs 或 both。仅被动监听正常浏览器请求，不改写请求、伪造身份或保存图像。

~~~powershell
python -X utf8 tests/integration/map_real_service.py $site --live both
~~~

2026-12-14 12:29 UTC，Chromium 149.0.7827.55，390 × 844 模拟视口，东京单一视角。OSM 9 张 PNG、GIBS 9 张 JPEG 均返回 200，浏览器加载成功，Referer 为本地站点源，未发送强制跳过缓存的请求头，地图内署名可见。关闭后羽田机场查询通过，无页面错误。该结果只覆盖本次访问，不代表服务持续可用、真机验收或再分发许可。原始状态摘要保存在本地验收目录 views/online.log，无瓦片副本。
