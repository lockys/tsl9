"""Derive finite instruction/address contracts from owned canonical captures only."""
import hashlib,json,pathlib,struct,re
HERE=pathlib.Path(__file__).resolve().parent
SCOPES=((0x10c16,0x10c48),(0x10c48,0x10cfe),(0x111d2,0x112be),(0x112be,0x1135e),(0x133fa,0x13474),(0x13af0,0x13b5c),(0x196b0,0x19736))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def main():
 paths=[HERE/"candidate-evidence.json",HERE/"helpers-extended-evidence.json",pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in paths};ops={}
 for p in paths[:2]:
  for b in json.loads(p.read_text())["ranges"]:
   for o in b["body"]:
    if o["addr"] in ops:assert ops[o["addr"]]==o
    ops[o["addr"]]=o
 bodies=[];pairs=[];edges=[];outside=[]
 for start,end in SCOPES:
  selected=[o for a,o in sorted(ops.items()) if start<=a<end];assert selected[0]["addr"]==start and selected[-1]["addr"]+selected[-1]["size"]==end and all(a["addr"]+a["size"]==b["addr"] for a,b in zip(selected,selected[1:]))
  raw=bytes.fromhex("".join(o["bytes"] for o in selected));bodies.append({"start":hex(start),"end_exclusive":hex(end),"bytes":len(raw),"instructions":len(selected),"canonical_encoded_bytes_sha256":hashlib.sha256(raw).hexdigest()})
  for i,o in enumerate(selected):
   a=o["addr"];w=int.from_bytes(bytes.fromhex(o["bytes"]),"little")
   if o["size"]==4 and w&127==0x17:
    lo=selected[i+1];v=int.from_bytes(bytes.fromhex(lo["bytes"]),"little");rd=w>>7&31;assert lo["size"]==4 and v>>15&31==rd
    imm=sx(((v>>25)<<5)|(v>>7&31),12) if v&127==0x23 else sx(v>>20,12)
    target=(a+sx(w&0xfffff000,32)+imm)&0xffffffff
    pairs.append({"function":hex(start),"hi_site":hex(a),"lo_site":hex(lo["addr"]),"target":hex(target),"low_opcode":lo["opcode"],"target_body_or_data_contents_read":False})
   if o["type"]=="call" and o["opcode"].startswith("jal ra,"):
    target=int(o["opcode"].rsplit("0x",1)[1],16);edges.append({"function":hex(start),"site":hex(a),"target":hex(target),"callee_body_in_approved_complete_cohort":any(lo<=target<hi for lo,hi in SCOPES)})
  for o in selected:
   if o["type"] in ("cjmp","jmp") and "0x" in o["opcode"]:
    target=int(o["opcode"].rsplit("0x",1)[1],16)
    if not start<=target<end:outside.append({"function":hex(start),"site":hex(o["addr"]),"target":hex(target),"opcode":o["opcode"]})
 assert not outside
 assert sum(x["bytes"] for x in bodies)==992 and sum(x["instructions"] for x in bodies)==352
 helper=next(b for b in json.loads(paths[0].read_text())["ranges"] if b["start"]=="0x15378")
 escapes=[{"site":hex(o["addr"]),"opcode":o["opcode"]} for o in helper["body"] if o["type"] in ("cjmp","jmp") and "0x" in o["opcode"] and not 0x15378<=int(o["opcode"].rsplit("0x",1)[1],16)<0x153b0]
 assert escapes and all(o["opcode"]!="ret" for o in helper["body"])
 assert before=={str(p):sha(p) for p in paths}
 print(json.dumps({"schema":"R55-independent-complete-boundary-classification","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"complete_functions":bodies,"total_instructions":352,"total_bytes":992,"PC_pair_targets":pairs,"direct_calls":edges,"outside_internal_edges":[],"15378_window":{"coverage_complete":False,"full_function_end_unconfirmed":True,"escapes":escapes,"safety_prohibition_asserted":False},"new_original_data_contents_read":[],"canonical_only":True,"fresh_r2":False,"BIN_read":False,"compiled":False,"target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

