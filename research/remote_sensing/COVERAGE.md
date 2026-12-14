# 遥感试点来源与复现

2026-12-14 获取 Microsoft Planetary Computer Sentinel-2 L2A STAC。机场、港口、能源区域各取20条检索结果，共60条，属于候选场景元数据，不表示最佳影像或设施测量。查询窗口和整景范围不同。云量筛选采用整景云量，目标附近仍可能有云。

鹿特丹像元试点实际读取 B03、B08、SCL 的远程 COG 窗口。本地 rotterdam-pixels.tif 保留源DN和重采样后的SCL，SHA见 water-pilot.json。SCL以最近邻对齐10米格网。反射率采用STAC raster:bands的scale=0.0001、offset=-0.1，采集脚本对其断言。NDWI>0为水体候选，SCL保留4、5、6、7类，排除无数据、坏像元、云影、云、卷云和雪。这是启发式分类，没有真值精度评估。有效像元仅36918/96220，不外推到遮挡区域。

运行 python remote_sensing.py 可重新检索，但API索引和排序可能变化。运行 python remote_sensing_measure.py 可重新取得固定测区，源item由当前检索快照的首条鹿特丹场景决定。运行 python test_remote_sensing.py --pixels 对保留像元复算。离线组装只读取保存的JSON结果，不需要网络和rasterio。影像缓存不并入发行包。目录只保存外链，不将本程序MIT授权延伸到第三方影像。STAC集合标注proprietary，使用前核对源方条款。

来源 https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a

早期试点派发的三个GPT-6.3 Astra子代理曾因账户用量额度限制未启动。随后用户要求通过2chat提供的Astra继续，多代理任务已交回目录、测量、页面和审查成果。工具侧缺少可独立核验的模型运行时证据，因此不能确认实际执行模型身份。

当前发行的网页包只包含元数据和派生结果。源码包另含四个测量窗口的像元、批次STAC与XML快照以及目录原始响应，便于离线复算。第三方数据许可独立于代码许可。


## 跨洲场景与真实像元试点追加

本轮新增 research/remote_sensing/catalog/scenes.json，来自12国15个民用查询窗口的74条候选场景。合并旧60条后页面共134条。场景覆盖范围仍不等于设施边界。目录原始响应、检索参数、获取时间、场景/响应哈希和许可核对见 catalog/README.md。catalog/SCIENCE_REVIEW.md 记录了只读科学复核与三条预览响应头抽查。

追加三个真实Sentinel-2像元窗口，分别为东京多摩川/城区、鹿特丹河道/城区、菲尼克斯镇湖/城区。批次产品XML和STAC item均保存，校准依据、网格和波段校验、bbox、质量统计、测量像元及哈希记录于 batch/estimates.json，批次说明见 batch/README.md。固定窗口不是机场、港口或能源设施轮廓。三条有效覆盖不等于满覆盖，SCL第7类仍纳入有效像元。结果都未校准且待人工复核。12个初始补采日期中只有三个实景影像读取成功，签名COG获取失败日期没有生成估计。
