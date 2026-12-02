/* Offline metadata/CFG checker. Does not execute or emulate target code. */
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const ROOT=path.resolve(__dirname,'../../../..');
const HERE=__dirname;
const H='apk-analysis/tsl9-function-hardware/';
const paths={
 canonical:'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json',
 descriptors:H+'ninth-round/rom/contracts.json',
 layout:H+'seventy-eighth-round/model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json',
 baseline:H+'seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure/build/c/a48ca4ca48b7479c8241d41c022958b1/baseline-platform.json',
 elf:H+'seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure/build/c/a48ca4ca48b7479c8241d41c022958b1/known-memory.o'
};
const expected={canonical:'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8',descriptors:'f7410435d6bf9159bb48956b6033ed797a7966deac970265a7246a9c4a488546',layout:'60e2fa16ea6f6727b691efbb0179ee4c80a7066bb2715440910f33831e0fc467',baseline:'ab22e470d82286b368d33b5bc229386c3a8de38cff42c308d3fa0676d261101f',elf:'f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8'};
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const hex=n=>'0x'+n.toString(16);
const assert=(p,m)=>{if(!p)throw Error(m);};
let sources={},raw={};for(const[k,p]of Object.entries(paths)){const b=fs.readFileSync(path.join(ROOT,p));assert(hash(b)===expected[k],'input drift '+k);raw[k]=b;sources[k]={path:p,bytes:b.length,sha256:hash(b)};}
const ins=JSON.parse(raw.canonical), im=new Map(ins.map((x,index)=>[x.addr,{...x,index}]));
assert(im.size===ins.length,'duplicate canonical PCs');
const layout=JSON.parse(raw.layout), baseline=JSON.parse(raw.baseline);
const e=raw.elf;
assert(e.subarray(0,7).toString('hex')==='7f454c46010101','ELF32 LE');
assert(e.readUInt16LE(16)===1&&e.readUInt16LE(18)===243,'ET_REL RISC-V');
let sections=[];const shoff=e.readUInt32LE(32),shnum=e.readUInt16LE(48),shstr=e.readUInt16LE(50);
for(let i=0;i<shnum;i++){const n=shoff+40*i;sections.push({i,no:e.readUInt32LE(n),type:e.readUInt32LE(n+4),flags:e.readUInt32LE(n+8),addr:e.readUInt32LE(n+12),offset:e.readUInt32LE(n+16),size:e.readUInt32LE(n+20),link:e.readUInt32LE(n+24),info:e.readUInt32LE(n+28),entsize:e.readUInt32LE(n+36)});}
const str=(s,n)=>e.toString('utf8',s.offset+n,e.indexOf(0,s.offset+n));
for(const s of sections){s.name=str(sections[shstr],s.no);let m=/^\.tsl9_(code|ro)_([0-9a-f]+)$/.exec(s.name);s.original_va=m?parseInt(m[2],16):null;s.kind=m?.[1]??null;if(s.name==='.tsl9_runtime_ram'){s.original_va=0x20004000;s.kind='ram';}}
const linkerPath=H+'seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure/layout/runtime-known-memory.ld';
const linkerBytes=fs.readFileSync(path.join(ROOT,linkerPath));assert(hash(linkerBytes)==='fc3aa45538a084b9717468c954d37494c0a9e7967f898ee4ec56b7668e45cb97','memory linker preimage drift');assert(linkerBytes.toString().includes('.tsl9_runtime_ram 0x20004000 (NOLOAD)'),'RAM mapping preimage');sources.memory_linker={path:linkerPath,bytes:linkerBytes.length,sha256:hash(linkerBytes)};
const physical=sections.filter(x=>x.kind==='code'&&x.size>0);
const oldBodyRows=Object.entries(baseline).filter(([k,v])=>k.endsWith('_bodies')&&Array.isArray(v)).flatMap(([k,v])=>v);
assert(physical.length===615&&layout.code_entries===618&&oldBodyRows.length===617,'prior body/section counts');
const oldCover=pc=>physical.find(x=>pc>=x.original_va&&pc<x.original_va+x.size);
let symbols=[];for(const s of sections.filter(x=>x.type===2)){const strings=sections[s.link];for(let o=s.offset;o<s.offset+s.size;o+=s.entsize){let z={name:str(strings,e.readUInt32LE(o)),value:e.readUInt32LE(o+4),size:e.readUInt32LE(o+8),info:e[o+12],section:e.readUInt16LE(o+14)};z.type=z.info&15;const sec=sections[z.section];z.original_va=sec?.original_va===null?null:sec?.original_va+z.value;symbols.push(z);}}
const functions=symbols.filter(x=>x.type===2&&x.section!==0&&x.original_va!==null), funcAt=pc=>functions.filter(x=>x.original_va===pc).map(x=>x.name);
const und=symbols.filter(x=>x.section===0&&x.name).map(x=>x.name);
assert(functions.length===707&&und.length===8,'fresh R78 FUNC/UND baseline mismatch');
// Read exactly the 68 already-admitted table bytes. No other ELF payload reads.
const ts=sections.find(s=>s.kind==='ro'&&s.original_va<=0x1a1e0&&s.original_va+s.size>=0x1a224);
assert(ts&&ts.name==='.tsl9_ro_0001a18c','admitted switch owner');
const tb=e.subarray(ts.offset+0x1a1e0-ts.original_va,ts.offset+0x1a224-ts.original_va);
assert(hash(tb)==='212084b05835b276cce23583c9ff32fb7054ca7645c73e6df9027ad3b817960e','table drift');
const tableCases=Array.from({length:17},(_,i)=>({index:i,source_va:0x1a1e0+4*i,signed_relative:tb.readInt32LE(4*i),target:0x1a1e0+tb.readInt32LE(4*i)}));
const tb2=e.subarray(ts.offset+0x1a224-ts.original_va,ts.offset+0x1a240-ts.original_va);
assert(hash(tb2)==='9aa83f9d15f8480fc2d7dc3ba82648395af78aa7597f51db924cca8d12becd49','table2 drift');
const tableCases2=Array.from({length:7},(_,i)=>({index:i,payload_byte:i+1,source_va:0x1a224+4*i,signed_relative:tb2.readInt32LE(4*i),target:0x1a224+tb2.readInt32LE(4*i)}));
assert(tableCases.every(x=>im.has(x.target)),'switch targets not canonical instruction starts');
const descriptors=JSON.parse(raw.descriptors).selected_callback_tables.filter(x=>x.image==='runtime');
const roots=[...new Set(descriptors.flatMap(x=>Object.values(x.fields).map(Number).filter(Boolean)))].sort((a,b)=>a-b);
assert(roots.length===8&&roots.every(x=>!funcAt(x).length&&!oldCover(x)),'eight fresh entries must remain absent from old FUNC/body');
const ranges=set=>{const out=[];for(const pc of [...set].sort((a,b)=>a-b)){const x=im.get(pc),last=out.at(-1);if(last&&last.end===pc)last.end=pc+x.size;else out.push({start:pc,end:pc+x.size});}return out.map(x=>({...x,bytes:x.end-x.start}));};
const total=set=>[...set].reduce((n,pc)=>n+im.get(pc).size,0);
function classify(pc){const b=oldCover(pc);return b?{kind:'existing_native',section:b.name,body_start:b.original_va,offset:pc-b.original_va,function_names:funcAt(pc)}:{kind:'new_code_or_unknown'};}
function graph(entry){
 const queue=[entry],pcs=new Set(),edges=[],terminals=[],calls=[],indirect_calls=[],missing=[];
 while(queue.length){const pc=queue.pop();if(pcs.has(pc))continue;const old=oldCover(pc);if(old){terminals.push({pc,kind:'shared_old_code',...classify(pc)});continue;}const x=im.get(pc);if(!x){missing.push(pc);continue;}pcs.add(pc);assert(pcs.size<=2500,'per-entry metadata CFG limit');
  const push=(target,kind)=>{assert(Number.isInteger(target),'missing CFG target');edges.push({from:pc,to:target,kind});queue.push(target);};
  if(x.type==='ret'){terminals.push({pc,kind:'return'});continue;}
  if(x.type==='cjmp'){push(x.jump,'conditional_taken');push(x.fail??pc+x.size,'conditional_fallthrough');continue;}
  if(x.type==='jmp'){push(x.jump,'direct_jump');continue;}
  if(['rjmp','ujmp','ijmp'].includes(x.type)){
   if(pc===0x113ea){for(const c of tableCases)push(c.target,'guarded_switch_case_'+c.index);}
   else if(pc===0x12568){for(const c of tableCases2)push(c.target,'guarded_switch_case_'+c.index);}
   else terminals.push({pc,kind:'indirect_tail',opcode:x.opcode});continue;
  }
  if(x.type==='call')calls.push({pc,target:x.jump,...classify(x.jump)});
  if(['ucall','icall','rcall'].includes(x.type))indirect_calls.push({pc,opcode:x.opcode});
  push(pc+x.size,'fallthrough');
 }
 const rr=ranges(pcs);return {entry,pcs,intervals:rr,bytes:total(pcs),edges,terminals,direct_calls:calls,indirect_calls,missing};
}
// Finite retained-metadata dependency discovery; no original payload capture.
let todo=[...roots],graphs=new Map(),pointerSeeded=false;
const scheduledPointerRoots=[0x8e12,0x9dfa,0x13d4a,0x13d9c];
while(todo.length||!pointerSeeded){if(!todo.length){todo.push(...scheduledPointerRoots);pointerSeeded=true;}const pc=todo.shift();if(graphs.has(pc)||oldCover(pc))continue;assert(graphs.size<64,'metadata discovery frontier limit64');const g=graph(pc);graphs.set(pc,g);for(const c of g.direct_calls)if(!oldCover(c.target))todo.push(c.target);}
const union=new Set([...graphs.values()].flatMap(g=>[...g.pcs]));
assert(graphs.size===41&&union.size===3323&&total(union)===9868,'final finite metadata frontier drift '+JSON.stringify({entries:graphs.size,insns:union.size,bytes:total(union)}));
assert([...graphs.values()].every(g=>!g.missing.length),'missing canonical CFG terminal coverage');
// Admission is a deterministic breadth-first prefix, stopping before either cap.
let admitted=[],admittedPCs=new Set(),pending=[],blocked=false;
for(const g of graphs.values()){const next=new Set([...admittedPCs,...g.pcs]);if(blocked||admitted.length>=32||total(next)>8192){blocked=true;pending.push(g.entry);}else{admitted.push(g.entry);admittedPCs=next;}}
// All new-byte overlaps and old physical ownership checks are explicit.
const overlaps=[];const entries=[...graphs.keys()];for(let a=0;a<entries.length;a++)for(let b=a+1;b<entries.length;b++){const x=graphs.get(entries[a]),y=graphs.get(entries[b]),shared=new Set([...x.pcs].filter(pc=>y.pcs.has(pc)));if(shared.size)overlaps.push({entry_a:x.entry,entry_b:y.entry,intervals:ranges(shared),bytes:total(shared)});}
const pcrel=[];
for(const pc of [...union].sort((a,b)=>a-b)){const x=im.get(pc),match=/^auipc (\w+), ([-\w]+)/.exec(x.opcode);if(!match)continue;const y=im.get(pc+x.size),reg=match[1],hi=(pc+Number(match[2])*4096)>>>0;let lo=null,kind=null;
 let a=new RegExp('^addi \\w+, '+reg+', (-?\\d+)$').exec(y?.opcode??'');if(a){lo=Number(a[1]);kind='address';}
 let b=new RegExp('^(l\\w+|s\\w+) \\w+, (-?\\d+)\\('+reg+'\\)$').exec(y?.opcode??'');if(b){lo=Number(b[2]);kind=b[1].startsWith('l')?'load':'store';}
 let target=lo===null?null:(hi+lo)>>>0;
 const sec=target===null?null:sections.find(s=>s.original_va!==null&&target>=s.original_va&&target<s.original_va+s.size);
 const existing=target===null?[]:symbols.filter(s=>s.original_va!==null&&s.original_va<=target&&s.size>0&&s.original_va+s.size>target).map(s=>({name:s.name,kind:s.type,addend:target-s.original_va,bytes:s.size}));
 pcrel.push({hi_pc:pc,lo_pc:y?.addr??null,hi_opcode:x.opcode,lo_opcode:y?.opcode??null,target,kind,existing_section:sec?.name??null,existing_symbols:existing,admitted:admittedPCs.has(pc)});
}
const sharedInstructions=new Set(overlaps.flatMap(o=>o.intervals.flatMap(r=>[...union].filter(pc=>pc>=r.start&&pc<r.end))));
// Backward reaching-definition metadata only; never load or execute a target value.
const callerSaved=new Set(['ra','t0','t1','t2','t3','t4','t5','t6','a0','a1','a2','a3','a4','a5','a6','a7']);
function destination(x){if(['cjmp','jmp','rjmp','ujmp','ijmp','ret','store'].includes(x.type))return null;return /^\S+ (\w+)/.exec(x.opcode)?.[1]??null;}
function resolveRegister(reg,pc,g,depth=0){
 if(reg==='zero')return [{kind:'constant',value:0}];
 if(reg==='gp')return [{kind:'constant',value:0x20004000,basis:'retained runtime gp mapping'}];
 if(depth>8)return [{kind:'unknown',basis:'def-use depth limit'}];
 const preds=new Map();for(const ed of g.edges){if(!preds.has(ed.to))preds.set(ed.to,[]);preds.get(ed.to).push(ed.from);}
 let q=[...(preds.get(pc)??[])],seen=new Set(),defs=[];
 if(pc===g.entry)defs.push({kind:'unknown',basis:'entry register input'});
 while(q.length){const at=q.pop();if(seen.has(at))continue;seen.add(at);const x=im.get(at);if(!x||!g.pcs.has(at))continue;
  if(['call','ucall','icall','rcall'].includes(x.type)&&callerSaved.has(reg)){defs.push({kind:'unknown',source_pc:at,basis:'caller-saved after call'});continue;}
  if(destination(x)===reg){let z;
   if(z=/^lui \w+, ([-\w]+)$/.exec(x.opcode)){defs.push({kind:'constant',value:(Number(z[1])*4096)>>>0,source_pc:at});continue;}
   if(z=/^auipc \w+, ([-\w]+)$/.exec(x.opcode)){defs.push({kind:'constant',value:(at+Number(z[1])*4096)>>>0,source_pc:at});continue;}
   if(z=/^li \w+, (-?\d+)$/.exec(x.opcode)){defs.push({kind:'constant',value:Number(z[1])>>>0,source_pc:at});continue;}
   if(z=/^mv \w+, (\w+)$/.exec(x.opcode)){defs.push(...resolveRegister(z[1],at,g,depth+1));continue;}
   if(z=/^addi \w+, (\w+), (-?\d+)$/.exec(x.opcode)){defs.push(...resolveRegister(z[1],at,g,depth+1).map(v=>v.kind==='constant'?{kind:'constant',value:(v.value+Number(z[2]))>>>0,source_pc:at,base_source_pc:v.source_pc}:v));continue;}
   if(z=/^lw \w+, (-?\d+)\((\w+)\)$/.exec(x.opcode)){defs.push(...resolveRegister(z[2],at,g,depth+1).map(v=>v.kind==='constant'?{kind:'pointer_load',address:(v.value+Number(z[1]))>>>0,load_pc:at,base_source_pc:v.source_pc,basis:'address expression only; pointed value not read'}:v));continue;}
   defs.push({kind:'unknown',source_pc:at,basis:'unresolved register definition',opcode:x.opcode});continue;
  }
  const pre=preds.get(at)??[];if(!pre.length)defs.push({kind:'unknown',basis:'entry register input',source_pc:at});q.push(...pre);
 }
 return [...new Map(defs.map(x=>[JSON.stringify(x),x])).values()];
}
const indirectSites=new Map();
for(const g of graphs.values())for(const s of [...g.indirect_calls,...g.terminals.filter(t=>t.kind==='indirect_tail')]){
 const x=im.get(s.pc),reg=/^(?:jalr|jr) (\w+)$/.exec(x.opcode)?.[1];
 const values=reg?resolveRegister(reg,s.pc,g):[{kind:'unknown',basis:'unrecognized indirect opcode'}];
 const clean=values.length>0&&values.every(v=>v.kind==='pointer_load');
 const classification=clean&&values.every(v=>v.address>=0x40000&&v.address<0x41000)?'resident_ROM_slot_pointer':clean&&values.every(v=>v.address>=0x20000000&&v.address<0x20010000)?'RAM_function_pointer':'unresolved_indirect';
 const item={pc:s.pc,opcode:x.opcode,kind:s.kind??'indirect_call',classification,definitions:values,proved_runtime_target:false,ABI:'preserve original register/stack call convention; no C prototype inferred'};
 if(!indirectSites.has(s.pc)||indirectSites.get(s.pc).classification==='unresolved_indirect')indirectSites.set(s.pc,item);
}
const bodyRows=[...admittedPCs].sort((a,b)=>a-b).map(pc=>{const x=im.get(pc);return {addr:pc,size:x.size,opcode:x.opcode,bytes:x.bytes,type:x.type,canonical_record_index:x.index};});
const serialized=[...graphs.values()].map(g=>({entry:g.entry,root:roots.includes(g.entry),admitted:admitted.includes(g.entry),intervals:g.intervals,bytes:g.bytes,instructions:g.pcs.size,edges:g.edges,terminals:g.terminals,direct_calls:g.direct_calls,indirect_calls:g.indirect_calls,missing:g.missing}));
const proposal={schema:'R79-independent-callback-code-contract-v1',scope:'retained original-code metadata only; no target execution/emulation/new original payload',sources,source_runtime_sha256:'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc',source_runtime_load_base:0x8000,old_physical_bodies:618,old_coalesced_executable_sections:physical.length,old_function_names:functions.length,old_undefined:und,descriptors:descriptors.map(x=>({pointer_va:x.pointer_va,raw_sha256:x.raw_sha256,fields:x.fields})),roots,root_bytes:total(new Set(roots.flatMap(e=>[...graphs.get(e).pcs]))),switch_table:{jump_pc:0x113ea,guard_pc:0x113c6,guard:'unsigned message byte2 <=16; else11842 ret',table_base:0x1a1e0,bytes:68,raw_sha256:hash(tb),existing_owner:ts.name,existing_owner_offset:0x54,cases:tableCases,unique_targets:[...new Set(tableCases.map(c=>c.target))]},admission:{max_entries:32,max_union_bytes:8192,policy:'deterministic BFS prefix; stop at first cap, do not skip a body to cherry-pick',entries:admitted,bytes:total(admittedPCs),intervals:ranges(admittedPCs),pending_entries:pending,code_rows:bodyRows},finite_extension_proposal:{entries:entries.length,union_bytes:total(union),unique_instructions:union.size,intervals:ranges(union),new_vs_old_overlap_bytes:[...union].filter(pc=>oldCover(pc)).length,pending_additional_unique_bytes:total(union)-total(admittedPCs),claimed_closed:false},graphs:serialized,shared_tail_overlaps:overlaps,pc_relative_pairs:pcrel,unpaired_auipc:pcrel.filter(x=>x.target===null),unknowns:['runtime/ROM callability and ABI not proved','indirect calls and tails require exact source ABI/slot preservation; not C prototypes','address-bearing PC-relative references outside admitted ELF data need explicit ownership/admission','metadata frontier > initial32/8192 admission; pending original code bytes not emitted','no final VMA/LMA, root/ROM/RAM/IRQ/stack/hardware/OTA proof']};
proposal.schema='R79-independent-callback-code-contract-v2';
proposal.switch_tables=[proposal.switch_table,{jump_pc:0x12568,guard_pc:0x12536,guard:'index=(payload[0]-1)&255; index<=6; else1277E ret',table_base:0x1a224,bytes:28,raw_sha256:hash(tb2),existing_owner:ts.name,existing_owner_offset:0x98,cases:tableCases2,unique_targets:[...new Set(tableCases2.map(c=>c.target))]}];
proposal.indirect_sites=[...indirectSites.values()].sort((a,b)=>a.pc-b.pc);
proposal.address_taken_frontier=[...new Set(pcrel.filter(x=>x.kind==='address'&&x.target!==null&&x.target>=0x8000&&x.target<0x19a00&&!oldCover(x.target)&&!union.has(x.target)).map(x=>x.target))].sort((a,b)=>a-b);
proposal.scheduled_pointer_roots=scheduledPointerRoots;
proposal.address_taken_frontier_owner='scheduled callback meaning independently proved by independent-extra-pointer-contract; four exact CFG roots added by parent request';
proposal.readonly_missing_addresses=[...new Set(pcrel.filter(x=>x.target!==null&&x.target>=0x19a00&&x.target<0x1ac00&&!x.existing_section).map(x=>x.target))];
proposal.phase_correction={first_metadata_only_estimate:{entries:38,bytes:9172},actual_ELF_removed_existing_entries:[{entry:0x9312,bytes:74},{entry:0x9298,bytes:56},{entry:0x926e,bytes:42}],corrected_first_switch_phase:{entries:35,bytes:9000},second_guarded_switch_added_unique_bytes:532,current_entries:graphs.size,current_union_bytes:total(union),first_wrong_estimate_never_sealed:true};
for(const x of proposal.pc_relative_pairs){x.proposed_code_target=union.has(x.target);x.exact_existing_aliases=symbols.filter(s=>s.original_va===x.target).map(s=>({name:s.name,type:s.type,size:s.size}));}
for(const r of proposal.finite_extension_proposal.intervals){const rows=[...union].filter(pc=>pc>=r.start&&pc<r.end).sort((a,b)=>a-b).map(pc=>im.get(pc));const b=Buffer.from(rows.map(x=>x.bytes).join(''),'hex');assert(b.length===r.bytes,'range byte continuity');r.retained_canonical_byte_sha256=hash(b);r.first_canonical_record=rows[0].index;r.last_canonical_record=rows.at(-1).index;}
const literalInvalid=[...union].filter(pc=>/invalid|^\.byte|^\.word/.test(im.get(pc).opcode));assert(!literalInvalid.length,'literal invalid opcode in CFG');
assert(proposal.address_taken_frontier.length===0,'undiscovered address-taken code frontier');
assert(proposal.indirect_sites.length===74&&proposal.indirect_sites.every(x=>x.classification==='resident_ROM_slot_pointer'),'unclassified indirect site');
assert(proposal.switch_tables.length===2,'two selected switches');
assert(admitted.length===27&&total(admittedPCs)===8136,'initial code admission drift');
proposal.literal_invalid_opcodes=literalInvalid;
proposal.all_direct_and_scheduled_application_code_edges_accounted_for=true;
proposal.physical_hardware_ROM_ABI_or_complete_firmware_verified=false;
proposal.current_admission={scope_path:H+'seventy-ninth-round/SCOPE.md',entries:41,union_bytes:9868,unique_instructions:3323,intervals:23,parent_sorted_JSON_interval_digest:'b7af8c07a643b0df34d2fa4f71ecf384ef6fbb4e2cad862f13b828c7f7771c83',status:'explicit finite extension; no additional frontier',historical_code_rows_remain_initial_8136B:true};
const scopeSnapshot=path.join(HERE,'scope-preimage.md');
const scope=fs.readFileSync(fs.existsSync(scopeSnapshot)?scopeSnapshot:path.join(ROOT,proposal.current_admission.scope_path));
assert(scope.toString().includes(proposal.current_admission.parent_sorted_JSON_interval_digest),'scope lacks exact finite admission');
proposal.current_admission.scope_sha256_at_check=hash(scope);
proposal.current_admission.scope_preimage='scope-preimage.md';
fs.writeFileSync(path.join(HERE,'proposal.json'),JSON.stringify(proposal,null,2)+'\n');
const summary={passed:true,input_hashes_matched:true,roots:roots.length,root_bytes:proposal.root_bytes,admitted_entries:admitted.length,admitted_bytes:total(admittedPCs),finite_metadata_entries:entries.length,finite_metadata_bytes:total(union),pending_entries:pending.map(hex),pending_additional_bytes:total(union)-total(admittedPCs),canonical_cfg_missing:0,pc_relative_pairs:pcrel.length,unpaired_auipc:proposal.unpaired_auipc.length,indirect_tails:[...new Set(serialized.flatMap(g=>g.terminals.filter(t=>t.kind==='indirect_tail').map(t=>t.pc)))].map(hex),original_executed:false,emulation:false,network:false,new_original_payload_read:false,full_closure_claimed:false};
fs.writeFileSync(path.join(HERE,'check.json'),JSON.stringify(summary,null,2)+'\n');
const md=[];
md.push('# R79 independent callback original-code contract','',
 'This is a sealed finite static proposal, not a native implementation or hardware/ROM ABI proof. No target execution, emulation, network, original BIN payload capture, new opaque/identity/BOOT/ROM selection, product mutation, or old-seal mutation occurred. Only the retained canonical instruction metadata, current R78 ELF metadata, its already-admitted 96 table bytes, and retained layout/source metadata were processed.','',
 '## Corrected finite result','',
 `The 8 descriptor roots require ${entries.length} missing emission entries, ${union.size} unique instructions and ${total(union)} source bytes in ${proposal.finite_extension_proposal.intervals.length} continuous intervals. Emission entries are overlapping views and aliases, not 41 separate source objects. Existing 618 body identities are represented by 615 coalesced executable sections and 707 FUNC names. Every proposed instruction was checked against actual ELF code-section coverage; overlap with old native code is zero.`,
 '', 'The initial metadata-only estimate38/9172 omitted three existing providers because it relied on a partial baseline body-array traversal. Actual ELF inspection corrected this before any seal or product emission: reuse9312(74B),9298(56B),926E(42B). Then the second guarded table added532 unique bytes; four independently proved scheduled callbacks and direct callee9DC0 added336. Phase1 and phase2 proposals/checks remain as preimages.',
 '', 'Historical initial admission remains explicit: 27 entry views/8136 bytes of canonical code_rows were emitted, within32/8192. The later SCOPE finite admission authorizes41/9868/3323/23; this checker does not retrospectively relabel the historical selection or capture extra BIN slices. Parent performs the separately admitted capture/port.','',
 '## Eight actual descriptor entry points','', '| Entry | CFG source interval(s), half open | Unique bytes |', '|---|---|---:|');
