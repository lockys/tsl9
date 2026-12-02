"""R36 full-platform four-body, shared SRAM and R35 preservation audit."""
import hashlib,json,pathlib,subprocess
from elf_can_main import HERE,ROOT,BIN,sha,parse,body,check_four
ROUND=HERE.parent;OLD=ROUND.parent/"thirty-fifth-round"
READELF=pathlib.Path(r"C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\llvm-readelf.exe")
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def own_relocs(e,name):
 q=e["symbols"][name];return [dict(r,relative_offset=r["offset"]-q["value"]) for r in e["relocs"] if r["section"]==q["section"] and q["value"]<=r["offset"]<q["value"]+q["bytes"]]
def function_target(e,r):
 q=r["symbol"];v=q["value"]+r["addend"]
 candidates=[x["name"] for x in e["symbols"].values() if x["type"]==2 and x["section"]==q["section"]!=0 and x["value"]==v]
 assert candidates
 if q["type"]==2:assert q["name"] in candidates;return q["name"]
 assert len(candidates)==1;return candidates[0]
def table(e):
 i=e["names"].index(".tsl9_vectors");s=e["sections"][i];assert s[5]==82*4
 raw=e["data"][s[4]:s[4]+s[5]];rel=[r for r in e["relocs"] if r["section"]==i];assert len(rel)==62
 mapped=[]
 for r in rel:
  assert r["offset"]%4==0 and r["type"]==1 and r["addend"]==0
  mapped.append({"slot":r["offset"]//4,"target":function_target(e,r),"type":r["type"]})
 return raw,sorted(mapped,key=lambda r:r["slot"])
def main():
 static=read(HERE/"static-evidence.json");guard=[BIN,HERE/"static-evidence.json",pathlib.Path(__file__).resolve(),HERE/"elf_can_main.py",READELF];pairs=[]
 for mode in ("c","cpp"):
  a=ROUND/("stage-image-platform-native-"+mode+".json");b=OLD/("stage-image-platform-native-"+mode+".json");j,k=read(a),read(b);pairs.append((mode,a,j,b,k));guard += [a,b,pathlib.Path(j["object"]),pathlib.Path(k["object"])]
  for raw,digest in j["source_sha256"].items():
   p=pathlib.Path(raw);assert sha(p)==digest;guard.append(p)
 before={str(p):sha(p) for p in guard};assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc";records=[]
 layout={"__tsl9_data_load","__tsl9_data_start","__tsl9_data_end","__tsl9_bss_start","__tsl9_bss_end","__tsl9_rom_entry","__tsl9_can_rx_slots","__tsl9_timer_state"}
 for mode,path,j,oldpath,k in pairs:
  obj=pathlib.Path(j["object"]);oldobj=pathlib.Path(k["object"]);assert sha(obj)==j["object_sha256"] and sha(oldobj)==k["object_sha256"]
  e=parse(obj);old=parse(oldobj);assert len(e["exports"])==14 and len(e["undefined"])==30 and len(e["relocs"])==165 and not e["writable"]
  assert layout<=set(e["undefined"]) and all(n in layout or n.startswith("tsl9_runtime_unported_") for n in e["undefined"])
  assert not any(r["type"]==51 for r in e["relocs"])
  bodies,proof,mismatches=check_four(e,static);assert not mismatches
  entry=e["symbols"]["__tsl9_runtime_entry"];assert entry["section"] and entry["type"]==2 and entry["bytes"]==18
  refs=[r for r in e["relocs"] if r["symbol"]["name"]=="__tsl9_runtime_entry"];assert len(refs)==1
  hi=refs[0];assert hi["type"]==23 and hi["addend"]==0 and hi["symbol"]==entry
  lo=[r for r in e["relocs"] if r["section"]==hi["section"] and r["offset"]==hi["offset"]+4];assert len(lo)==1
  lo=lo[0];assert lo["type"]==24 and lo["addend"]==0 and lo["symbol"]["section"]==hi["section"] and lo["symbol"]["value"]==hi["offset"]
  assert "reset" in e["names"][hi["section"]]
  shared=[]
  for name,offset in (("tsl9_periph_can_enqueue_129d8",10),("tsl9_entry_can_consume_12a68",22)):
   q=e["symbols"][name];rs={r["relative_offset"]:r for r in own_relocs(e,name)};h,l=rs[offset],rs[offset+4]
   assert h["type"]==23 and h["addend"]==0 and h["symbol"]["name"]=="__tsl9_can_rx_slots" and not h["symbol"]["section"]
   assert l["type"]==24 and l["addend"]==0 and l["symbol"]["section"]==q["section"] and l["symbol"]["value"]==q["value"]+offset
   shared.append({"function":name,"hi_offset":offset,"hi_type":23,"lo_type":24,"same_auipc_anchor":True,"same_undefined_symbol":"__tsl9_can_rx_slots"})
  assert len([r for r in e["relocs"] if r["type"]==23 and r["symbol"]["name"]=="__tsl9_can_rx_slots"])==2
  prior=[q for q in old["symbols"].values() if q["section"] and q["type"]==2 and q["bytes"]];assert len(prior)==80
  preserved=[]
  for q in prior:
   name=q["name"];assert name in e["symbols"] and e["symbols"][name]["bytes"]==q["bytes"]
   a,b=body(e,name),body(old,name);assert a==b
   preserved.append({"symbol":name,"bytes":len(a),"sha256":hashlib.sha256(a).hexdigest()})
  oldraw,oldtable=table(old);raw,mapped=table(e);assert oldraw==raw and oldtable==mapped
  out=subprocess.run([str(READELF),"-h","-r","-s",str(obj)],capture_output=True,text=True,encoding="utf-8",timeout=20,check=True)
  records.append({"mode":mode,"parent_receipt":str(path),"old_receipt":str(oldpath),"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,"old_object":str(oldobj),"old_object_sha256":sha(oldobj),"exports":e["exports"],"undefined":e["undefined"],"relocations":len(e["relocs"]),"writable_allocated":e["writable"],"four_bodies":bodies,"four_body_relocation_proofs":proof,"runtime_entry_binding":{"actual_symbol":"__tsl9_runtime_entry","defined":True,"reset_hi_section":e["names"][hi["section"]],"hi_offset":hi["offset"],"hi_type":23,"lo_type":24,"same_auipc_anchor":True},"shared_CAN_SRAM":shared,"old_function_count":len(preserved),"old_functions_literal_bytes_preserved":preserved,"old_vector_table":{"words":82,"relocations":62,"data_bytes_and_target_map_preserved":True,"map":mapped},"main_RAM_callback_watchdog_order_preserved_by_body_proof":True,"init_clock_semantics_independently_reviewed":False,"readelf_sha256":hashlib.sha256(out.stdout.encode()).hexdigest()})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({"schema":"R36-independent-main-platform-bindings","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"records":records,"parent_artifacts_independently_parsed":True,"original_executed":False,"authored_target_executed":False,"emulation":False,"network":False,"hardware":False,"linked_image":False,"native_bin":False,"physical_abi_verified":False},indent=2))
if __name__=="__main__":main()
