"""Table-expression reviewer; imported into own drivers with actual ELF helpers.

No target execution. `contents` is only for authored host negative probes;
ordinary artifact review always reads the original ELF object unchanged.
"""
def table_review(o,contents=None):
 root=sym(o,'tsl9_runtime_unported_14af8');proofs=[];failures=0;tables=[]
 for expected in TABLES:
  hits=[s for s in o['symbols'] if s['type']==1 and s['size']==expected['bytes']];assert len(hits)==1
  table=hits[0];section=o['sections'][table['section']];literal=(contents or {}).get(table['name'],body(o,table['name']));assert len(literal)==expected['bytes']
  header=section['flags']&7==2 and section['alignment']>=4 and table['value']%4==0
  rr=[r for r in o['relocations'] if r['section']==table['section'] and table['value']<=r['offset']<table['value']+table['size']]
  for e in expected['entries']:
   ordinal=e['ordinal'];records=[r for r in rr if r['offset']==table['value']+ordinal*4];add=[r for r in records if r['type']==35];sub=[r for r in records if r['type']==39];word=int.from_bytes(literal[ordinal*4:ordinal*4+4],'little');ok=False
   if len(records)==2 and len(add)==len(sub)==1:
    a,b=add[0],sub[0]
    # R_RISCV_ADD32/SUB32 as observed in the actual compiler output.
    # Include the real literal term, never mask it away or assume it is zero.
    ok=header and a['defined'] and b['defined'] and a['symbol_section']==root['section'] and (a['symbol_value']+a['addend']+word)&0xffffffff==(root['value']+e['root_case_offset'])&0xffffffff and b['symbol_section']==table['section'] and b['symbol_value']+b['addend']==table['value']
   failures+=not ok;proofs.append({'table':table['name'],'original_base':expected['base'],'ordinal':ordinal,'original_signed32_offset':e['signed32_offset'],'original_target':e['target'],'root_case_offset':e['root_case_offset'],'actual_literal_u32':word,'actual_relocation_types':[r['type'] for r in records],'ADD32':add[0] if len(add)==1 else None,'SUB32':sub[0] if len(sub)==1 else None,'case_minus_exact_table_base':bool(ok),'verified':bool(ok)})
  tables.append({'name':table['name'],'original_base':expected['base'],'bytes':table['size'],'section_flags':section['flags'],'alignment':section['alignment'],'ordinal_entries':len(expected['entries']),'actual_relocations':len(rr)})
 return {'tables':tables,'entry_proofs':proofs,'failure_count':int(failures),'actual_schema':{'ADD32':35,'SUB32':39},'duplicate_ordinals_preserved':len([x for x in proofs if x['original_base']=='0x1a358' and x['original_target']=='0x1515c'])==3,'physical_placement_or_ABI_proved':False}
