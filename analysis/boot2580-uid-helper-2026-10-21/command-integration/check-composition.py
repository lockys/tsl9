"""Read-only review of actual host-composition receipts and frozen sources."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def need(v,m):
 if not v:raise AssertionError(m)
def generate():
 identity=HERE.parent/'identity-link';sealed=load(identity/'seal.json')
 need(sealed['passed'],'identity source seal')
 for row in sealed['members']:
  p=identity/row['path'];need(p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'identity source member')
 positives={};negatives={};pins={}
 for p in sorted((HERE/'build').glob('*/verification.json')):
  row=load(p);d=p.parent
  need(row['schema']=='BOOT2580-BC-UB-host-composition-v1' and row['passed'],'composition schema/pass')
  for field in ['target_execution','hardware','actual_UID_used','UID_packet_created']:need(row[field] is False,'no target/real identity')
  need(sha(d/'host-composition.exe')==row['executable_sha256'],'actual executable')
  for name,digest in row['source_sha256'].items():
   need(sha(ROOT/name)==digest,'unchanged source '+name)
   need(name not in pins or pins[name]==digest,'same four builds source');pins[name]=digest
  r=row['result'];mode=row['mode']
  if row['scalar_stub_negative']:
   need(mode not in negatives and r['rejected'] and r['actual_exit_code']==1,'actual compiled countercase exit')
   need(sha(d/'scalar-stub-test.c')==r['mutant_sha256'],'actual mutant source')
   need('f.ub.sp.value==B' in r['rejection'] and 'f.ub.sp.value==B' in (d/'test-result.log').read_text(encoding='utf-8-sig'),'full-helper state gate reached')
   negatives[mode]={'receipt':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':r}
  else:
   need(mode not in positives and r['passed'] and r['full_helper_composed'],'actual full-helper test')
   need(r['groups']==13 and r['assertions']==2226,'case/check counts')
   need(load(d/'test-result.log')==r,'actual test output')
   positives[mode]={'receipt':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':r}
 need(set(positives)==set(negatives)=={'c','cpp'},'two languages, positive and actual countercase')
 return {'schema':'BOOT2580-BC-UB-independent-composition-review-v1','passed':True,'blocking_findings':[],
  'identity_link_seal_sha256':sha(identity/'seal.json'),'source_sha256':pins,
  'link_sources':['experiments/tsl9-boot2580-command-adapter/src/boot_command.c','experiments/tsl9-boot2580-uid-helper/src/uid_helper.c','apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/command-integration/test-composition.c'],
  'positive':positives,'actual_scalar_stub_countercases':negatives,
  'case_groups':['S helperraw0 then freshmode/active/cancel/metadata/reply','U helperraw0 with prioractiveclear','S length271 preserved low8 helperlength14','U mismatch firstbyte with no reply','firstcopy mutatesmode before commandfreshread','provider changes savedpayload pointer/length; commandreloads','bad helperlength skips frames/copies and returnsraw1','unknown symbolic source cannot become equal','secondcopy HALT after3bytes retains stack/copy prefix','secondcopy TRANSFER after3bytes with priorUclear','changed builder savedRA leaves expected1C94 path beforecompare','changed command savedRA leaves22DC path aftercompare','unknownslot requires provider justification; explicit providerHALT'],
  'facts':{'normal_source':'Synthetic12 source bytes and known masks at numeric1FFFF7E8; incoming compare bytes use the two original source windows; no real identifier or serialized packet.',
   'helper_link':'BC_IDENTITY invokes ub_identity_bridge -> ub_compare -> internal build/two explicit UB_COPY providers -> local14byte comparison -> UB_RETURN. No scalar identity stub in positive objects.',
   'slot_liveness':'Copy1 observes rawslot6001 normalized6000; provider changes slot to7001, copy2 observes fresh7001 normalized7000.',
   'return_scalar':'Both pure-copy providers return DEADBEEF; comparison independently returns raw0/1 and command interprets raw0 as match.',
   'frames':'B=synthetic bodySP20008000; comparatorB-32/builderB-48, copy2tailSPB-32. Saves/restores and wrong savedRA cases are exercised through shared RAM.',
   'memory_order':'Every compare iteration observes input READ8 before expected READ8; mode22E2 occurs only after accepted helper return. Metadata unknown returnedscalar is ignored; nonreturn is not.',
   'partial_effects':'Copy2 nonreturn after three bytes preserves first8+three tailbytes; BCbodySP reflectsB-32, no comparison/reply follows, halted activation does not resume.'},
  'limits':['Only synthetic host providers and symbolic source bytes; no target firmware or CPU execution/emulation.',
            'The explicitly pure-copy provider is an assumption for nominal4004C, not resident ROM ABI proof.',
            'Provider RETURNED establishes declared continuation conditionally; arbitrary register corruption/resident implementation/lifetime are not globally closed.',
            'The helper copies into shared synthetic stack memory; no actual UID, control packet, BLE/network/physical memory is accessed.',
            'This composition covers S/U identity bridge behavior, not device-info delivery, Flash writes, physical startup or OTA readiness.'],
  'target_execution':False,'hardware':False,'actual_UID_used':False,'UID_packet_created':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();r=generate()
 if a.check:
  need(load(HERE/'review.json')==r,'exact report replay');s=load(HERE/'seal.json');need(s['passed'],'seal pass')
  need({m['path'] for m in s['members']}=={p.relative_to(HERE).as_posix() for p in HERE.rglob('*') if p.is_file() and p.name!='seal.json'},'exact scope member set')
  for m in s['members']:
   f=HERE/m['path'];need(f.stat().st_size==m['bytes'] and sha(f)==m['sha256'],'scope member')
 else:(HERE/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'passed':True,'readonly':a.check,'modes':2,'groups_per_mode':13,'checks_per_mode':2226,'compiled_scalar_stub_negatives':2,'target_execution':False,'actual_UID_used':False}))
if __name__=='__main__':main()
