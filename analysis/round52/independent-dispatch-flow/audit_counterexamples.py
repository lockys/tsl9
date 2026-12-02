"""Finite authored ELF mutations exercising strict checker rejection, never target execution."""
import copy,json,pathlib
from elf_dispatch import HERE,sha,parse,check_dispatch
from verify_platform import read
def main():
 inputs=[pathlib.Path(__file__).resolve(),HERE/"elf_dispatch.py",HERE/"verify_platform.py",HERE/"static-evidence.json",HERE/"green-c.json"];j=read(HERE/"green-c.json");obj=pathlib.Path(j["object"]);inputs.append(obj);before={str(p):sha(p) for p in inputs}
 e=parse(obj);static=read(HERE/"static-evidence.json");assert not check_dispatch(e,static)["body_mismatches"];mode=e["symbols"]["tsl9_dispatch_mode_8294"];root=e["symbols"]["tsl9_runtime_unported_14af8"]
 def rr(x,q,off,kind):return next(r for r in x["relocs"] if r["section"]==q["section"] and r["offset"]==q["value"]+off and r["type"]==kind)
 def local_call_missing(x):x["relocs"].remove(rr(x,root,8,17))
 def mode_addend_zero(x):rr(x,mode,0,23)["addend"]=0
 def lo_wrong_anchor(x):rr(x,mode,4,24)["addend"]+=4
 def opaque_wrong_target(x):rr(x,root,0x14f46-0x14af8,23)["symbol"]=x["symbols"]["__tsl9_state_bfb4"]
 def tail_became_call(x):
  off=0x14b24-0x14af8;s=x["sections"][root["section"]];data=bytearray(x["data"]);data[s[4]+root["value"]+off]^=0x80;x["data"]=bytes(data)
 def common_ret_changed(x):
  off=0x14b72-0x14af8;s=x["sections"][root["section"]];data=bytearray(x["data"]);data[s[4]+root["value"]+off]^=1;x["data"]=bytes(data)
 def ordinal_case_wrong(x):
  q=x["symbols"]["tsl9_dispatch_mode_table_1a33c"];rr(x,q,4,35)["addend"]+=4
 def duplicate_state_ordinal_wrong(x):
  q=x["symbols"]["tsl9_dispatch_bits_table_1a358"];rr(x,q,4*5,35)["addend"]+=4
 tests=[("local mode call must retain real R17",local_call_missing),("mode BFB4-3 cannot become BFB4",mode_addend_zero),("LO24 must use its actual AUIPC anchor",lo_wrong_anchor),("opaque1051C cannot alias mode data",opaque_wrong_target),("rd0 tail cannot become rd1 call",tail_became_call),("common raw-return epilogue bytes cannot change",common_ret_changed),("mode table ordinal cannot shift destination",ordinal_case_wrong),("duplicated state ordinals remain original destination",duplicate_state_ordinal_wrong)]
 results=[]
 for name,mutate in tests:
  x=copy.deepcopy(e);mutate(x)
  try:check_dispatch(x,static)
  except (AssertionError,KeyError,StopIteration):results.append({"case":name,"rejected":True})
  else:raise AssertionError("Accepted adversarial mutation: "+name)
 assert before=={str(p):sha(p) for p in inputs}
 print(json.dumps({"schema":"R52-independent-finite-ELF-counterexamples","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"baseline_valid":True,"cases":results,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

