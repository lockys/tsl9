"""Eight finite authored ELF counterexamples; no target execution/emulation."""
import copy,json,pathlib
from elf_mode import HERE,sha,parse,check_mode,NAMES
from verify_platform import read
def main():
 inputs=[pathlib.Path(__file__).resolve(),HERE/"elf_mode.py",HERE/"verify_platform.py",HERE/"static-evidence.json",HERE/"green-c.json"];j=read(HERE/"green-c.json");obj=pathlib.Path(j["object"]);inputs.append(obj);before={str(p):sha(p) for p in inputs};e=parse(obj);static=read(HERE/"static-evidence.json");assert not check_mode(e,static)["body_mismatches"]
 def rr(x,fn,off,kind):
  q=x["symbols"][NAMES[fn]];return next(r for r in x["relocs"] if r["section"]==q["section"] and r["offset"]==q["value"]+off and r["type"]==kind)
 def at(x,fn,site):
  q=x["symbols"][NAMES[fn]];return x["sections"][q["section"]][4]+q["value"]+site-fn
 def flip(x,fn,site,byte,mask):
  d=bytearray(x["data"]);d[at(x,fn,site)+byte]^=mask;x["data"]=bytes(d)
 def mode_addend_lost(x):rr(x,0x105c8,38,23)["addend"]=0
 def raw_mode_predicate_changed(x):flip(x,0x105c8,0x105fa,1,1)
 def channel_lowbyte_widened(x):flip(x,0x16b20,0x16b24,3,0x10)
 def copy_ninth_load_moved(x):
  d=bytearray(x["data"]);a,b=at(x,0x19944,0x199b8),at(x,0x19944,0x199bc);d[a:a+4],d[b:b+4]=d[b:b+4],d[a:a+4];x["data"]=bytes(d)
 def copy_source_stride32(x):flip(x,0x19944,0x199b4,2,0x40)
 def bank_store_zeroed(x):flip(x,0x12820,0x12836,2,0x80)
 def duplicate_ordinal_rebound(x):
  q=x["symbols"]["tsl9_mode_table_1a318"];r=next(r for r in x["relocs"] if r["section"]==q["section"] and r["offset"]==q["value"]+12 and r["type"]==35);r["addend"]+=6
 def prefix_relocation_lost(x):x["relocs"].remove(rr(x,0x1291c,8,17))
 cases=[("mode-state BFB4-3 addend remains exact",mode_addend_lost),("raw s0 nonzero predicate cannot become a0 predicate",raw_mode_predicate_changed),("channel low8 truncation cannot widen",channel_lowbyte_widened),("ninth copy load cannot move before first store",copy_ninth_load_moved),("36B source advance cannot become32B",copy_source_stride32),("descriptor bank SB source cannot become zero",bank_store_zeroed),("mode ordinal3 cannot leave duplicated129B8 case",duplicate_ordinal_rebound),("pre-guard clear prefix requires real JAL relocation",prefix_relocation_lost)];rows=[]
 for name,mutate in cases:
  x=copy.deepcopy(e);mutate(x)
  try:check_mode(x,static)
  except (AssertionError,KeyError,StopIteration):rows.append({"case":name,"rejected":True})
  else:raise AssertionError("Accepted mutation: "+name)
 assert before=={str(p):sha(p) for p in inputs}
 print(json.dumps({"schema":"R54-independent-mode-ELF-counterexamples","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"baseline_valid":True,"cases":rows,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