for(const pc of roots){const g=graphs.get(pc);md.push(`| ${hex(pc)} | ${g.intervals.map(x=>hex(x.start)+'..'+hex(x.end)).join(', ')} | ${g.bytes} |`);}
md.push('', '## Full deduplicated code allocation proposal','', '| Source interval, half open | Bytes | Retained canonical bytes SHA-256 |', '|---|---:|---|');
for(const r of proposal.finite_extension_proposal.intervals)md.push(`| ${hex(r.start)}..${hex(r.end)} | ${r.bytes} | ${r.retained_canonical_byte_sha256} |`);
md.push('', 'The graph does not infer ends from next symbols. It follows both conditional edges, direct jumps, call fallthroughs, returns and both guarded switches. Code absent from a root view is not filled merely to reach a nearby symbol. Shared source bytes are emitted once; entry labels preserve original locations. In particular110CE is a real20B shared ROM-tail view, while9DFA is an interior entry inside the source union9DC0..9E0A. Exact overlap intervals for9BAC/13D7A/13D92/13E20 and110E2/124D0/110CE are in proposal.json.','',
 '## Guarded switches, already admitted data','', '| Jump PC | Guard | Table | SHA-256 | Targets in index order |', '|---|---|---|---|---|');
for(const t of proposal.switch_tables)md.push(`| ${hex(t.jump_pc)} | ${t.guard} | ${hex(t.table_base)}..${hex(t.table_base+t.bytes)} | ${t.raw_sha256} | ${t.cases.map(c=>hex(c.target)).join(', ')} |`);
md.push('', 'The tables are read from actual R78 memory ELF .tsl9_ro_0001a18c at offsets0x54/0x98, not fresh original data. Their24 relative words require48 semantic ADD32/SUB32 relocations into genuine native code while preserving resolved original bytes. The original97B fragment1A1DF..1A240 can remain one physical union:1B prefix+68B table+28B table; no duplicate table allocation or raw-PC missing-code substitute.','',
 '## Dependency and ABI limits','',
 `All ${pcrel.length} AUIPC pairs are explicitly paired; zero unpaired AUIPC and zero missing canonical instruction PCs. All direct calls identify either the exact existing section/FUNC/offset or a proposed new native target. PC-relative RAM references resolve against the existing35152B .tsl9_runtime_ram span at0x20004000; this proves retained allocation coverage, not subobject extent or hardware RAM validity. Existing LOCAL926E may need a section-relative external alias; its old symbol/body must remain unchanged.`,
 '', `Both application computed jumps were classified as guarded tables. The remaining ${proposal.indirect_sites.length} unique indirect calls/tails resolve by backward register definitions to resident-ROM slot pointer loads, including12 tail sites. No ROM slot value was read, no runtime target or resident ABI is proved, and no C function prototype is invented. Preserve original argument registers, stack/saved-register behavior and tail-call semantics in an eventual C/C++ inline-assembly lift. Detailed load/base source PCs and slot addresses are in indirect_sites.`,
 '', 'Scheduled pointers8E12/9DFA/13D4A/13D9C were admitted as code roots only after independent consumer proof:9102 stores callback a0 atslot+4/context a3 at+8;8FF8 loads and9036 calls it, while908E uses13D9C as cancellation identity. Their instruction CFG and concrete direct dependencies are included here; consumer proof ownership remains independent-extra-pointer-contract.',
 '', 'The only unresolved original readonly address in this finite code cohort is19A6C atsourcePC15358. This checker did not read it. The parent separately admits12B only under the independently stated ordinary valid/nonwrapping-stack copier premise; arbitrary low SP underflow is not a12B proof. Every other new opaque/ROM/BOOT/identity payload remains unselected.',
 '', 'Finite direct and scheduled application-code references are accounted for in the selected graph. This does not establish the complete app, physical MCU/PCB, resident ROM identity/callability, root image, IRQ/stack, final VMA/LMA, provisioning or OTA. R79 remains progress toward the original hardware image.','',
 '## Source identities and rerun','',
 'Canonical source: runtime-linear-disassembly.json SHA-25682b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8. Current R78 known-memory.o SHA-256f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8. Other pinned input hashes and all source-PC evidence are in proposal.json. Original runtime identity32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc/load-base0x8000 is retained provenance; this task did not reread the original BIN.',
 '', '`node check-proposal.cjs` is a host-only metadata checker. Its PASS means the fixed-source finite proposal checks passed, not target execution, ABI or hardware success. seal.json hashes the emitted files and pinned inputs; scope-preimage.md retains the exact admission text used at sealing.','');
fs.writeFileSync(path.join(HERE,'findings.md'),md.join('\n'));
console.log(JSON.stringify(summary));
