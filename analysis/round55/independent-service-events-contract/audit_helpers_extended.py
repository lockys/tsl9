"""R55 supplemental canonical-only helper windows; earlier capture remains immutable."""
import hashlib,json,pathlib
import audit_candidates as first
HERE=pathlib.Path(__file__).resolve().parent
SCOPES=((0x10c16,0x10cfe),(0x133fa,0x134a0))
def main():
 guard=[first.CANON,HERE/"audit_candidates.py",pathlib.Path(__file__).resolve()];before={str(p):first.sha(p) for p in guard};assert before[str(first.CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
 first.ALLOWED=SCOPES;ops=first.scan();rows=[]
 for lo,hi in SCOPES:
  selected=[o for a,o in sorted(ops.items()) if lo<=a<hi and not o.get("partial_scope_record_not_decoded")];partial=[o for a,o in sorted(ops.items()) if lo<=a<hi and o.get("partial_scope_record_not_decoded")]
  assert selected and selected[0]["addr"]==lo and all(a["addr"]+a["size"]==b["addr"] for a,b in zip(selected,selected[1:]))
  raw=bytes.fromhex("".join(o["bytes"] for o in selected));end=selected[-1]["addr"]+selected[-1]["size"];assert len(raw)==end-lo and end<=hi
  rows.append({"start":hex(lo),"requested_end_exclusive":hex(hi),"retained_end_exclusive":hex(end),"bytes":len(raw),"instructions":len(selected),"window_not_single_function_assertion":True,"cross_boundary_metadata_only":partial,"canonical_encoded_bytes_sha256":hashlib.sha256(raw).hexdigest(),"body":[{k:o[k] for k in ("addr","size","bytes","opcode","type")} for o in selected]})
 assert before=={str(p):first.sha(p) for p in guard}
 print(json.dumps({"schema":"R55-independent-extended-helper-windows","pass":True,"source_tool_sha256":before,"guards_unchanged":True,"ranges":rows,"coverage_stage":"canonical-only complete-boundary classification pending","fresh_r2":False,"BIN_read":False,"compiled":False,"new_data_content_reads":[],"protected_or_13CC8_body_decoded":False,"target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))
if __name__=="__main__":main()

