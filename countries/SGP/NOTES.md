# 新加坡专题复核说明

[新加坡政府开放数据平台](https://data.gov.sg/) 提供 24 张 SingStat 统计表，按 [Singapore Open Data Licence v1.0](https://data.gov.sg/open-data-licence) 使用。各表的完整标题、原机构、数据集链接、更新时间与存档页面摘要见 profile.json 的 sources，查阅日为 2026-12-14（香港时间）。中文编译和计算由本项目完成，不表示政府认可。

Contains information from the SingStat datasets listed in profile.json, accessed on 14 December 2026 from [data.gov.sg](https://data.gov.sg/) under the [Singapore Open Data Licence version 1.0](https://data.gov.sg/open-data-licence).

另有海事及港务管理局、公用事业局、外交部与红十字会的五件资料。只摘录和核对事实，原网页未随本项目分发。源码许可不替代原资料许可。

## 离线重建

在项目根目录使用 Python 3.12 标准库，运行以下命令。

    python -I -S countries/SGP/verify.py
    python -I -S countries/SGP/build.py
    python -I -S countries/SGP/verify.py

build.py 使用 tables.json 内的来源和原英文行名、selected.json 内的选定数值以及脚本中的中文分析，生成 profile.json。verify.py 在内存中重建并逐字节比较，复查 15 个领域、来源关联、期间、财年状态、缺值与分项恒等关系。正常发布核验无须网络或 cache 目录。

## 从来源复算

1. 在 tables.json 取表的 id、SingStat 表号 code 与行号 names。行号是 data.gov.sg 返回数据行的序号，从 1 起算，不含标题。来源页链接可在 profile.json 直接打开。表页日期是平台更新日期，未推定为统计首次发布日期。
2. 可通过公开 API https://data.gov.sg/api/action/datastore_search?resource_id={id}&limit=1000 取得 JSON。extract.py 核对数据集标识与 DataSeries 行名，按年份取字段。q3 表只取各年第三季度，其他表取年度列，缺值留空。除原表已公布的单位外不缩放回填。
3. 在保有研究原件的工作区运行 python -I -S countries/SGP/extract.py，可核对存档页面及 API 两项 SHA-256 和 24 张表的摘录。tables.json 的 file 对应 cache 下的原始文件编号，page_sha256 对应官网页面，api_sha256 对应 API 原件。Python 脚本的 --init 仅在缺少 selected.json 时可从原件创建新副本。原始缓存不在发行包中。
4. 可选的 python -I -S countries/SGP/extract.py --live 仅向公开 API 发出 GET 查询，间隔 5 秒，比较当前选定字段，不覆盖快照。历史修订、行序改变、后续补报或限流均可能影响结果，需回到对应的原表和脚注确认。网页及 API 原件包含动态信息，重新下载时不要求文件摘要保持不变。

## 口径与边界

- 168 项序列有 167 项覆盖 2021 至 2025 年，另 1 项 5G 订阅在 2021 年标记为 na。2026 年只保留六月人口与面积、第三季度同比和年度财政预算。气候观测限定樟宜站。总人口除以六月面积与人口密度对照，避免错用十二月面积。
- 交通总量与分项保留公布精度。M650601 表 2023 年的航空货物总数 1,740,225 吨，进口与出口之和 1,740,226 吨。道路 M650321 表 2021 及 2022 年总数与各类道路之和相差 1 车道公里。海事局 2026 年 1 月发布的船用燃料销售量与 11 月 M650381 年表有差异，序列选后者。民航恢复案例的基期为 M650601 表 2019 年列，起降 382,342 架次、旅客 68,282,840 人次、货物 2,014,097 吨。
- 经常、发展支出及经常收入按 4 月开始的财政年度记录。FY2024 及以前为审计实绩，FY2025 为修订估计，FY2026 为预算。全国国防总金额以两表中的 Defence 年度汇总相加，只作公开财政比较。政府外交事务经费与人道救援募款不可相加。
- 制造调查产出及增加值用千新元，集群增加值用百万新元。先将前者除以 1,000 再与六个一级集群之和核对。2025 年用初步估计。国民账户按 2015 年链量另列，增速以同表两年之比减一换算。海运服务收入取 M060301 的服务出口子项，不等同于货物运量。
- 用电净增量占比按信息通信业用电增量 644.6 吉瓦时除以全国用电增量 855.9 吉瓦时计算。旅客和货物取基期比值，易涝面积使用主管部门公布的上界。缅甸地震后的红十字会筹款及滤水器交付来自周年回顾，未将政府启动款重复累加。
