"""Generate a reviewable workspace inventory without following junctions or caches."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import ast
import hashlib
import json
from pathlib import Path
from ..common.paths import ROOT


def classify(path):
    top = path.parts[0]
    if top in {'src','web','tests','deployment','config','countries','dist','archive'}:
        return top
    if top in {'evidence','research','data','docs','notes','checks'}:
        return top
    if top.startswith(('candidate-','release-')) or top in {'baseline','atlas','rebuilt-final','deliverables','publication','history'}:
        return 'historical-or-generated-review-references-before-moving'
    if top in {'work','.deps','.cloudflare','.wrangler','__pycache__'}:
        return 'local-state'
    if path.suffix == '.py':
        return 'entrypoint' if top in {'manage.py','publish_pages.py'} else 'compatibility-entrypoint'
    if path.suffix in {'.md','.txt','.tsv','.json','.csv'}:
        return 'root-definition-or-document-review'
    return 'unclassified'


def write_inventory(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    rows = []
    for p in sorted(ROOT.iterdir()):
        rel = p.relative_to(ROOT)
        row = dict(path=rel.as_posix(),category=classify(rel),kind='junction' if p.is_symlink() else 'directory' if p.is_dir() else 'file')
        if p.is_file():
            row['bytes'] = p.stat().st_size
        rows.append(row)
    imports = {}
    for p in [*ROOT.glob('*.py'),*(ROOT/'src').rglob('*.py'),*(ROOT/'tests').rglob('*.py')]:
        tree = ast.parse(p.read_text('utf-8-sig'))
        imports[p.relative_to(ROOT).as_posix()] = sorted({n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names})
    scripts = {}
    import re
    for p in (ROOT/'web').glob('*/*.html'):
        scripts[p.name] = re.findall(r'<script[^>]+src="([^"]+)"',p.read_text('utf8'))
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(dict(entries=rows,python_imports=imports,page_scripts=scripts,limitations='Top-level artifact directories are classified for review and never traversed or moved automatically. Dynamic file access needs workflow tests.'),ensure_ascii=False,indent=2),'utf8')
    print('Inventory written',output)
