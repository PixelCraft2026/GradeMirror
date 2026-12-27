"""Materialize Standard in a new build directory. Uses the shared source and an explicit overlay."""
from pathlib import Path
import json,hashlib,sys
here=Path(__file__).resolve().parent
dest=Path(sys.argv[1]).resolve()
dest.mkdir()
for n,row in json.loads((here/'inputs.json').read_bytes()).items():
    if '..' in Path(n).parts or Path(n).is_absolute() or ':' in n:
        raise ValueError(n)
    src=here/'overlay'/n
    if not src.exists():
        src=here.parent/'engineering'/n
    data=src.read_bytes()
    if row!=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()):
        raise ValueError(n)
    out=dest/n
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("xb") as f:
        f.write(data)
