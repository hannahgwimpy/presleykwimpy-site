"""Reads projects/*/ and writes projects.json, plus web-size JPGs in web/ for every image or PDF.
Runs on GitHub after every change to projects/ (see .github/workflows/build.yml)."""
import json, pathlib, shutil, subprocess

IMG = {'.jpg', '.jpeg', '.png', '.pdf', '.tif', '.tiff', '.heic', '.webp'}
root = pathlib.Path(__file__).resolve().parent.parent
proj, web = root / 'projects', root / 'web'

def to_web(src, out):
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime: return
    out.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which('convert'):
        if src.suffix.lower() == '.pdf':
            subprocess.run(['pdftoppm', '-r', '150', '-singlefile', '-jpeg', src, out.with_suffix('')], check=True); src2 = out
        else: src2 = f'{src}[0]'
        subprocess.run(['convert', src2, '-auto-orient', '-resize', '2400x2400>', '-quality', '82', '-strip', out], check=True)
    else:  # macOS
        subprocess.run(['sips', '-s', 'format', 'jpeg', '-Z', '2400', src, '--out', out], check=True, capture_output=True)

projects, keep = [], set()
for d in sorted(p for p in proj.iterdir() if p.is_dir()):
    info = d / 'info.txt'
    head, _, desc = (info.read_text() if info.exists() else '').partition('\n\n')
    meta = {k.strip().lower(): v.strip() for k, _, v in (l.partition(':') for l in head.splitlines()) if k.strip()}
    def pics(folder, sub):
        got = []
        for f in sorted(f for f in folder.iterdir() if f.suffix.lower() in IMG) if folder.is_dir() else []:
            out = web / d.name / sub / (f.stem + '.jpg'); to_web(f, out); keep.add(out)
            got.append(out.relative_to(root).as_posix())
        return got
    images = pics(d, '')
    process = pics(d / 'process', 'process')  # smaller, side by side, after the main images
    projects.append({'title': meta.get('title') or d.name, 'course': meta.get('course', ''), 'year': meta.get('year', ''),
                     'with': meta.get('with', ''), 'description': desc.strip(), 'images': images, 'process': process})
for f in web.rglob('*.jpg') if web.exists() else []:
    if f not in keep: f.unlink()
(root / 'projects.json').write_text(json.dumps({'projects': projects}, indent=2) + '\n')
print(f'{len(projects)} projects')
