"""Crosscompile frozen sources into ET_REL, independent byte/relocation proof only."""
import argparse,json,pathlib,subprocess,sys,uuid,hashlib
from elf_mode import HERE,BIN,sha,parse,check_mode,EXPORTS,NAMES,DATA
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
FLAGS=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
def flags(cpp):return FLAGS+(["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if cpp else ["-x","c","-std=c11"])
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--cpp",action="store_true");ap.add_argument("--red",action="store_true");a=ap.parse_args()
 source=HERE/("red-input" if a.red else"green-input")/"src/target_mode_setup.c";header=source.with_suffix(".h");compiler=TOOLS/"clang.exe";readelf=TOOLS/"llvm-readelf.exe";linker=TOOLS/"ld.lld.exe";staticpath=HERE/"static-evidence.json"
 guard=[source,header,compiler,readelf,linker,BIN,staticpath,HERE/"elf_mode.py",pathlib.Path(__file__).resolve(),HERE/"input-snapshot.json"]
 before={str(p):sha(p) for p in guard};static=json.loads(staticpath.read_text());assert static["pass"] and before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
 build=HERE/("build-red" if a.red else"build-green");build.mkdir(exist_ok=True);mode="cpp" if a.cpp else"c";obj=build/("control-"+mode+"-"+uuid.uuid4().hex+".o")
 cmd=[str(compiler),*flags(a.cpp),"-c",str(source),"-o",str(obj)];r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
 rawobj=obj;obj=build/("control-linked-"+mode+"-"+uuid.uuid4().hex+".o");subprocess.run([str(linker),"-r","--no-relax",str(rawobj),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
 parent=HERE/"parent-receipts"/("native-"+("red" if a.red else"green")+"-"+mode+".json");parentj=json.loads(parent.read_text());assert sha(obj)==parentj["object_sha256"]
 e=parse(obj);result=check_mode(e,static,a.red);functions=[s for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]]
 assert len(functions)==8 and set(e["exports"])==EXPORTS and not e["writable"]
 ro=sum(s[5] for s in e["sections"] if s[1]==1 and s[2]&2 and not s[2]&4);assert ro==28
 if a.red:assert not e["undefined"] and sum(s["bytes"] for s in functions)==16 and not e["relocs"]
 else:
  defined={NAMES[int(b["start"],16)] for b in static["bodies"]}|{"tsl9_mode_table_1a318"}
  expected=({NAMES[int(x["target"],16)] for x in static["direct_edges"] if not x["internal"]}|{DATA[int(p["original_target"],16)][0] for p in static["PC_pairs"]})-defined
  assert len(expected)==18 and set(e["undefined"])==expected and len(e["relocs"])==62 and sum(s["bytes"] for s in functions)==738 and all(r["type"] in (17,23,24,25,35,39) for r in e["relocs"])
 out=subprocess.run([str(readelf),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R52-independent-control-native","pass":not a.red,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"compiler_flags":flags(a.cpp),"raw_component":str(rawobj),"raw_component_sha256":sha(rawobj),"parent_unit_exact_SHA_match":True,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"exports":e["exports"],"undefined":e["undefined"],"unit_function_count":8,"unit_relocations":len(e["relocs"]),"allocated_nonexec_data_bytes":ro,"writable_allocated":e["writable"],**result,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest(),"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},separators=(",",":")))
 sys.exit(1 if a.red else 0)
if __name__=="__main__":main()





