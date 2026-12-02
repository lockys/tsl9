import hashlib, json
from pathlib import Path
root = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\lib\clang\18\include')
out = Path(__file__).with_name('headers.json')
if out.exists():
    raise RuntimeError('refusing overwrite')
manifest = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}
out.write_text(json.dumps(manifest, sort_keys=True, indent=1) + '\n')
print(len(manifest), hashlib.sha256(out.read_bytes()).hexdigest())
