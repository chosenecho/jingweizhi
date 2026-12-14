"""Stage the audited release for Pages, with oversized downloads on GitHub."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

RELEASE = "https://github.com/chosenecho/jingweizhi/releases/tag/v1.0.0"
ASSETS = "https://github.com/chosenecho/jingweizhi/releases/download/v1.0.0/"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stage(source, output):
    source = source.resolve(strict=True)
    if output.exists():
        raise ValueError("Output must be a new directory")
    expected = {}
    for line in (source / "SHA256SUMS.txt").read_text("utf-8").splitlines():
        sha, name = line.split("  ", 1)
        if Path(name).name != name or digest(source / name) != sha:
            raise ValueError("Invalid source manifest entry " + name)
        expected[name] = sha
    actual = {p.name for p in source.iterdir() if p.is_file()}
    if actual != set(expected) | {"SHA256SUMS.txt"}:
        raise ValueError("Unexpected source files")
    shutil.copytree(source, output)
    large = sorted(p.name for p in source.iterdir() if p.stat().st_size > 25 * 1024**2)
    if set(large) != {"atlas.sqlite", "resilience.gpkg", "international.csv", "districts.geojson"}:
        raise ValueError("Review changed oversized assets before publishing")
    for name in large:
        (output / name).unlink()
    (output / "_redirects").write_text("".join(f"/{name} {ASSETS}{name} 302\n" for name in large), "utf-8")
    (output / "_headers").write_text(
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n"
        "/*.csv\n  Content-Type: text/csv; charset=utf-8\n"
        "/*.geojson\n  Content-Type: application/geo+json\n", "utf-8")
    page = output / "guide.html"
    text = page.read_text("utf-8")
    marker = '<div class="controls" id="quick"></div>'
    assert marker in text
    text = text.replace(marker, marker + '\n<p class="note">线上版的 SQLite、GeoPackage、跨国观测表和全球分区 GeoJSON 由 GitHub Releases 提供，下载会跳转到 GitHub。文件内容、名称和资料库中的 SHA-256 与离线版一致。'
                        f'<a href="{RELEASE}">下载完整离线包、站点包与源码 →</a> '
                        '<a href="ORIGINAL-SHA256SUMS.txt">原始交付站点校验清单</a>。本页“全站 SHA-256 清单”用于核对 Pages 静态文件。</p>')
    page.write_text(text, "utf-8")
    (output / "404.html").write_text(
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>页面未找到 · 经纬志</title><link rel="stylesheet" href="atlas.css">'
        '<main class="container"><h1>页面未找到</h1><p>请核对地址，或返回图集继续浏览。</p><a href="/">返回世界地图</a></main></html>', "utf-8")
    shutil.copyfile(source / "SHA256SUMS.txt", output / "ORIGINAL-SHA256SUMS.txt")
    files = sorted(p for p in output.iterdir() if p.name != "SHA256SUMS.txt")
    assert all(p.is_file() and p.stat().st_size <= 25 * 1024**2 for p in files)
    (output / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.name}\n" for p in files), "utf-8")
    report = dict(release=RELEASE, redirected={name: dict(url=ASSETS+name, sha256=expected[name], bytes=(source/name).stat().st_size) for name in large},
                  static_files=len(files)+1, modified=["guide.html", "SHA256SUMS.txt"],
                  added=["_redirects", "_headers", "404.html", "ORIGINAL-SHA256SUMS.txt"])
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    stage(a.source, a.output)
