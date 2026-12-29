"""Reconstruct byte-identical policy checkpoints, without loading model code."""
from pathlib import Path
import hashlib, json, zlib

root = Path(__file__).resolve().parents[1]
store = root / 'weights'
for name, spec in json.loads((store / 'index.json').read_text()).items():
    dest = (root / name).resolve()
    if not dest.is_relative_to(root):
        raise ValueError(name)
    if dest.exists():
        with dest.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != spec['sha256']:
                raise ValueError(f'Local checkpoint differs. Back it up before restoring: {dest}')
        continue
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix('.pt.part')
    total = hashlib.sha256()
    with temp.open('wb') as out:
        for key in spec['blocks']:
            chunk = zlib.decompress((store/key).read_bytes())
            if hashlib.sha256(chunk).hexdigest() != key:
                raise ValueError(key)
            total.update(chunk)
            out.write(chunk)
    if total.hexdigest() != spec['sha256']:
        raise ValueError(name)
    temp.replace(dest)
    print('Restored', name)
