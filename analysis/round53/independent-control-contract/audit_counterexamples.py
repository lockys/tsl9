"""Finite authored ELF mutations; no target execution or emulation."""
import copy,json,pathlib
from elf_control import HERE,sha,parse,check_control,NAMES
from verify_platform import read
def main():
 inputs=[pathlib.Path(__file__).resolve(),HERE/"elf_control.py",HERE/"verify_platform.py",HERE/"static-evidence.json",HERE/"green-c.json"];j=read(HERE/"green-c.json");obj=pathlib.Path(j["object"]);inputs.append(obj);before={str(p):sha(p) for p in inputs};e=parse(obj);static=read(HERE/"static-evidence.json");assert not check_control(e,static)["body_mismatches"]
 def rr(x,fn,off,kind):
  q=x["symbols"][NAMES[fn]];return next(r for r in x["relocs"] if r["section"]==q["section"] and r["offset"]==q["value"]+off and r["type"]==kind)
 def patch(x,fn,off,byte,xor):
  q=x["symbols"][NAMES[fn]];s=x["sections"][q["section"]];a=bytearray(x["data"]);a[s[4]+q["value"]+off+byte]^=xor;x["data"]=bytes(a)
 def no_negative_addend(x):rr(x,0x8282,0,23)["addend"]=0
 def wrong_record_addend(x):rr(x,0x829e,14,23)["addend"]=0
 def wrong_store_register(x):patch(x,0x10564,24,2,0x10)
 def wrong_S_anchor(x):rr(x,0x10564,24,25)["addend"]+=4
 def missing_local_call(x):x["relocs"].remove(rr(x,0x10564,4,17))
 def wrong_indirect_register(x):patch(x,0x106b8,10,0,0x80)
 def normalized_raw_result(x):
  q=x["symbols"][NAMES[0x106b8]];s=x["sections"][q["section"]];a=bytearray(x["data"]);at=s[4]+q["value"]+42;a[at:at+2]=bytes.fromhex("0145");x["data"]=bytes(a)
 def counter_no_u8_truncation(x):patch(x,0x10642,28,3,0x10)
 cases=[("BFB4-4 cannot become BFB4",no_negative_addend),("record origin addend512 cannot vanish",wrong_record_addend),("SB rs2 cannot be hidden by S relocation mask",wrong_store_register),("LO25 must use own AUIPC anchor",wrong_S_anchor),("local8282 call requires actual R17",missing_local_call),("indirect call source register remains exact",wrong_indirect_register),("106E2 raw result cannot become zero",normalized_raw_result),("1065E byte truncation cannot widen",counter_no_u8_truncation)];rows=[]
 for name,mutate in cases:
  x=copy.deepcopy(e);mutate(x)
  try:check_control(x,static)
  except (AssertionError,KeyError,StopIteration):rows.append({"case":name,"rejected":True})
  else:raise AssertionError("Accepted mutation: "+name)
 assert before=={str(p):sha(p) for p in inputs}
 print(json.dumps({"schema":"R53-independent-control-ELF-counterexamples","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"baseline_valid":True,"cases":rows,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

