"""Compile alias RED/GREEN; preserve old bodies and require one strong alias."""
import argparse,hashlib,json,pathlib,subprocess,sys,uuid
from elf_queue_init import HERE,sha,parse,body
TOOLS=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin")
OLD=HERE.parent.parent/"forty-second-round";ALIAS="tsl9_internal_scheduler_register_9102";TARGET="tsl9_sgpio_register_9102"
def reloc_map(e):return sorted((e["names"][r["section"]],r["offset"],r["type"],r["symbol"]["name"],r["addend"]) for r in e["relocs"])
def main():
 p=argparse.ArgumentParser();p.add_argument("--source-file",type=pathlib.Path,required=True);p.add_argument("--header-file",type=pathlib.Path,required=True);p.add_argument("--cpp",action="store_true");p.add_argument("--red",action="store_true");a=p.parse_args();mode="cpp" if a.cpp else "c"
 receipt=OLD/("stage-image-platform-native-"+mode+".json");prior=json.loads(receipt.read_text(encoding="utf-8-sig"));row=next(x for x in prior["components"] if pathlib.Path(x["object"]).name.startswith("target_scheduler_gpio-"));oldobj=pathlib.Path(row["object"]);assert sha(oldobj)==row["object_sha256"]
 compiler=TOOLS/"clang.exe";source=a.source_file.resolve();header=a.header_file.resolve();guard=[pathlib.Path(__file__).resolve(),HERE/"elf_queue_init.py",source,header,receipt,oldobj,compiler];before={str(p):sha(p) for p in guard}
 build=HERE/("build-alias-red" if a.red else "build-alias-green");build.mkdir(exist_ok=True);obj=build/("alias-"+mode+"-"+uuid.uuid4().hex+".o")
 flags=["--target=riscv32-unknown-elf","-march=rv32imac_zicsr","-mabi=ilp32","-mno-relax","-ffreestanding","-fno-builtin","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables","-fno-pic","-Oz","-Wall","-Wextra","-Werror"]
 flags += ["-x","c++","-std=c++17","-fno-exceptions","-fno-rtti"] if a.cpp else ["-x","c","-std=c11"]
 r=subprocess.run([str(compiler),*flags,"-c",str(source),"-o",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=30,check=False);assert r.returncode==0,r.stderr[:2000]
 e,old=parse(obj),parse(oldobj);functions=[s for s in old["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]];assert len(functions)==7
 preserved=[]
 for s in functions:
  name=s["name"];assert name in e["symbols"] and e["symbols"][name]["bytes"]==s["bytes"] and body(e,name)==body(old,name);preserved.append({"symbol":name,"bytes":s["bytes"],"sha256":hashlib.sha256(body(e,name)).hexdigest()})
 assert reloc_map(e)==reloc_map(old) and len(e["relocs"])==10 and e["undefined"]==old["undefined"] and not e["writable"] and not any(r["type"]==51 for r in e["relocs"])
 assert not sum(s[5] for s in e["sections"] if s[1]==1 and s[2]&2 and not s[2]&4)
 present=ALIAS in e["symbols"];proof=None
 if present:
  q,t=e["symbols"][ALIAS],e["symbols"][TARGET];assert q["bind"]==1 and q["visibility"]==2 and q["type"]==t["type"]==2 and q["bytes"]==t["bytes"]==300 and q["section"]==t["section"]!=0 and q["value"]==t["value"] and body(e,ALIAS)==body(e,TARGET)
  assert len({(s["section"],s["value"],s["bytes"]) for s in e["symbols"].values() if s["section"] and s["type"]==2 and s["bytes"]})==7
  proof={"alias":ALIAS,"target":TARGET,"bind":"GLOBAL_STRONG","visibility":"HIDDEN","type":"FUNC","bytes":300,"same_section_value_size_body":True,"new_physical_body":False}
 assert present!=a.red;assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R43-independent-scheduler-alias-native","pass":present,"expected_red":a.red,"mode":mode,"source_tool_sha256":before,"guards_unchanged":True,"compiler_flags":flags,"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"all_old_bodies_preserved":preserved,"all_old_relocations_preserved":True,"alias_present":present,"alias_proof":proof,"only_failures":[] if present else ["required-hidden-alias-missing"],"old_scheduler_semantics_newly_reviewed":False,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"BLE_operation":False,"native_bin":False,"physical_abi_verified":False},indent=2));sys.exit(0 if present else 1)
if __name__=="__main__":main()
