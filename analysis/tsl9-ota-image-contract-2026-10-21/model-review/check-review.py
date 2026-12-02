"""Bounded independent source/artifact review of the host APK receive model."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
MODEL=W/'experiments/tsl9-apk-ota-contract'
SOURCE=HERE.parent/'apk-contract'
BUILD={'c':'78a8ff6537ee498ebf91b72482cd2b42-c','cpp':'7592c93544b34f38a748bf2e32dd9d2f-cpp'}
NAMES=['src/apk_ota.h','src/apk_ota.c','tests/test_apk_ota.c','verify.ps1','verify-source.py','source-map.json','README.md']
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def need(v,m):
 if not v:raise AssertionError(m)
def c_predicate(c,h):
 for text in ['(uint64_t)now-(uint64_t)r->notification_time>=500u','r->notification_time=now;',
              'if(r->declared==0)r->state=6;','else if(r->declared<=4096)',
              'r->sum=(uint8_t)(r->sum+b);','r->retained[0]=0;r->retained_length=1;r->state=0;',
              'if(effect!=AK_RETURNED){result.effect=effect;return result;}',
              'if(n==0)return AK_NO;','if(p==NULL || q==NULL)return AK_UNKNOWN;',
              'for(i=0;i<n;++i)if(i>=qn || p[i]!=q[i])return AK_NO;',
              'if(n==1){if(p==NULL)return AK_UNKNOWN;if(p[0]==0)return AK_YES;}',
              'return n==pn ? ak_verify(p,n,q,qn) : AK_NO;']:
  need(text in c,'critical C source condition: '+text)
 need(c.index('cb(ctx,r->type,r->retained,r->retained_length)')<c.index('if(effect!=AK_RETURNED)')<c.index('r->retained[0]=0;r->retained_length=1;r->state=0;'),'callback/stop/reset order')
 need(c.index('r->notification_time=now;')<c.index('for(i=0;i<n;++i)'),'timestamp outside byte loop')
 for text in ['borrowed buffer during the call','must not keep/use','JS array identity/lifetime is not represented.',
              'must not alias parser storage','TypedArray allocations are assumed to succeed']:
  need(text in h,'explicit restricted buffer/alias/allocation contract')
def pe(p):
 b=p.read_bytes();need(b[:2]==b'MZ','actual host PE header');at=struct.unpack_from('<I',b,60)[0]
 need(b[at:at+4]==b'PE\0\0','actual PE signature')
 machine=struct.unpack_from('<H',b,at+4)[0];magic=struct.unpack_from('<H',b,at+24)[0]
 need(machine==0x8664 and magic==0x20b,'x64 host executable, not a RV32 object')
 return {'machine':machine,'optional_header_magic':magic,'bytes':len(b),'sha256':sha(b)}
def derive():
 c=(MODEL/'src/apk_ota.c').read_text();h=(MODEL/'src/apk_ota.h').read_text();doc=(MODEL/'README.md').read_text(encoding='utf8')
 c_predicate(c,h)
 need(sha((MODEL/'source-map.json').read_bytes())=='adb37a96b215077525fe109990fcf8fde4ffc630b59e4c217365c98297ff8129','exact independently sealed source fixture')
 need((MODEL/'source-map.json').read_bytes()==(SOURCE/'sources.json').read_bytes(),'model source map identical to sealed independent sources')
 # Recompute the independently sealed APK->package->source chain, inert only.
 proc=subprocess.run([sys.executable,'-X','utf8','-B',str(SOURCE/'check-apk.py'),'--check'],capture_output=True,timeout=60)
 need(proc.returncode==0,'independent sealed APK source replay')
 source_replay=json.loads(proc.stdout.decode('utf8'));need(source_replay['passed'] and source_replay['readonly_byteexact_replay'],'APK replay result')
 proc=subprocess.run([sys.executable,'-X','utf8','-B',str(MODEL/'verify-source.py')],cwd=str(HERE),capture_output=True,timeout=60)
 need(proc.returncode==0,'reviewed model source verifier readonly replay')
 model_source_replay=json.loads(proc.stdout.decode('utf8'));need(model_source_replay['passed'] and model_source_replay['source_chain_verified'],'model source verifier result')
 sources={n:pin(MODEL/n) for n in NAMES};receipts={}
 for mode,dirname in BUILD.items():
  base=MODEL/'build'/dirname;p=base/'verification.json';r=j(p)
  need(r['passed'] and r['expected_red'] is False and r['exit_code']==0 and r['mode']==mode,'final host receipt')
  tests=json.loads(r['output']);need(tests=={'passed':True,'groups':12,'checks':4679,'synthetic_only':True},'final12groups/4679 synthetic checks')
  need(len(r['source_sha256'])==7,'all7 source file pins')
  for n,s in r['source_sha256'].items():need(sha((MODEL/n.replace('\\','/')).read_bytes())==s,'actual final source pins')
  ep=base/'apk-receive-tests.exe';need(sha(ep.read_bytes())==r['executable_sha256'],'actual host executable hash')
  log=base/'host-test.log';need(json.loads(log.read_text(encoding='utf-8-sig').strip())==tests,'actual terminal host output')
  sp=base/'source-verification.json';need(sha(sp.read_bytes())==r['source_chain_sha256'],'actual source-chain receipt hash')
  need(j(sp)==model_source_replay,'same source chain independently replayed')
  need(all(r[k] is False for k in ['original_executed','emulation','hardware','network','native_BIN','OTA_ready']),'no elevated execution/readiness claims')
  receipts[mode]={'receipt':pin(p),'tests':tests,'host_executable':pin(ep),'actual_PE':pe(ep),
                  'source_chain_receipt':pin(sp),'terminal_log':pin(log)}
 redp=MODEL/'build/d16695347dca432790aa008b9b998308-c/verification.json';red=j(redp)
 need(red['expected_red'] is True and red['passed'] is False and red['exit_code']==1 and 'ak_verify(page,1,page,sizeof(page))==AK_YES' in red['output'],'historical first prefix test really failed')
 negative=[]
 for old,new in [('>=500u','>500u'),('if(r->declared==0)r->state=6;','if(r->declared==0)r->state=0;'),
                 ('if(n==0)return AK_NO;','if(n==0)return AK_YES;'),
                 ('if(i>=qn || p[i]!=q[i])','if(i>qn || p[i]!=q[i])'),
                 ('return n==pn ? ak_verify','return n!=pn ? ak_verify')]:
  need(old in c,'negative source exists')
  try:c_predicate(c.replace(old,new,1),h)
  except AssertionError:negative.append({'original':old,'mutation':new,'rejected':True})
  else:raise AssertionError('static C mutation accepted')
 need('array identity' in h and 'Read' in doc and 'Write' in doc,'scope documentation present')
 return {'schema':'independent-APK-OTA-host-model-review-v1','passed':True,'blocking_findings':[],
  'receipt':receipts['c']['receipt'],'receipts':receipts,'reviewed_source_files':sources,
  'reviewed_document_hashes':{'experiments/tsl9-apk-ota-contract/README.md':sources['README.md']['sha256']},
  'independent_APK_source_seal':pin(SOURCE/'final-audit.json'),'independent_APK_source_replay':source_replay,
  'source_fixture':pin(SOURCE/'sources.json'),'model_source_chain_replay':model_source_replay,
  'historical_expected_RED':{'receipt':pin(redp),'expected_red':True,'exit_code':1,'failure':'first nonempty prefix acceptance'},
  'reviewed_semantics':{
   'notification_timestamp_updated_once_even_empty':True,'500ms_resets_state_only_499ms_does_not':True,
   'backwards_time_does_not_reset_but_updates_timestamp':True,'sum_U8_wrap_after_each_input':True,
   'zero_wire_length_does_not_clear_retained_buffer':True,'checksum_failure_leaves_retained_buffer':True,
   'callback_before_success_reset':True,'throw_or_unknown_stops_before_reset_and_later_input':True,
   'byte_array_Verify_nonempty_prefix_and_expected_bounds':True,'missing_expected_page_UNKNOWN_not_invented_bytes':True,
   'W_zero_byte_short_circuit_or_PageSize_length_echo_gate':True},
  'resolved_review_findings':[
   {'issue':'Fixed C storage is not JS replacement-array identity/lifetime',
    'resolution':'Header and README now explicitly restrict buffer to synchronous borrowed use; callback may modify it but must not retain/use the pointer after callback. No array identity/lifetime claim.',
    'algorithm_changed_to_model_JS_identity':False},
   {'issue':'Input alias/allocation/state assumptions',
    'resolution':'Initialized valid byte-array parser, no input/parser alias, no callback parser-field mutation/reentrancy, successful original TypedArray allocations are explicit preconditions.'}],
  'test_assessment':{'parent_tests_reexecuted_by_reviewer':False,
   'source_chain_replayed_by_reviewer':True,'final_checks_per_language':4679,
   'covered':'all1033 split positions for a1032B full-page echo; clean/stale empty reply;499/500ms;backwards/empty timestamp;callback mutation/throw/unknown;4096 cap;all256 data/checksum values;prefix/expected-page bounds',
   'limitations':'Bounded synthetic tests plus manual source correspondence, not universal formal equivalence or observed original APK execution.'},
  'negative_static_C_snapshot_fixtures':negative,
  'scope':'Receiver parser, byte-array Verify and W acceptance expression only. No Read retry, Write/index/timer/updataIng logic, sender, network/transport, firmware, MCU or physical validation.',
  'remaining_limits':['C UNKNOWN is an own-model evidence boundary, not an original JS return code.',
   'Callback return values are semantic inputs: outside SDK exception handling and arbitrary callback side effects are not recovered.',
   'Notification input and expected page are valid byte arrays; JS object coercion/prototypes/NaN dates/allocation failures/array alias lifetime are outside the stated model.',
   'No original native provider/UND/ROM ABI or image readiness is changed by the host model.'],
  'APK_executed':False,'JS_executed':False,'target_executed':False,'emulation':False,'network':False,'hardware':False,
  'production_modified':False,'D_modified':False,'native_BIN':False,'OTA_ready':False}
if __name__=='__main__':
 report=derive()
 if '--check' in sys.argv:
  need(j(HERE/'review.json')==report,'readonly review replay')
  seal=j(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'],'seal flags')
  for row in seal['members']:
   p=HERE/row['path'];need((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member exact bytes')
  need(seal['review_sha256']==sha((HERE/'review.json').read_bytes()),'review hash')
  print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
 else:
  (HERE/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'passed':True,'blocking_findings':[],'final_modes':2,'checks_per_mode':4679}))
