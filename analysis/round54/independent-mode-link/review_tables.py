"""R54 exact named table review; only host ELF metadata and supplied literal bytes."""
def table_review(o,contents=None):
 root=sym(o,'tsl9_runtime_unported_1291c');expected=TABLES[0];table=sym(o,'tsl9_mode_table_1a318');assert table['type']==1 and table['size']==28
 section=o['sections'][table['section']];literal=(contents or {}).get(table['name'],body(o,table['name']));assert len(literal)==28
 header=section['flags']&7==2 and section['alignment']>=4 and table['value']%4==0
 rr=[r for r in o['relocations'] if r['section']==table['section'] and table['value']<=r['offset']<table['value']+28];proofs=[]
 for e in expected['entries']:
  records=[r for r in rr if r['offset']==table['value']+e['ordinal']*4];add=[r for r in records if r['type']==35];sub=[r for r in records if r['type']==39];word=int.from_bytes(literal[e['ordinal']*4:e['ordinal']*4+4],'little');ok=False
  if len(records)==2 and len(add)==len(sub)==1:
   a,b=add[0],sub[0];ok=header and a['defined'] and b['defined'] and a['symbol_section']==root['section'] and (a['symbol_value']+a['addend']+word)&0xffffffff==(root['value']+e['root_case_offset'])&0xffffffff and b['symbol_section']==table['section'] and b['symbol_value']+b['addend']==table['value']
  proofs.append({'table':table['name'],'ordinal':e['ordinal'],'original_signed32_offset':e['signed32_offset'],'original_target':e['target'],'root_case_offset':e['root_case_offset'],'actual_literal_u32':word,'actual_relocation_types':[r['type'] for r in records],'ADD32':add[0] if len(add)==1 else None,'SUB32':sub[0] if len(sub)==1 else None,'case_minus_exact_table_base':bool(ok),'verified':bool(ok)})
 return {'table':table['name'],'bytes':28,'section_flags':section['flags'],'alignment':section['alignment'],'ordinal_entries':7,'actual_relocations':len(rr),'entry_proofs':proofs,'failure_count':sum(not x['verified'] for x in proofs),'actual_schema':{'ADD32':35,'SUB32':39},'duplicate_ordinals_preserved':proofs[2]['root_case_offset']==proofs[3]['root_case_offset']==156,'physical_placement_or_ABI_proved':False}

