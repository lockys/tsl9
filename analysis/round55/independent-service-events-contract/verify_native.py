"""Own Clang/LLD RED/GREEN unit producer; compile only, never run target."""
import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path
from elf_service_events import HERE, body, check, parse, sha

TOOLS = Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
FLAGS = ["--target=riscv32-unknown-elf", "-march=rv32imac_zicsr", "-mabi=ilp32", "-mno-relax",
         "-ffreestanding", "-fno-builtin", "-fno-stack-protector", "-fno-unwind-tables",
         "-fno-asynchronous-unwind-tables", "-fno-pic", "-Oz", "-Wall", "-Wextra", "-Werror"]


def flags(cpp):
    return FLAGS + (["-x", "c++", "-std=c++17", "-fno-exceptions", "-fno-rtti"] if cpp else ["-x", "c", "-std=c11"])


def build(source, cpp, label, units=None):
    compiler, linker, readelf = [TOOLS/n for n in ("clang.exe", "ld.lld.exe", "llvm-readelf.exe")]
    directory = HERE/"build"/label
    directory.mkdir(parents=True, exist_ok=True)
    sources = [source] if units is None else units
    guard = sources + list(source.parent.glob("*.h")) + [compiler, linker, readelf, HERE/"elf_service_events.py",
             HERE/"verify_native.py", HERE/"fresh-static-evidence.json", HERE/"input-snapshot.json"]
    before = {str(p): sha(p) for p in guard}
    objects = []
    for unit in sources:
        obj = directory/(unit.stem+"-"+uuid.uuid4().hex+".o")
        r = subprocess.run([str(compiler), *flags(cpp), "-c", str(unit), "-o", str(obj)],
                           capture_output=True, text=True, encoding="utf-8", timeout=30)
        assert r.returncode == 0, r.stderr[:2000]
        objects.append({"object": str(obj), "object_sha256": sha(obj), "object_bytes": obj.stat().st_size,
                        "source": str(unit), "source_sha256": sha(unit)})
    obj = directory/("linked-"+uuid.uuid4().hex+".o")
    subprocess.run([str(linker), "-r", "--no-relax", *[o["object"] for o in objects], "-o", str(obj)],
                   capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    info = subprocess.run([str(readelf), "-h", "-r", "-s", str(obj)],
                          capture_output=True, text=True, encoding="utf-8", timeout=20, check=True)
    assert before == {str(p): sha(p) for p in guard}
    return obj, {"source_and_tool_guards": before, "guards_unchanged": True,
                 "compiler_flags": flags(cpp), "components": objects,
                 "object": str(obj), "object_bytes": obj.stat().st_size, "object_sha256": sha(obj),
                 "readelf_stdout_sha256": __import__("hashlib").sha256(info.stdout.encode()).hexdigest()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp", action="store_true")
    ap.add_argument("--red", action="store_true")
    args = ap.parse_args()
    mode, phase = ("cpp" if args.cpp else "c"), ("red" if args.red else "green")
    source = HERE/(phase+"-input")/"src/target_ble_service_events.c"
    obj, audit = build(source, args.cpp, "unit-"+phase+"-"+mode)
    expected = json.loads((HERE/"parent-receipts"/("native-"+phase+"-"+mode+".json")).read_text())
    assert sha(obj) == expected["object_sha256"]
    e = parse(obj)
    proof = check(e, args.red)
    functions = [q for q in e["symbols"].values() if q["section"] and q["type"] == 2 and q["bytes"]]
    specs = json.loads((HERE.parent/"native-specs.json").read_text())
    assert len(functions) == 7 and set(e["exports"]) == {f["name"] for f in specs["functions"] if f["public"]}
    ro = sum(s[5] for s in e["sections"] if s[1] == 1 and s[2]&2 and not s[2]&4)
    assert ro == 0 and not e["writable"]
    if args.red:
        assert not e["undefined"] and not e["relocs"] and sum(q["bytes"] for q in functions) == 14
    else:
        assert set(e["undefined"]) == set(specs["undefined_symbols"]) and len(e["relocs"]) == 56
        assert sum(q["bytes"] for q in functions) == 992
    print(json.dumps({"schema": "r55-independent-unit-native-v1", "pass": not args.red,
                      "expected_compiled_RED": args.red, "mode": mode, **audit, **proof,
                      "parent_object_SHA_exact_match": True, "parent_receipt": str(HERE/"parent-receipts"/("native-"+phase+"-"+mode+".json")),
                      "functions": 7, "undefined": e["undefined"], "relocations": len(e["relocs"]),
                      "allocated_nonexec_bytes": ro, "network": False, "hardware": False,
                      "linked_image": False, "native_bin": False, "physical_ABI_verified": False}, separators=(",", ":")))
    sys.exit(1 if args.red else 0)


if __name__ == "__main__":
    main()
