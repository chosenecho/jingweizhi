# v12 夜间灯光

首页选择“夜间灯光与城市”，放大至 16× 后按视窗读取本地分片。也可在底图面板单独切换夜间灯光、调节透明度。网址中的 preset=night 或 baseLayers=night 与 layerOpacity 支持恢复。深蓝到暖白表示图面灰度从低到高，范围之外不绘制。与上层人口格网叠加时可关闭人口图层查看原色。

## 来源与限制

2016 年 [NASA Earth Observatory，Black Marble 2016 Grayscale](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) 使用逐月筛选晴夜的合成影像。2026-12-14 核对 [NASA Earth Science 图像再利用政策](https://science.nasa.gov/earth/faq/)，原图页面未见另注版权，按 NASA 政策署名再利用。图集自行遮罩与配色，无 NASA 背书。掩膜为 v11 world.geojson，沿用 Natural Earth 公共领域资料及项目实体范围。单独图像的条款无法代替整站发行审查。

[0.1° GeoTIFF](https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144897/BlackMarble_2016_01deg_gray_geo.tif) 原件 SHA256 为 35fd04c07eb69605e037ecca8f7ce43442a4a109bcac3a84df713661455c1ec8。校验 WGS84、三通道逐像元一致和无显式缺失码后，取第一通道原始 8 位灰度。按像元中心落入项目多边形筛选，不插值。边界格可能混合海陆或邻区，极小岛屿可能没有像元中心。合成图不提供逐格云量、遮挡或观测质量。黑色不证明没有灯光，灰度不能用来推算辐亮度、人口或经济活动。仅提供 2016 年图面背景，不参与统计、对象计数及导出。

3,600 × 1,800 共 6,480,000 格，保留 2,046,424 格，全部有位置，其中 1,807,457 格为黑色，238,967 格为非黑色。其余 4,433,576 格掩膜缺失。正式输入 data/curated/map-night.json 用小端 int16 行优先、-1 代表缺失、zlib 与 base64 存储，SHA256 为 19515bd5f0e3c93b6baf91084617a4db7be153261d6d96d032373f9e44cb8f79。日常 integrate 只读取锁定输入并核对站点掩膜哈希，输出 map-raster-index.js 中 night 对应的 435 张离线分片，缺失转为 null。原件保留本地。

## 复核

在项目根目录使用新输出路径。浏览器命令指向已集成站点，复验 HTTP 和断网 file://。

~~~powershell
$p = "D:/map-platform-work/v12/lights"
python -X utf8 -m src.jingweizhi.geography.map_night "$p/BlackMarble_2016_01deg_gray_geo.tif" work/map-platform-final-v11/world.geojson "$p/replay.json"
Get-FileHash "$p/replay.json",data/curated/map-night.json
python -X utf8 -m unittest tests.unit.test_map_night -v
node --test tests/map-night.test.cjs
python -X utf8 tests/integration/map_night_browser.py "$p/site"
~~~
