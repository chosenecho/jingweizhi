"""Audit historical directory references before explicitly archiving unused artifacts."""
import hashlib,json,os
from pathlib import Path
from ..common.paths import ROOT

PREFIXES=('candidate-','release-','remote-sensing-release','remote-sensing-verified')
NAMES={'baseline','atlas','rebuilt-final','deliverables','publication','history','交付'}
TEXT={'.py','.md','.ps1','.js','.html','.toml','.txt','.yml','.yaml'}

def historical_directories():
    return [p for p in sorted(ROOT.iterdir()) if p.is_dir() and (p.name.startswith(PREFIXES) or p.name in NAMES)]

def audit_history():
    directories=historical_directories()
    references={p.name:[] for p in directories}
    candidates=[*ROOT.glob('*')]
    for folder in ['src','tests','docs','deployment','countries','research','notes','work']:
        for base,dirs,files in os.walk(ROOT/folder,followlinks=False):
            dirs[:]=[d for d in dirs if d not in {'__pycache__','node_modules','.git'} and not (Path(base)/d).is_symlink() and not (Path(base)/d).is_junction()]
            candidates.extend(Path(base)/f for f in files)
    for file in candidates:
        if not file.is_file() or file.suffix.lower() not in TEXT or file.stat().st_size>2_000_000:
            continue
        try:text=file.read_text('utf-8-sig')
        except (OSError,UnicodeError):continue
        for name in references:
            if name in text:references[name].append(file.relative_to(ROOT).as_posix())
    result=[]
    for directory in directories:
        row=dict(path=directory.name,references=sorted(set(references[directory.name])))
        if directory.is_symlink() or directory.is_junction():
            row.update(action='retain-link',bytes=None,files=None)
        else:
            size=count=0;unreadable=[];links=[]
            for base,dirs,files in os.walk(directory,followlinks=False,onerror=lambda e:unreadable.append(str(e))):
                linked=[d for d in dirs if (Path(base)/d).is_symlink() or (Path(base)/d).is_junction()]
                links.extend(str(Path(base)/d) for d in linked)
                dirs[:]=[d for d in dirs if d not in linked]
                for name in files:
                    p=Path(base)/name
                    try:size+=p.stat().st_size;count+=1
                    except OSError as e:unreadable.append(str(e))
            row.update(bytes=size,files=count,unreadable=unreadable,links=links,
                       action='retain-referenced' if row['references'] else 'retain-unreadable' if unreadable or links else 'archive')
        result.append(row)
    return dict(directories=result,reference_scope='Root and src/tests/docs/deployment/countries/research/notes/work text files up to 2 MB. Historical binaries and external consumers are outside scope. Referenced paths and links remain in place.')

def archive_history(output,apply=False):
    output=Path(output).resolve()
    if output.exists():raise FileExistsError(output)
    report=audit_history()
    if apply:
        target=ROOT/'archive'/'historical-builds'
        target.mkdir(parents=True,exist_ok=True)
        for row in report['directories']:
            if row['action']!='archive':continue
            source=(ROOT/row['path']).resolve();destination=(target/source.name).resolve()
            if source.parent!=ROOT or destination.parent!=target.resolve():raise ValueError(source)
            if destination.exists():raise FileExistsError(destination)
            source.rename(destination)
            row['archived_to']=destination.relative_to(ROOT).as_posix()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print('History report',output)
    return report
