"""Build the local application bundle without the separately distributed LFS model."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

root = Path(__file__).resolve().parent
files = ['app.py', 'extract.py', 'finance_ai.py', 'guarded.py', 'SHA256.txt',
         'MODEL-LICENSE', 'LOCAL.md', 'Start-Athmar.cmd',
         'evaluation/comparison.json', 'evaluation/probe.json']
files.extend('web/' + p.name for p in sorted((root/'web').iterdir())
             if p.suffix in {'.svg', '.js', '.css', '.html', '.woff2'} or p.name.endswith('-LICENSE'))
with ZipFile(root/'Athmar-local.zip','w') as archive:
    for name in files:
        archive.writestr(ZipInfo(name), (root/name).read_bytes(), compress_type=ZIP_DEFLATED)
