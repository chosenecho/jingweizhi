"""Map grouped UI sources to the original flat public URLs."""
import shutil
from .paths import ROOT


def web_sources(root=ROOT / 'web'):
    result = {}
    seen = {}
    for path in sorted(root.glob('*/*')):
        if not path.is_file() or path.suffix.lower() not in {'.html', '.js', '.css', '.svg', '.ico'}:
            continue
        if any(part.startswith('.') for part in path.relative_to(root).parts):
            continue
        key = path.name.casefold()
        if key in seen:
            raise ValueError(f'Duplicate public filename: {seen[key]} and {path}')
        seen[key] = path
        result[path.name] = path
    return result


def copy_web(target):
    for name, source in web_sources().items():
        shutil.copyfile(source, target / name)
