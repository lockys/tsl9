/* R80 conditional metadata proposal. No BIN/data payload/target/tool execution. */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const D='C:/Users/locky/Documents/projects/re-tsl9',HERE=__dirname;
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const requireTrue=(p,m)=>{if(!p)throw Error(m);}, hx=n=>'0x'+n.toString(16);
const identity={manifest:'fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94',verification:'14002f1d71d82576dc6b09ffff8bb3391059f714d4441c9797d3e6498cc9f656',memory:'1a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc',platform:'b606f15097b90f0d17c56a8a42f48c47da4028d1d2561ff21504b8ec672f8241'};
const inputs=[];
function read(file,expected){const resolved=path.resolve(D,file);requireTrue(resolved.startsWith(path.resolve(D)+path.sep),'D path escape');const b=fs.readFileSync(resolved);const sha=hash(b);if(expected)requireTrue(sha===expected,'input drift '+file);inputs.push({file,bytes:b.length,sha256:sha});return b;}
const manifest=JSON.parse(read('export-manifest.json',identity.manifest)),verification=JSON.parse(read('verification-r79.json',identity.verification));
function product(file){const m=manifest.files.find(x=>x.file===file);requireTrue(m,'not in sealed D manifest '+file);const b=read(file,m.sha256);requireTrue(b.length===m.bytes,'source size drift');return b;}
const prefix='experiments/tsl9-lookup-domain-closure/';
const closure=JSON.parse(product(prefix+'layout/closure.json'));
const callbackPlan=JSON.parse(product(prefix+'layout/callback-native-plan.json'));
product(prefix+'layout/coalesce-ro.ld');product(prefix+'layout/runtime-known-memory.ld');
for(const name of ['target_lookup_domain_closure.c','target_callback_native_r79.c','target_callback_native_r79.h','target_callback_tables_r79.c','target_callback_tables_r79.h'])product(prefix+'src/'+name);
function elf(b){
 requireTrue(b.subarray(0,7).toString('hex')==='7f454c46010101','ELF32 little endian');requireTrue(b.readUInt16LE(16)===1&&b.readUInt16LE(18)===243,'ET_REL/RISC-V');
 const off=b.readUInt32LE(32),count=b.readUInt16LE(48),strings=b.readUInt16LE(50),sections=[];
 for(let i=0;i<count;i++){const p=off+i*40;sections.push({index:i,name_offset:b.readUInt32LE(p),type:b.readUInt32LE(p+4),flags:b.readUInt32LE(p+8),sh_addr:b.readUInt32LE(p+12),file_offset:b.readUInt32LE(p+16),bytes:b.readUInt32LE(p+20),link:b.readUInt32LE(p+24),info:b.readUInt32LE(p+28),alignment:b.readUInt32LE(p+32),entry_size:b.readUInt32LE(p+36)});}
 const str=(s,n)=>b.toString('utf8',s.file_offset+n,b.indexOf(0,s.file_offset+n));
 const sourceMembers=closure.output_groups.flatMap(g=>(g.members??[]).map(m=>({name:m.input_section,va:m.original_va,bytes:m.bytes})));
 for(const s of sections){s.name=str(sections[strings],s.name_offset);const m=/^\.tsl9_(code|ro)_([0-9a-f]+)$/.exec(s.name);s.original_va=m?parseInt(m[2],16):null;if(s.name==='.tsl9_runtime_ram')s.original_va=0x20004000;if(s.original_va===null){const x=sourceMembers.find(m=>m.name===s.name);if(x)s.original_va=x.va;}}
 const tables=sections.filter(s=>s.type===2);requireTrue(tables.length===1,'one ordinary SYMTAB expected');const table=tables[0],symbolStrings=sections[table.link],symbols=[];
 for(let p=table.file_offset;p<table.file_offset+table.bytes;p+=table.entry_size){const si=b.readUInt16LE(p+14),value=b.readUInt32LE(p+4),owner=sections[si];symbols.push({index:symbols.length,name:str(symbolStrings,b.readUInt32LE(p)),value,size:b.readUInt32LE(p+8),info:b[p+12],other:b[p+13],type:b[p+12]&15,binding:b[p+12]>>4,visibility:b[p+13]&3,section_index:si,section_name:owner?.name??null,original_va:owner?.original_va!==null&&owner?.original_va!==undefined?owner.original_va+value:null});}
 const relas=[];for(const s of sections.filter(s=>s.type===4)){requireTrue(s.link===table.index&&s.entry_size===12,'RELA format');for(let p=s.file_offset;p<s.file_offset+s.bytes;p+=12){const ri=b.readUInt32LE(p+4);relas.push({index:relas.length,rela_section:s.name,rela_ordinal:(p-s.file_offset)/12,target_section_index:s.info,target_section_name:sections[s.info].name,offset:b.readUInt32LE(p),type:ri&255,symbol_index:ri>>>8,addend:b.readInt32LE(p+8)});}}
 return {sections,symbols,relas};
}
let variants=[];
for(const lang of verification.actual_destination_languages){
 const prodFile=path.relative(path.resolve(D),path.resolve(lang.producer)).replaceAll('\\','/');const producer=JSON.parse(read(prodFile,lang.producer_sha256));
 read(path.relative(path.resolve(D),path.resolve(lang.audit)).replaceAll('\\','/'),lang.audit_sha256);
 const dir=path.dirname(prodFile);const memory=elf(read((dir+'/known-memory.o').replaceAll('\\','/'),identity.memory));const platform=elf(read((dir+'/coalesced-platform.o').replaceAll('\\','/'),identity.platform));
 variants.push({mode:lang.mode,memory,platform,producer_schema:producer.schema});
}
requireTrue(variants.length===2&&hash(Buffer.from(JSON.stringify(variants[0].memory)))===hash(Buffer.from(JSON.stringify(variants[1].memory))),'C/CPP memory metadata equal');
requireTrue(hash(Buffer.from(JSON.stringify(variants[0].platform)))===hash(Buffer.from(JSON.stringify(variants[1].platform))),'C/CPP platform metadata equal');
const E=variants[0].memory, P=variants[0].platform;
const candidate={start:0x1a2d0,end_exclusive:0x1a8f4,bytes:1572};
const intersects=(a,b)=>a.start<b.end_exclusive&&b.start<a.end_exclusive;
const allocated=E.sections.filter(s=>(s.flags&2)&&s.bytes>0);
requireTrue(allocated.every(s=>s.original_va!==null),'allocated section lacks original-VA metadata');
const affected=allocated.filter(s=>intersects({start:s.original_va,end_exclusive:s.original_va+s.bytes},candidate)).sort((a,b)=>a.original_va-b.original_va);
requireTrue(affected.length===8,'eight old affected sections');
const ids=new Set(affected.map(s=>s.index));
const union={start:Math.min(candidate.start,...affected.map(s=>s.original_va)),end_exclusive:Math.max(candidate.end_exclusive,...affected.map(s=>s.original_va+s.bytes))};union.bytes=union.end_exclusive-union.start;
const oldBytes=affected.reduce((n,s)=>n+s.bytes,0);
const allUnionOwners=allocated.filter(s=>intersects({start:s.original_va,end_exclusive:s.original_va+s.bytes},union));
requireTrue(allUnionOwners.length===affected.length&&allUnionOwners.every(s=>ids.has(s.index)),'extra owner in extended suffix/prefix union');
let parts=[],cursor=candidate.start;
for(const s of affected){const start=Math.max(candidate.start,s.original_va),end=Math.min(candidate.end_exclusive,s.original_va+s.bytes);if(start>cursor)parts.push({start:cursor,end_exclusive:start,bytes:start-cursor,status:'NEW_original_bytes_required_if_admitted'});if(end>start)parts.push({start,end_exclusive:end,bytes:end-start,status:'existing',owner:s.name});cursor=Math.max(cursor,end);}
if(cursor<candidate.end_exclusive)parts.push({start:cursor,end_exclusive:candidate.end_exclusive,bytes:candidate.end_exclusive-cursor,status:'NEW_original_bytes_required_if_admitted'});
const gaps=parts.filter(x=>x.status.startsWith('NEW')),newBytes=gaps.reduce((n,x)=>n+x.bytes,0),overlapBytes=candidate.bytes-newBytes;
requireTrue(union.start===0x1a2d0&&union.end_exclusive===0x1ab6c&&union.bytes===2204&&oldBytes===2152&&newBytes===52&&overlapBytes===1520,'finite union changed');
const flatten=[];
for(const s of affected){const g=closure.output_groups.find(g=>g.output_section===s.name);requireTrue(g&&g.bytes===s.bytes,'source group mismatch');for(const member of g.members){const nested=closure.coalesced_groups.find(c=>c.input_section===member.input_section);if(nested){for(const x of nested.parts)flatten.push({...x,retained:true,source_output:s.name});}else flatten.push({start:member.original_va,end_exclusive:member.original_va+member.bytes,bytes:member.bytes,input_section:member.input_section,retained:true,source_output:s.name});}}
requireTrue(flatten.length===13&&flatten.reduce((n,x)=>n+x.bytes,0)===2152,'seven simple groups plus six A76C leaves');
const recipe=[...flatten,...gaps.map(g=>({...g,input_section:null,retained:false,status:'conditional new52B; exact original bytes only'}))].sort((a,b)=>a.start-b.start);
let at=union.start;for(const x of recipe){requireTrue(x.start===at,'recipe gap or duplicate');requireTrue(!/union_1a76c|union_1a18c/.test(x.input_section??''),'do not feed an output union back as input');x.new_output_offset=x.start-union.start;at=x.end_exclusive;}requireTrue(at===union.end_exclusive&&recipe.length===15,'complete flattened coverage');
const symbols=E.symbols.filter(s=>ids.has(s.section_index)).map(s=>({...s,new_value:s.original_va-union.start,new_owner:'.tsl9_ro_0001a2d0',preserve_name_binding_type_visibility_and_size:s.type!==3,section_symbol_policy:s.type===3?'remap references to merged SECTION symbol and rebase addend; preserve old section view in ledger':null}));
requireTrue(symbols.every(s=>s.new_value>=0&&s.new_value+s.size<=union.bytes),'all old views fit full union');
const moves=E.relas.map(r=>{
 const target=E.sections[r.target_section_index],sym=E.symbols[r.symbol_index],sowner=E.sections[sym.section_index];
 const locMove=ids.has(target.index),symMove=ids.has(sym.section_index),sectionRef=symMove&&sym.type===3;
 const oldP=target.original_va===null?null:target.original_va+r.offset;
 const newOffset=locMove?r.offset+target.original_va-union.start:r.offset;
 const newP=locMove?union.start+newOffset:oldP;
 const oldSA=sym.original_va===null?null:sym.original_va+r.addend;
 const addend=sectionRef?r.addend+sowner.original_va+sym.value-union.start:r.addend;
 const newSA=sym.original_va===null?null:sectionRef?union.start+addend:sym.original_va+addend;
 requireTrue(oldP===newP&&oldSA===newSA,'RELA S+A/P migration changed');
 return {...r,symbol_name:sym.name,symbol_type:sym.type,symbol_binding:sym.binding,symbol_section:sym.section_name,symbol_original_va:sym.original_va,old_place:oldP,new_offset:newOffset,new_target_section:locMove?'.tsl9_ro_0001a2d0':target.name,new_symbol_value:symMove&&!sectionRef?sym.original_va-union.start:sym.value,new_addend:addend,remap_SECTION_symbol:sectionRef,location_rebased:locMove,symbol_owner_rebased:symMove,old_S_plus_A:oldSA,new_S_plus_A:newSA};
});
const locRelas=moves.filter(r=>r.location_rebased),inbound=moves.filter(r=>r.symbol_owner_rebased),sectionRefs=moves.filter(r=>r.remap_SECTION_symbol);
requireTrue(E.relas.length===5654&&locRelas.length===567,'RELA counts drift');
const functions=E.symbols.filter(s=>s.type===2&&s.section_index!==0),objects=E.symbols.filter(s=>s.type===1&&s.section_index!==0);
requireTrue(functions.length===771&&symbols.every(s=>s.type!==2),'old FUNC metadata unaffected');
const init=E.symbols.filter(s=>s.name==='__tsl9_data_load'&&s.section_index!==0);requireTrue(init.length===1&&init[0].original_va===0x1a7e0&&init[0].size===136,'one initializer view');
requireTrue(!allocated.some(s=>s.name==='.tsl9_runtime_initializer'),'no second initializer physical section');
const protectedA18C=allocated.find(s=>s.name==='.tsl9_ro_0001a18c');requireTrue(protectedA18C&&protectedA18C.bytes===274&&!ids.has(protectedA18C.index),'A18C protected outside candidate');
const protectedTables=callbackPlan.tables.map(t=>({jump_pc:t.jump_pc,table_base:t.table_base,bytes:t.bytes,raw_sha256:t.raw_sha256,owner:protectedA18C.name,new_allocation:false,unchanged:true}));requireTrue(protectedTables.length===2&&protectedTables.reduce((n,t)=>n+t.bytes,0)===96,'R79 two table identities');
const ro=allocated.filter(s=>(s.flags&4)===0&&s.type===1).reduce((n,s)=>n+s.bytes,0);
const platformAlloc=P.sections.filter(s=>(s.flags&2)&&s.bytes>0);
const affectedPlatform=platformAlloc.filter(s=>s.original_va!==null&&intersects({start:s.original_va,end_exclusive:s.original_va+s.bytes},candidate));
requireTrue(affectedPlatform.length===8&&affectedPlatform.reduce((n,s)=>n+s.bytes,0)===2152,'platform affected allocation agrees');
const provider='__tsl9_ble_event_ro_1a2d0',undef=E.symbols.filter(s=>s.section_index===0&&s.name),oldProvider=undef.filter(s=>s.name===provider);requireTrue(oldProvider.length===1&&undef.length===4,'one existing BLE UND');
const proposedCounts={platform_allocated_sections_before:platformAlloc.length,platform_allocated_sections_after:platformAlloc.length-7,memory_allocated_sections_before:allocated.length,memory_allocated_sections_after:allocated.length-7,readonly_bytes_before:ro,readonly_bytes_after:ro+newBytes,relocations_before:E.relas.length,relocations_after:E.relas.length,function_names_before:functions.length,function_names_after:functions.length,undefined_before:undef.length,undefined_after_if_admitted:undef.length-1};
requireTrue(platformAlloc.length===677&&allocated.length===675&&ro===4633,'physical baseline counts');
const contract={schema:'R80-independent-BLE-overlap-contract-v1',conditional:true,domain_or_physical_read_extent_proved:false,original_object_extent_proved:false,candidate,union,selected_original_view_bytes_if_admitted:1572,old_allocated_bytes_in_union:oldBytes,existing_overlap_with_candidate_bytes:overlapBytes,new_physical_bytes_if_admitted:newBytes,new_gaps:gaps,retained_prefix_before_candidate_bytes:0,retained_suffix_after_candidate:{start:candidate.end_exclusive,end_exclusive:union.end_exclusive,bytes:union.end_exclusive-candidate.end_exclusive},affected_sections:affected,flattened_old_leaf_parts:flatten,one_pass_recipe:recipe,never_keep_output_union_as_own_input:true,initializer:{...init[0],new_owner:'.tsl9_ro_0001a2d0',new_value:init[0].original_va-union.start,physical_allocations:1,source_sha256:closure.memory.initializer.sha256},protected_A18C:{...protectedA18C,tables:protectedTables,all_its_relocations_unchanged:moves.filter(r=>r.target_section_index===protectedA18C.index)},symbols_to_preserve:symbols,affected_type_counts:symbols.reduce((a,s)=>(a[s.type]=(a[s.type]??0)+1,a),{}),all_old_FUNC_count_preserved:functions.length,all_old_OBJECT_count:objects.length,all_old_relocation_count:E.relas.length,relocations_at_rebased_places:locRelas,relocations_referencing_rebased_symbols:inbound,section_symbol_reference_migrations:sectionRefs,relocation_semantics_preserved:{same_place_P:true,same_S_plus_A:true,same_type:true,old_symbol_visibility_binding_type_size_preserved_except_explicit_new_UND_provider:true,all5654_meanings_retained:true,no_relax_or_reference_erasure:true},provider_transition:{name:provider,old_undefined:oldProvider[0],proposed_original_va:candidate.start,proposed_type:'OBJECT view',proposed_size:candidate.bytes,new_owner:'.tsl9_ro_0001a2d0',new_value:0,only_after_explicit_finite_data_admission:true,references:moves.filter(r=>r.symbol_name===provider)},proposed_counts:proposedCounts,CPP_metadata_equal:true,source_inputs:inputs,old_RO_payload_not_decoded:true,new_original_BIN_or_data_not_read:true,network:false,target_executed:false,emulation:false,producer_or_compiler_run:false,product_or_D_or_old_seals_mutated:false,remaining_unknowns:['source-domain bound and physical ROM consumption belong to other worker','every new52B byte must come from exactly admitted original view, never zero-filled/invented','future producer must verify original overlapping bytes and resolved relocations; this task is metadata only','ROM identity/ABI/callability, root/RAM/IRQ/stack/VMA/LMA/OTA remain unproved']};
fs.writeFileSync(path.join(HERE,'contract.json'),JSON.stringify(contract,null,2)+'\n');
contract.affected_platform_sections=affectedPlatform;
contract.symbol_carrier_policy={named_records:33,named_OBJECT_records:20,named_mapping_NOTYPE_records:13,anonymous_SECTION_records:8,anonymous_SECTION_records_referenced_by_RELA:0,named_records_preserve_binding_visibility_type_size:true,section_views_archived_with_original_owner_and_new_offset:true,may_use_one_physical_SECTION_carrier_without_duplicate_payload:true};
contract.relocation_semantics_preserved.numeric_S_plus_A_check_for_defined_mapped_symbols_only=true;
contract.relocation_semantics_preserved.other_symbols_retain_exact_symbol_and_addend=true;
contract.future_stage_count_formula='platform677+2 new gap sections-10 consumed inputs+1 union=670; memory675-8 old owners+1 union=668';
contract.extended_union_allocation_fixed_point_checked=true;
contract.no_other_allocated_owner_in_extended_prefix_or_suffix=true;
contract.independent_source_domain={seal_sha256_from_parent:'8407743eba751f4d9214c710aaee57c0e31f55c0749c35e64d68ece1777f1562',not_reanalysed_here:true,conditional_view_only:true,physical_byte_unit_or_no_overread_not_documented:true,byte_unit_and_no_overread_are_model_premises:true};
fs.writeFileSync(path.join(HERE,'contract.json'),JSON.stringify(contract,null,2)+'\n');
const ledger={schema:'R80-complete-retained-ELF-metadata-ledger',sections:E.sections,symbols:E.symbols,relocations:moves,C_CPP_identical:true,source_memory_sha256:identity.memory};fs.writeFileSync(path.join(HERE,'preservation-ledger.json'),JSON.stringify(ledger,null,2)+'\n');
const out={passed:true,conditional:true,source_view_bytes:1572,affected_old_sections:8,old_allocated_bytes:2152,candidate_existing_overlap_bytes:1520,new_physical_bytes:52,union_bytes:2204,flattened_old_parts:13,final_recipe_parts:15,symbols_in_affected_sections:symbols.length,relocations_at_rebased_places:locRelas.length,inbound_relocations:inbound.length,SECTION_reference_migrations:sectionRefs.length,initializer_allocations:1,C_CPP_metadata_equal:true,counts:proposedCounts,network:false,new_original_payload:false,target_executed:false};
fs.writeFileSync(path.join(HERE,'check.json'),JSON.stringify(out,null,2)+'\n');
const text=[];
text.push('# R80 independent BLE overlap contract','',
 'Conditional metadata-only proposal. The candidate1A2D0..1A8F4 view and physical read domain belong to the independent source-domain worker. This task did not read new BIN/canonical data/ROM/identity payload, run a producer/compiler/r2/target/emulator, access network, or modify D/product/old seals. No payload admission or physical/object-extent claim is made here.','',
 '## Exact current baseline','',
 'D: C:/Users/locky/Documents/projects/re-tsl9. export-manifest.json SHA-256fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94; verification-r79.json SHA-25614002f1d71d82576dc6b09ffff8bb3391059f714d4441c9797d3e6498cc9f656. The actual C and C++ known-memory.o bytes are identical, SHA-2561a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc. Both coalesced-platform.o bytes are identical, SHA-256b606f15097b90f0d17c56a8a42f48c47da4028d1d2561ff21504b8ec672f8241. Both metadata parses independently agree.',
 '', 'A18C is274B,1A18C..1A29E. The1024B group isA76C,1A76C..1AB6C. This corrects an earlier message premise, without modifying the old layout.',
 '', '## Proposed one physical union','',
 '| Quantity | Exact result |','|---|---|',
 '| Conditional original selected view | 1A2D0..1A8F4,1572B |',
 '| Existing allocation inside that view | 1520B |',
 '| New prefix | 1A2D0..1A300,48B |',
 '| New internal gap | 1A338..1A33C,4B |',
 '| New physical bytes | 52B |',
 '| Eight old owners, full allocation | 2152B |',
 '| Minimum complete union | 1A2D0..1AB6C,2204B |',
 '| Already-retained right suffix beyond candidate | 1A8F4..1AB6C,632B |',
 '', 'Do not truncate the right suffix: __tsl9_rf_queue_lookup remains its complete1024B view and __tsl9_opaque_address_1a7c8 remains512B. New52B must come only from the explicitly admitted original source view after review; neither gap may be invented or zero-filled.',
 '', '| Old output owner | Original interval, half open | Bytes | New offset |', '|---|---|---:|---:|');
