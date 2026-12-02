"""Read-only receipts/source/member replay, no host or target binary execution."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def need(v,m):
 if not v:raise AssertionError(m)
def generate():
 version=HERE.parent/'version-audit';s=load(version/'seal.json');need(s['passed'],'version source audit seal')
 for row in s['members']:
  p=version/row['path'];need(p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'version member')
 vr=load(version/'review.json');need(vr['copy_body_contract']['bytes']==58 and vr['version_comparison']['copy_raw_58B_equal'],'exact reference scope')
 results={};pins={}
 for p in sorted((HERE/'build').glob('*/verification.json')):
  r=load(p);d=p.parent;need(r['schema']=='WCH-RP-UB-BC-FP-host-composition-v1' and r['passed'],'receipt schema/pass')
  for field in ['target_execution','hardware','actual_UID_used','UID_packet_created']:need(r[field] is False,'effect boundary flags')
  key=r['mode']+'/'+r['countercase'];need(key not in results,'one actual receipt per language/case')
  need(sha(d/'host-composition.exe')==r['executable_sha256'],'actual host executable')
  for name,digest in r['source_sha256'].items():
   need(sha(ROOT/name)==digest,'actual parent/dependency/harness source '+name)
   need(name not in pins or pins[name]==digest,'all six builds share exact source pins');pins[name]=digest
  if r['countercase']=='none':
   t=r['result'];need(t['passed'] and t['groups']==23 and t['assertions']==34613,'actual positive case/check counts')
   need(t['UID_RP_bytes']==14 and t['W_RP_bytes']==1024 and t['W_FP_words']==256,'actual composed data counts')
   need(load(d/'test-result.log')==t,'actual positive console result')
  else:
   t=r['result'];need(t['rejected'] and t['actual_exit_code']==1,'actual compiled rejection exit')
   if r['countercase']=='no-mmio':file='no-mmio-reference.c';reason='f.phase==3'
   else:need(r['countercase']=='uid-stub','declared mutation');file='uid-stub.c';reason="uid('S')==BC_RETURNED"
   need(sha(d/file)==t['mutant_sha256'],'actual mutant bytes')
   need(reason in t['rejection'] and reason in (d/'test-result.log').read_text(encoding='utf-8-sig'),'specific gate actually reached')
  results[key]={'receipt':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':r['result']}
 need(set(results)=={a+'/'+b for a in ['c','cpp'] for b in ['none','no-mmio','uid-stub']},'two positive/four actual negative builds')
 need(len(pins)==13,'all actual dependency byte pins')
 return {'schema':'WCH-reference-copy-BC-UB-FP-independent-composition-review-v1','passed':True,'blocking_findings':[],
  'version_audit_seal_sha256':sha(version/'seal.json'),'source_sha256':pins,'builds':results,
  'link_sources':['experiments/tsl9-boot2580-command-adapter/src/boot_command.c','experiments/tsl9-boot2580-command-adapter/src/boot_fp_bridge.c','experiments/tsl9-boot2580-uid-helper/src/uid_helper.c','experiments/tsl9-resident-copy-reference/src/reference_copy.c','experiments/tsl9-contract-model/src/flash_page.c','apk-analysis/tsl9-resident-copy-reference-2026-10-21/composition/test-composition.c'],
  'case_groups':['S full helper with two actual RP8+6 copies','U mismatch after activeclear','RP-return callback changes mode before BCfreshread','UID tail RP HALT without cleanup','UID tail RP TRANSFER without cleanup','RP budget retains2writes/3reads and stack prefix','second fresh slot changes to wrong target and bindsHALT','unknown slot binding refused before effects','inconsistent normalized target refused','unknown MMIO snapshot restored with unknownmask','provider refuses unknownrestore, no invented cleanup','physicalunknown profile refuses effects','forward-overlap source+i effects produceAAAAA','null destination still MMIO/FENCE/restore/RETURN','zero length still MMIO/FENCE/restore/RETURN','unaligned W actual1024RP then existing4FP helpers/readback/reply','W live RPnextbyte and FPnextword effects together','W RP HALT before FP','W RP TRANSFER before FP','W FP HALT after67words retains prefix','W fresh-source mismatch after Flashread gives no reply','normal aligned parser source skips stagecopy','page96 rejects before RP/FP'],
  'facts':{'UID':'BC_IDENTITY -> ub_identity_bridge -> ub_compare/build -> rp_uid_copy -> rp_copy primitive providers. Two copies total14 bytes and38RP effects; full local compare drives S/U, not an identity scalar stub.',
   'W':'Synthetic payload20009201: source20009203, stage20009200. BE page parsed before 1024-byte forward copy overwrites3-byte earlier prefix. RP issues2053effects, then existing FP_BOOT writes4x256 bytes /256words /616FPrequests, BCreads256Flash words before256fresh source words and requests an empty W reply.',
   'shared_memory':'BC/UB/RP and FP use one synthetic SRAM/known-mask store. RP reads and writes alternate live bytes; FP aligned source_word reads the same SRAM directly, with no FP_SOURCE_READ stub.',
   'live_mutations':'RP provider changes each next source byte after current store; FP provider changes next source word after current store, with each quarter first word changed at CSR_CLEAR. Coupled final Flash bytes equal the live stage bytes.',
   'nonreturn':'UID second-copy stop at global write12 leaves11bytes, first MMIO restore only, MMIO cleared, comparator not run, BCspB-32. RP budget8 leaves2writes/3reads, BCspB-48. W stop/transfer during RP prevents FP; FP stop68 retains67words/twoCSRclear/oneCSRset and no readback/reply.',
   'MMIO_unknown':'A synthetic RETURNED read32 may carry unknownbits; model restores the same unknownmask without inventing certainty. A rejecting restore provider produces HALT and retains prior payload effects.',
   'slot_binding':'Raw20000333 normalizes to20000332; changing the second fresh slot to20000334, unknown slotbits, wrong normalized target and RP_PHYSICAL_UNKNOWN do not enter a fictitious provider.',
   'actual_countercases':'No-MMIO mutant preserves copy logic but removes prelude/restore and fails at first READ8 phase gate. UID-copy scalar stub fails the full S helper return gate. Each mutant actually compiles and exits1 in C and C++.'},
  'gaps':['Reference profile is explicitly Dec2023 V1.31 carrier133d3705, not original installed physical resident identity or ABI.',
          'Synthetic MMIO/CSR/FENCE/Flash providers are assumptions; no hardware execution, instruction coherence, Flash persistence or BLE delivery is established.',
          'The W unaligned composition exercises source offset3; ordinary parser payload90AA yields aligned source90AC and skips RPcopy, as separately tested.',
          'Provider RETURNED establishes the declared host boundary; physical ISR interleaving/arbitrary aliases/callee behavior are not globally closed.',
          'No metadata/startup/OTA workflow closure is claimed; S cancel/metadata/reply and raw response transport remain synthetic provider requests.',
          'No actual UID or serialized control packet, original/rebuilt target execution/emulation, network or hardware.'],
  'synthetic_host_composition':True,'physical':False,'target_execution':False,'hardware':False,'actual_UID_used':False,'UID_packet_created':False,'physical_ABI_closed':False,'OTA_ready':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();r=generate()
 if a.check:
  need(load(HERE/'review.json')==r,'exact current report replay');s=load(HERE/'seal.json');need(s['passed'],'scope seal pass')
  need({x['path'] for x in s['members']}=={q.relative_to(HERE).as_posix() for q in HERE.rglob('*') if q.is_file() and q.name!='seal.json'},'exact scope member set')
  for x in s['members']:q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q)==x['sha256'],'sealed artifact')
 else:(HERE/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'passed':True,'readonly':a.check,'modes':2,'groups_per_mode':23,'assertions_per_mode':34613,'compiled_countercases':4,'dependency_pins':13,'target_execution':False,'physical_ABI_closed':False}))
if __name__=='__main__':main()
