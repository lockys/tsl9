"""R55 canonical-only bounded event/service review; no fresh engine/BIN/target reads."""
import hashlib,json,pathlib,re
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3]
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
MAIN=((0x111d2,0x112be),(0x112be,0x1135e),(0x13af0,0x13b5c),(0x196b0,0x19736))
WINDOWS=((0x10c48,0x10d20),(0x133fa,0x1343a),(0x15378,0x153b0));ALLOWED=MAIN+WINDOWS
SOURCE=ROOT/"apk-analysis/tsl9-function-hardware/fifty-fourth-round/model-root/experiments/tsl9-contract-model/src/target_ble_services.c"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(65536),b""):h.update(b)
 return h.hexdigest()
def scan():
 out={};buf=[];depth=0;quoted=False;escaped=False
 with CANON.open(encoding="utf-8-sig") as f:
  for chunk in iter(lambda:f.read(4096),""):
   for ch in chunk:
    if not depth:
     if ch=="{":depth=1;buf=[ch];quoted=False;escaped=False
     continue
    buf.append(ch)
    if quoted:
     if escaped:escaped=False
     elif ch=="\\":escaped=True
     elif ch=='"':quoted=False
    elif ch=='"':quoted=True
    elif ch=="{":depth+=1
    elif ch=="}":
     depth-=1
     if not depth:
      raw="".join(buf);m=re.search(r'"addr"\s*:\s*(\d+)',raw);assert m;a=int(m.group(1))
      if a>=0x19736:return out
      if any(lo<=a<hi for lo,hi in ALLOWED):
       sm=re.search(r'"size"\s*:\s*(\d+)',raw);assert sm;size=int(sm.group(1));limit=next(hi for lo,hi in ALLOWED if lo<=a<hi)
       out[a]=json.loads(raw) if a+size<=limit else {"addr":a,"size":size,"partial_scope_record_not_decoded":True}
 return out
def main():
 before={str(p):sha(p) for p in (CANON,SOURCE,pathlib.Path(__file__).resolve())};assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 ops=scan();rows=[]
 for lo,hi in ALLOWED:
  selected=[o for a,o in sorted(ops.items()) if lo<=a<hi and not o.get("partial_scope_record_not_decoded")];partial=[o for a,o in sorted(ops.items()) if lo<=a<hi and o.get("partial_scope_record_not_decoded")]
  assert selected and selected[0]["addr"]==lo and all(a["addr"]+a["size"]==b["addr"] for a,b in zip(selected,selected[1:]))
  raw=bytes.fromhex("".join(o["bytes"] for o in selected));end=selected[-1]["addr"]+selected[-1]["size"];assert len(raw)==end-lo and end<=hi
  if (lo,hi) in MAIN:assert end==hi and not partial
  rows.append({"start":hex(lo),"requested_end_exclusive":hex(hi),"retained_end_exclusive":hex(end),"bytes":len(raw),"instructions":len(selected),"complete_scope_supplied":(lo,hi) in MAIN,"helper_window_boundary_not_yet_function_assertion":(lo,hi) in WINDOWS,"cross_boundary_record_metadata_only":partial,"canonical_encoded_bytes_sha256":hashlib.sha256(raw).hexdigest(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in selected]})
 text=SOURCE.read_text();start=text.index("/* Original 0x1950c..0x19512");end=text.index("/* Original",start+12);block=text[start:end].strip();assert "li a0, 3" in block and "tsl9_rtc_startup_1950c" in block
 assert before=={str(p):sha(p) for p in (CANON,SOURCE,pathlib.Path(__file__).resolve())}
 print(json.dumps({"schema":"R55-independent-canonical-service-events-candidates","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"ranges":rows,"existing1950C_alias_candidate":{"source":str(SOURCE),"symbol":"tsl9_rtc_startup_1950c","bytes":6,"block":block},"scope_stage":"canonical/source-only; no fresh-r2/BIN read or compilation","new_data_content_reads":[],"excluded_bodies_not_decoded_or_retained":True,"original_or_authored_target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

