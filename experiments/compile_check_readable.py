"""Compile-check the readable-C reconstructions with clang for riscv32 (-Wall -Wextra -Werror, C11 and C++17).
Offline; produces objects in a temp dir only. Usage: python -I experiments/compile_check_readable.py [clang]"""
import subprocess, sys, tempfile, pathlib, glob, json
root = pathlib.Path(__file__).resolve().parent
clang = sys.argv[1] if len(sys.argv) > 1 else glob.glob(str(pathlib.Path.home()/"AppData/Local/Android/Sdk/ndk/*/toolchains/llvm/prebuilt/*/bin/clang.exe"))[0]
files = sorted(p for d in root.glob("v4160-*-readable") for p in d.glob("*.c")) + [root/"v4160-memset-8520/memset.c"]
res = {}
with tempfile.TemporaryDirectory() as t:
    for f in files:
        for std, x in (("c11", "c"), ("c++17", "c++")):
            r = subprocess.run([clang, f"-std={std}", "-x", x, "-Wall", "-Wextra", "-Werror", "-fdeclspec", "-Wno-ignored-attributes", "-Os", "-c", "-target", "riscv32-unknown-elf",
                                "-march=rv32imac", str(f), "-o", str(pathlib.Path(t)/"o.o")], capture_output=True, text=True)
            res[f"{f.relative_to(root)}:{std}"] = r.returncode if r.returncode == 0 else r.stderr[:300]
bad = {k: v for k, v in res.items() if v != 0}
print(json.dumps({"checked": len(res), "failed": bad}, indent=1, ensure_ascii=False)); sys.exit(1 if bad else 0)