for(const s of affected)text.push(`| ${s.name} | ${hx(s.original_va)}..${hx(s.original_va+s.bytes)} | ${s.bytes} | ${s.original_va-union.start} |`);
text.push('', '## Flatten once from leaf input objects','',
 'Keep the existing lookup C and callback C/H definitions intact. The seven simple RO owners have seven existing leaf sections; the A76C composite group has six leaf parts. Use those13 leaves plus the two new gap sections in one15-part union. Do not KEEP the same-pass output .rodata.tsl9_r78_union_1a76c as an input; do not link the already-coalesced platform back to fabricate flattened parts. Build the new union from the existing uncoalesced input objects in the active producer pipeline.',
 '', '| Leaf input | Original interval | Bytes | New offset |', '|---|---|---:|---:|');
for(const x of recipe)text.push(`| ${x.input_section??'NEW: exact admitted original bytes only'} | ${hx(x.start)}..${hx(x.end_exclusive)} | ${x.bytes} | ${x.new_output_offset} |`);
text.push('', 'All leaves and gaps are contiguous and disjoint at their exact source offsets. Existing alignment is preserved; the proposed base is4-byte aligned. The newly named view has offset0/size1572 inside the2204B backing, not a second1572B allocation.',
 '', '## Symbols, relocations and initializer','',
 'contract.json lists all41 affected symbol records:20 named OBJECTs,13 named mapping NOTYPEs,8 anonymous SECTION carriers. Preserve the33 named records with binding, visibility, type, size and original-VA meaning. Map old owner-relative values to oldVA−1A2D0. Archive all eight old section views; a merged SECTION carrier may replace their anonymous carriers without a duplicate physical allocation. No current RELA references those eight anonymous carriers, so no SECTION-target addend migration is needed in this exact baseline.',
 '', '567 existing RELAs have places inside the eight old owners; rebase their r_offset while keeping original P.295 existing RELAs reference symbols owned by those sections; their named symbol values move with owner offset while preserving defined S+A. These sets are not assumed disjoint. All5654 RELAs, including untouched code, are retained in preservation-ledger.json with type, symbol, addend, old P and proposed offset/owner. Defined mapped targets pass integer P/S+A equality; undefined or absolute targets retain their existing symbolic identities/addends. This arithmetic is not a linker or target execution result.',
 '', 'All771 FUNC identities remain unaffected; no affected owner contains a FUNC. A18C and its48 R79 ADD32/SUB32 relocations for the68B/28B tables remain completely outside the merge. Retain both resolved table meanings and all code references.',
 '', 'Initializer __tsl9_data_load has a single136B view at1A7E0, inside the908B leaf .rodata.tsl9_r78_fragment_1a7e0. It becomes offset1296 in the new union. Do not re-emit .rodata.tsl9_init_image or .tsl9_runtime_initializer as an extra physical section. This task checks one current view/physical ownership, not physical stack/RAM correctness.',
 '', '## Conditional final counts','',
 '| Metric | Current | If admitted and merged exactly |', '|---|---:|---:|',
 '| Platform allocated sections | 677 | 670 |',
 '| Memory allocated sections | 675 | 668 |',
 '| Readonly bytes | 4633 | 4685 |',
 '| RELA records | 5654 | 5654 |',
 '| FUNC names | 771 | 771 |',
 '| UND | 4 | 3 |',
 '', 'With two new gap input sections, platform count is677+2−10 consumed inputs+1 union=670. The memory owner mapping is675−8+1=668. No standalone gap sections remain allocated after coalescing.',
 '', 'Only after explicit data admission, define __tsl9_ble_event_ro_1a2d0 as the1572B view at new offset0. Its existing HI20 relocation is at11EB8; retain that relocation and the associated PC-relative pair. Do not manufacture an absolute-PC provider or erase the UND/ref first. The remaining19D10 opaque, resident ROM entry and stack UND remain strict-link fatal.',
 '', '## Checks and evidence limits','',
 '`node check-overlap.cjs` reads the pinned R79 destination metadata and emits this conditional contract and a full ELF metadata preservation ledger. It runs no producer, compiler, r2, target or emulator. check.json PASS means only the bounded interval, C/C++ metadata equality, symbol mapping and integer relocation invariants passed.',
 '', 'The domain worker supplies the source-level comparison bound and its callee-saved/valid-pointer/stack/count premises. Its independently sealed proposal is8407743eba751f4d9214c710aaee57c0e31f55c0749c35e64d68ece1777f1562(parent supplied; not reanalysed here). The candidate header uint32_t length does not itself document byte units or absence of overread: those remain model premises. Physical ROM consumption, true original object extent, root/RAM/IRQ/stack/final VMA/LMA, hardware identity and original OTA remain unproved. A future admitted producer must independently verify overlapping original bytes and resolved relocation values; this metadata contract does not substitute for that check.','');
fs.writeFileSync(path.join(HERE,'README.md'),text.join('\n'));
console.log(JSON.stringify(out));
