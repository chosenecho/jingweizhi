# 八领域本地研究版

以已校验的第九阶段 site 为基础，保留原站全部 206 项对照，按原有 comparison_rows 和 client_bytes 生成扩展目录。国家页面、地图、比较工作台和下载共用候选目录。不是正式集成或公开发布版本。第三方材料、衍生数据和原件保留在本机，禁止直接外发。各来源系列按原单位、版本及原表标记分列。

运行前须具备冻结站、WDI 原件、各来源工作目录及独立地理视图。先用 research/world-audit/audit.py 核验基线。研究目录保留已采的原件和脚本，不从公网隐式更新。执行以下命令，逐个检查退出码。

```powershell
python -B -X utf8 research/world-audit/audit.py --wdi --verify
python -B -X utf8 research/world-sources/extract.py
python -B -X utf8 research/world-cars/extract.py
python -B -X utf8 research/world-steel/steel.py --verify
python -B -X utf8 research/world-rd/build.py
python -B -X utf8 research/world-expansion/extract.py
python -B -X utf8 research/world-expansion/assemble.py
python -B -X utf8 research/world-expansion/check.py
python -B -X utf8 research/world-spatial/verify.py work/phase9-world/site work/phase10-world/spatial
python -B -X utf8 research/industry/verify_studies.py work/phase10-world
```

extract 和 assemble 只用于在 work/phase10-world 重新生成候选版。正式采纳要按项目维护流程重新登记、锁定、集成、验收。目录变动时不能复用旧的公开核准状态。第九阶段的 42 项固定断言属于旧站，当前使用 check.py。地理验证用原冻结站校对原始民用分片，再与当前目录逐文件核对未变的站点内容。
