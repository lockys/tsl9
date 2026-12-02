"""Read-only C-seam / sealed BOOT-source audit. No compiler or target execution."""
import argparse,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SRC=W/'experiments/tsl9-contract-model/src'
ACCEPT=W/'apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/boot-acceptance'
BOOT=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin'
FILES=['model.c','tsl9_contract.h','ram_bridge.c','ram_bridge.h','flash_page.c','flash_page.h','boot_ram.c','boot_ram.h','boot_startup.c','boot_startup.h','native_callbacks.c','native_callbacks.h','general_ble.h']
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(j):return(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def load(p):return json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def block_end(s,p):
 need(s[p]=='{','C block entry');depth=0;quote=None;i=p
 while i<len(s):
  c=s[i]
  if quote:
   if c=='\\':i+=2;continue
   if c==quote:quote=None
  elif c in('"',"'"):quote=c
  elif s.startswith('//',i):
   q=s.find('\n',i+2);i=len(s)if q<0 else q;continue
  elif s.startswith('/*',i):q=s.find('*/',i+2);need(q>=0,'Closed C comment');i=q+2;continue
  elif c=='{':depth+=1
  elif c=='}':
   depth-=1
   if not depth:return i+1
  i+=1
 raise AssertionError('C block end')
def function(text,name):
 pattern=re.compile(r'(?m)^(?:static[ \t]+)?[A-Za-z_]\w*[ \t]+'+re.escape(name)+r'\s*\([^;{}]*\)\s*\{');rr=list(pattern.finditer(text));need(len(rr)==1,'Unique C body '+name);x=rr[0].start();y=block_end(text,text.index('{',rr[0].start(),rr[0].end()));return x,y
def tokens(s,needles,label):
 for n in needles:need(n in s,'Source seam '+label+': '+n)
def gate(f):
 tokens(f['model.c:token'],['(uint8_t)(n-1)!=14','equal(d+1,mask+1,m->identity,m->identity_mask,14)'],'identity is14B staging, wrapguard preserved')
 tokens(f['model.c:tc_gatt_command'],['m->active=0;m->active_mask=255;good=token','good=token(m,d,mask,n);target=equals_byte(d[0]','if(page>(m->image==TC_BOOT?95u:27u))return','0x08008000u','uint8_t aligned[1024],aligned_mask[1024]','if(m->backend.rom_copy)','if(index>=0)','source=aligned;source_mask=aligned_mask','meta=tc_metadata_select(m,2);if(meta<0)return','if(!m->active || n!=1026)return'],'retained core boundaries')
 tokens(f['model.c:write_page'],['off<1024;off+=256','off<1024;off+=4','read_bytes(m,address+off','same=equal(d+off'],'existing quarters andFlash-before-live-source readback')
 tokens(f['model.c:tc_metadata_select'],['i<5','same=equals_byte(bytes[4],mask[4],selector)','metadata_write','m->metadata_result=1;return 1'],'fiveattempts/no sixthread')
 tokens(f['model.c:metadata_write'],['memset(mask,0,sizeof(mask))','memcpy(bytes,record,8)','return program(m,0x08077B00u,bytes,mask)'],'only8 initialized metadata bytes')
 tokens(f['ram_bridge.c:ta_receive'],["if(m->ota.image==TC_RUNTIME)",'import_active(m)','m->reply_source_address=command==\'S\'?p.payload:0','tc_gatt_command(&m->ota','(uint16_t)length,2u)','export_active(m)','put(m,p.state,0,1)'],'current RAM parser/admitted BOOT dispatch seam')
 tokens(f['ram_bridge.c:external_program'],['if(m->flash_enabled)','FP_VALUE_VIEW','source.kind=FP_ADDRESS','ta_program_page(m,a,&source)','FP_RETURNED?TC_RETURNED:flow==FP_TRANSFER?TC_TRANSFER:TC_FLOW_UNKNOWN'],'Flash delegation')
 tokens(f['ram_bridge.c:export_call_state'],['export_active(m)','m->transport==TC_UART'],'active state beforeprovider')
 tokens(f['ram_bridge.c:import_call_state'],['import_active(m)','m->transport==TC_UART'],'active state afterprovider')
 tokens(f['flash_page.c:fp_program_page'],['FP_CSR_CLEAR','0x800,136','unlock(m)','49','erase(m)','program(m,source)','FP_CSR_SET'],'whole256 helper delegation')
 tokens(f['flash_page.c:source_word'],['source->kind==FP_VALUE_VIEW','address=source->address+m->source_offset','span(address)&&!(address&3u)','FP_SOURCE_READ'],'numeric/live vsvalue-view source')
 tokens(f['ram_bridge.c:candidate_reply_body'],['if(!m->candidate){commit_reply(m);return TC_RETURNED;}','rc_msg_allocate','reply_byte_source','native_reply_builder','rc_msg_deallocate'],'candidate optin vscoarse fallback')
 tokens(f['ram_bridge.c:native_reply_builder'],['put(m,base,0x7f55,2)','reply_byte_source(m,pointer,j','put(m,a+2','put(m,a+4','rom_status'],'live builder andpost')
 tokens(f['boot_ram.c:br_stop_startup'],['0x2000408d','92','2,0'],'startup task2 cancel')
 tokens(f['boot_ram.c:br_schedule'],['BR_REGISTRY+12u','delay*UINT32_C(1000)','625u'],'existing delayed registry')
 tokens(f['native_callbacks.c:nc_run'],['NC_BOOT_DISCONNECT','NC_BOOT_JUMP','NC_JUMP,0x20e4,0x8000','NC_BOOT_RESET'],'existing delivered callbacks')
 tokens(f['boot_startup.c:bs_startup_policy_tail'],['status!=2u','get(m,0x8000,1','byte==111u'],'startup policy remains distinct fromE jump')
def derive():
 need(sha(BOOT.read_bytes())=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'and BOOT.stat().st_size==12288,'Original selectedBOOT2580')
 seal=load(ACCEPT/'final-audit.json');need(seal['passed'],'Sealed acceptance passed')
 for r in seal['members']:
  b=(ACCEPT/r['path']).read_bytes();need(len(b)==r['bytes']and sha(b)==r['sha256'],'Acceptance member exact')
 facts=load(ACCEPT/'facts.json');sm=load(ACCEPT/'source-map.json');need(sha((ACCEPT/'facts.json').read_bytes())=='af0d7d352758bf3f2a83080f30ffd20fed2293aef71d83f350781b64888aa8e2'and sha((ACCEPT/'source-map.json').read_bytes())=='77c9a864635bceb85f4ab283013ed8e8634a69dd566d0dff2dd23bc15f463d8b','Critical original fact/source pins')
 raw=BOOT.read_bytes();rawrows=[]
 for r in sm['source_spans']:
  x=r['originalVA']-0x1000;z=r['bytes'];need(sha(raw[x:x+z])==r['sha256'],'Original BOOT span')
 for r in sm['critical_instruction_rows']:
  x=r['addr']-0x1000;need(bytes.fromhex(r['bytes'])==raw[x:x+r['size']],'Critical raw source byte');rawrows.append({k:r[k]for k in('addr','size','bytes','opcode')})
 for n in ['identity.json','response-wrappers.json','flash-wrapper.json']:
  for r in load(ACCEPT/n):
   x=r['addr']-0x1000;need(0<=x<len(raw)and bytes.fromhex(r['bytes'])==raw[x:x+r['size']],'Original helper raw byte');rawrows.append({k:r[k]for k in('addr','size','bytes','opcode')})
 texts={n:(SRC/n).read_bytes().decode('utf8')for n in FILES};rows=[];funcs={}
 selected={
  'model.c':['read_bytes','program','reply','tc_identity','token','write_page','metadata_write','tc_metadata_select','tc_gatt_command','tc_gatt_reply'],
  'ram_bridge.c':['layout','import_active','export_active','commit_reply','reply_byte_source','native_reply_builder','candidate_reply_body','candidate_reply','external_read','external_program','external_copy','on_event','ta_init','ta_receive','export_call_state','import_call_state','reply_view','general_reply','general_read','ta_set_flash_backend','ta_program_page','ta_deliver_ota'],
  'flash_page.c':['source_word','program','fp_program_page','fp_dispatch_helper'],
  'boot_ram.c':['br_stop_startup','br_schedule','br_dispatch'],
  'native_callbacks.c':['nc_run'],
  'boot_startup.c':['bs_startup_policy_tail']}
 for name,names in selected.items():
  text=texts[name]
  for key in names:
   x,y=function(text,key);piece=text[x:y];ident=name+':'+key;funcs[ident]=piece;rows.append(dict(name=ident,path=(SRC/name).relative_to(W).as_posix(),start_utf8_byte=len(text[:x].encode()),end_utf8_byte=len(text[:y].encode()),start_line=text.count('\n',0,x)+1,end_line=text.count('\n',0,y)+1,source_bytes=len(piece.encode()),sha256=sha(piece.encode()),source_utf8=piece))
 gate(funcs)
 negatives=[]
 for label,key,old,new in [('token_strict15_invented','model.c:token','(uint8_t)(n-1)!=14','n!=15'),('metadata_exhausted_scalar_treated_failure','model.c:tc_gatt_command','if(meta<0)return','if(meta!=0)return'),('Flash_twoquarters_only','model.c:write_page','off<1024;off+=256','off<512;off+=256'),('metadata_unknown_tail_zeroed','model.c:metadata_write','memset(mask,0,sizeof(mask))','memset(mask,255,sizeof(mask))'),('numeric_source_snapshot_forced','flash_page.c:source_word','address=source->address+m->source_offset','address=0'),('candidate_fallback_misrepresented','ram_bridge.c:candidate_reply_body','if(!m->candidate){commit_reply(m);return TC_RETURNED;}',''),('originalE_routed_startup_guard','native_callbacks.c:nc_run','NC_JUMP,0x20e4,0x8000','NC_JUMP,0x25f4,0x8000')]:
  f=dict(funcs);need(old in f[key],'Original negative token');f[key]=f[key].replace(old,new,1)
  try:gate(f)
  except AssertionError as ex:negatives.append(dict(case=label,rejected=True,reason=str(ex)))
  else:raise AssertionError('Source seam counterfixture accepted')
 findings=[
  dict(id='identity-provider-sequence',status='missing_numeric_original_effects',original='1C4A requests nominal4004C copy8 from1FFFF7EC, then6 from1FFFF7E8 toout+8;1C82 compares14 andreturnsraw0match. S reads mode22E2 only afteridentity call22DA returns.',current='tc_identity supplies14-byte abstract staging; token is pureequal. No UID-builder/copy/compare flow-provider boundary exists there.',needed='Explicit numeric request/response flow andoriginalraw result convention. Do not obtain/log/create realidentifier packets. Re-readpayloadmode afterthe provider returns; preservepartial effects onHALT/TRANSFER.'),
  dict(id='unaligned-copy-and-live-source',status='missing_numeric_alias_model_on_general_command_boundary',original='2248..225E moves payload+2 downby its low2bits (1..3) via nominal4004C, then laterprogram/readback uses that numericdestination.',current='Core uses hostaligned[1024], voidrom_copy andcopiesnonnegative indicesback tod; bytebeforepayload can beoutsideAPI. It then uses alignedtemporary ratherthan originalSRAM alias.',needed='Numeric src/dst/count request withRETURNED/HALT/TRANSFER, retain anylower-prefixwrite andsubsequentlive source. Do not defaultto memcpy/memmove semantics.',important_existing_normal_path='ta_receive BOOT payload is200090AA; +2=200090AC alreadyaligned with suppliedalignment2. Do not incorrectlyclaim this copyalwayshappens.'),
  dict(id='readback-source',status='reuse_positive_with_numeric_boundary_addition',original='2282 FlashLW precedes2288 sourceLW and228Acompare foroffset0..1020step4.',current='write_page alreadyreadsFlash first, thencompares d+off. Alignedta_receive dpointsat sharedSRAM, so it isnotan initialwholepage snapshot. FullFlash sourceFP_ADDRESS also readsSRAM live.',needed='Keepnumeric32-bit readaddresses,width/known masks andorder; do not replace sourcewith pre-readpage snapshot. Opaqueprovider/observer effects areexternal contracts.'),
  dict(id='active-import-export',status='reuse_positive',original='active stores precedeexternalcalls; latercode observesactual effects.',current='ram_bridge exports/imports activearoundexternal_read/program/copy/events andcandidate_reply; authoritativeSRAM remains memory, notOTA staging.',needed='Newrequest boundarymustnotoverwrite provider-mutated activewithstale tc_model fields; originalcall arguments command/nmayremain values ifsourcepasses thembyregister.'),
  dict(id='metadata-ignored-scalar-vs-flow',status='reuse_core_algorithm_keep_boundary_distinct',original='Sstoresactive1,cancelsstartup250E, calls2184 selector2, ignoresthe returnednumericscalar, echoes livepayload/n. Metadata5attempts/no6thread; only8Binitialized beforeprogram256.',current='tc_metadata_select correctlymodels5attempts and248unknownbytes; Smeta0/1bothcontinue. Negativecodesrepresent unresolved/busy/transfer, notan originalignoredrawscalar.',needed='Delegateexisting algorithmunderitsabstractviewcontract orrequestwhole2184 withflowseparate fromscalar. RETURNED withunknownignoredscalar cancontinue onlyif effects/return established; HALT/TRANSFER cannot.'),
  dict(id='TX-copy-wrapper-and-builder',status='partly_reusable_private_seam',original='2AA0: pointer0orlength0→1848; otherwise29CEallocate/copy/free. BOOT1848 writesheaderbeforeeachlive sourcebyte andpostsTXtask; returndoesnotproveBLEsuccess.',current='tc_gatt_reply ispublic; itsbackend.gatt_wrapper hookisreusable. reply_view/general_reply/native_reply_builder/candidate_reply arestaticprivate. Candidateoptin pathdoesallocate/livecopy/build/free; no-candidate commit_reply iscoarsesnapshot/scalargate.',needed='Newadaptercanemitexplicit2AA0/2ABA TXrequest orusea thin publicbridge toexistingwrapper. Do notcallstaticfunctions aspublicAPIs orpromotecoarsecommit/linkscalar tophysicaldelivery. Numeric/abstract sourceownershipmustremainexplicit.'),
  dict(id='E-scheduling-not-image-barrier',status='reuse_existing_schedule_and_delivery',original='Eonlychecksactive,clearsactive,schedules192C/200and20E2/400, emptyE; no incominglength/payload/UID revalidation, no fullimagebarrier.',current='TC_BOOT matcheshighlevelcase; br_schedule/dispatch andNC_BOOT_DISCONNECT/NC_BOOT_JUMP alreadyexist. Startupbyte6F policyisaseparate BS tail.',needed='Delegateexisting scheduler/callback code. Requestsarenotdelivery; do notrouteEjumpthroughstartupguardorinventreceived-pagebitmap/checksum barrier.'),
  dict(id='parser-boundary',status='reuse_existing_authoritative_RAM_parser',original='normalGATT parserupdatesnativeRAM; zerosizekeepsstalepayload; callbackbeforefinalparserstate0.',current='ta_receive alreadyusesoriginalBOOT RAMmap/livepayload, cachescommand/n atcallboundary, preservescallbackbeforestate0 andHALTprefix.',needed='Addcommandseam afterparservalidation, notanewwireparser orTC_BOOT. Exportedparser/calln/commandbyvaluesarenotautomaticallysnapshotbugs. SecondaryUARTR isnotGATTpageread.')]
 seams=[
  dict(role='Sharednumeric memory/knownbits',entry='ta_model.memory (tf_model)',visibility='publicstruct',limits='64KBhostmodel bounds, notphysicalcapacity; avoidshadowbytearrays.'),
  dict(role='FullBOOT256B helper',entry='fp_init(...FP_BOOT...) / fp_program_page / ta_program_page',visibility='public',limits='FP_ADDRESS/livealignedSRAM orFP_SOURCE_READ; MMIO/CSR/HALT/TRANSFER explicit, noflashsuccessclaim.'),
  dict(role='LowerFlashhelpers',entry='fp_dispatch_helper',visibility='public',limits='BOOT2FE2/2FEA/3008/3016/3044; excludesenclosing20E6 CSRoperations. Wholepagewrapper shouldusefp_program_page instead.'),
  dict(role='Metadataalgorithm',entry='tc_metadata_select / tc_metadata_initialize',visibility='public',limits='Existingabstractrecord/pageview with248unknown bytes; notproof ofexact numericstack aliases/originalresidentcopy.'),
  dict(role='Replyhook',entry='tc_gatt_reply + tc_backend.gatt_wrapper',visibility='public',limits='Direct2AA0/29CE/1848 distinctions needdescriptor/bridge; private candidate_reply notdirectpublic API.'),
  dict(role='BOOTruntime scheduling',entry='br_stop_startup / br_schedule / br_dispatch',visibility='public',limits='Originaltask2cancel/registryticks; declaredresidentreturnnecessary, schedulingnotdelivery.'),
  dict(role='Actualcallbackeffects',entry='ta_dispatch_native / nc_run(NC_BOOT_DISCONNECT|NC_BOOT_JUMP|NC_BOOT_RESET)',visibility='public',limits='NCrequest primitivecontracts; JUMP/RESET canHALT/TRANSFER, norealexecution.'),
  dict(role='Startupdistinct policy',entry='bs_startup_policy_tail / bs_stay',visibility='public',limits='KeepseparatefromOTAcommandadapter; noEwholeimagevalidation.'),
  dict(role='No direct reuseaspublic',entry='ram_bridge.c reply_view/general_reply/native_reply_builder/candidate_reply',visibility='static',limits='Caninformnewthin bridge; cannotbeexternallycalledwithoutanexplicit authorizednewinterface.')]
 report=dict(schema='BOOT2580-existing-command-seam-review-v1',passed=True,blocking_findings=[],inputs={n:meta(SRC/n)for n in FILES},original_source=meta(BOOT),sealed_acceptance_inputs={n:meta(ACCEPT/n)for n in['final-audit.json','facts.json','source-map.json','identity.json','response-wrappers.json','flash-wrapper.json']},
  original_BOOT_ID=2580,original_BOOT_bytes=12288,original_BOOT_model_base=0x1000,original_calls_are_not_installed_resident_ABI_proof=True,
  facts_reused=dict(W=facts['write_contract'],UID=facts['commands']['UID'],S=facts['commands']['S'],U=facts['commands']['U'],E=facts['commands']['E'],R=facts['commands']['R'],metadata=facts['startup_contract']['metadata']),
  findings=findings,reuse_seams=seams,source_function_inventory=[{k:v for k,v in r.items()if k!='source_utf8'}for r in rows],raw_source_rows_verified=len(rawrows),
  source_positive_boundaries=dict(aligned_core_W_uses_live_sharedRAM_not_necessarily_snapshot=True,core_readback_Flash_before_source_already_present=True,metadata5_and_unknown248_already_present=True,parser_timeout_andactiveimport_export_already_present=True,command_n_andcommand_may_correctly_be_value_arguments=True),
  suggested_synthetic_review_cases=[
   'Atidentityprimitive boundary, use declaredraw-return/effect fixtures only; mutatepayloadmode beforeRETURNED andcheckSfreshload. NoUIDpacketorrealIDdata.',
   'UnalignednonidentifierWsource: declaredcopy mutatesoriginalSRAMprefix andlaterprogramprovider mutatesanextquarter; verifyFP_ADDRESS stayslive, nottemporarysnapshot.',
   'Readbackprovider changeslivesourceafterFlashread; verifyFlashthen numeric source32-bitload andfirstmismatchreturn.',
   'SmetadataRETURNED scalar0/1/unknownignored versusHALT/TRANSFER; formerestablishedreturncontinues, latterpreservesprioractive/cancel prefix.',
   'TXallocator refusal/nonreturn, returnedcopyeffects, liveheader-sourcealias andfreefailure; no inventedACKorBLEsuccess.',
   'Eprovider mutatesactive/registry betweenrequests; verifyoriginaleffects/payloadindependence andnoimplicitstartupbarrier.',
   'Missingproviders preserveunknown/HALT; noROMstub, noMMIOfallback, nogeneratedcontrolUIDframe.'],
  negative_source_fixtures=negatives,original_or_rebuilt_target_execution=False,emulation=False,network=False,hardware=False,real_UID_packet_created=False,UID_values_output=False,old_code_modified=False,ROOT_modified=False,D_modified=False,native_generated=False,ABI_closed=False,OTA_ready=False)
 source_map=dict(schema='BOOT2580-C-reuse-exact-source-map-v1',functions=rows,original_raw_source_rows=rawrows,no_C_or_target_code_executed=True)
 return source_map,report
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();sm,report=derive()
 for n,j in [('source-map.json',sm),('review.json',report)]:
  p=HERE/n;bb=enc(j)
  if a.check:need(p.read_bytes()==bb,'Readonlyexact '+n)
  else:need(not(HERE/'seal.json').exists(),'No sealedoverwrite');p.write_bytes(bb)
 if a.check:
  s=load(HERE/'seal.json');need(s['passed'],'Ownsealpassed')
  for r in s['members']:
   b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes']and sha(b)==r['sha256'],'Ownbyteexactmember')
 print(json.dumps(dict(passed=True,readonly=a.check,source_functions=len(sm['functions']),original_raw_rows=report['raw_source_rows_verified'],reuse_seams=len(report['reuse_seams']),negative_count=len(report['negative_source_fixtures']),target_execution=False,UID_packet_created=False)))
if __name__=='__main__':main()
