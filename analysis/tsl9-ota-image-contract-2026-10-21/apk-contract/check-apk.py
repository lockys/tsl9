"""Inert APK/embedded JS contract review. Never evaluates JavaScript or sends data."""
import hashlib,json,re,struct,sys,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
APK=W/'publish-tsl9/artifacts/apk/安卓-TSL电子模块-1.2.7-1.apk'
AS='10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee'
SCOPE=W/'apk-analysis/ota-static-scope'
UP='7686EA01BD32C12F10E0820688FFC052.js'
INFO='7FE9D4A3BD32C12F198FBCA429EFC052.js'
BLE='BDB12361BD32C12FDBD74B66CADFC052.js'
MODULES=[UP,INFO,BLE,'app.js']
def sha(b):return hashlib.sha256(b).hexdigest()
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def need(v,m):
 if not v:raise AssertionError(m)
RULES={
 UP:['this.is_app=Number(t)','n[d]=i.Hex2Dec(n[d])','(f=n[d][0]<<8|n[d][1])!=d','o+=n[d][u],o&=65535,g++',
     's[d]!=o','r.BytesCount!=g','e.PageSize=g/n.length,r.PageSize!=e.PackSize',
     'this.TxSend(85,new Uint8Array([this.is_app].concat(t(this.GetUidUint8Array()))))',
     'case 87:var n=!1;(1==e.length&&0==e[0]||e.length==this.PageSize&&this.Verify(e))',
     'for(i=0;i<t.length;i++)if(t[i]!=this.hexbuf[this.index][i])return!1;return 0!=i',
     'case 82:this.Read(e)','case 69:this.UpdateVerNumber0x45()',
     'this.TxSend(82,new Uint8Array([this.index>>>8&255,255&this.index].concat(t(this.GetUidUint8Array()))))'],
 BLE:['c=[85,127,t]','c.push(s>>>8),c.push(255&s)','for(a=2;a<c.length;a++)n+=c[a];c.push(255&n)',
      'r>244&&(r=244)','x.push(c.splice(0,r))','mtu:20','a.txvar.mtu=t.mtu-3',
      'c-a.rxvar.time>=500&&(a.rxvar.state=0)','0==a.rxvar.len?a.rxvar.state=6:a.rxvar.len<=4096?',
      '(t(a.rxvar.type,a.rxvar.buf),a.rxvar.buf=new Uint8Array([0]),a.rxvar.state=0)',
      'buf:new Uint8Array([0])'],
 INFO:['this.deviceinfo.id=i.Dec2Hex(s.slice(4,16))','var o=1==(1&s[3]);n.Check(o,this)',
       'n.ready(0)','&appVer=5','&isAdmin='],
 'app.js':['dataType:"json"','application/x-www-form-urlencoded',
           'getUidUint8Array:function(t){return t.length>=18?t.slice(4,18):new Uint8Array(14)}',
           't.match(/[\\da-f]{2}/gi).map((function(t){return parseInt(t,16)}))']}
def source_rules(texts):
 for module,patterns in RULES.items():
  for pattern in patterns:need(pattern in texts[module],'source rule '+module+':'+pattern)

def derive():
 need(sha(APK.read_bytes())==AS,'published APK identity')
 entry='assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg'
 with zipfile.ZipFile(APK) as z:pkg=z.read(entry)
 ep=W/'apk-analysis/embedded/release_2_wx64f19032ca1ea79e.wxapkg'
 need(pkg==ep.read_bytes() and sha(pkg)=='6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3','matching existing package, no extraction')
 need(pkg[0]==0xbe and pkg[13]==0xed,'observed package header')
 indexlen,bodylen=struct.unpack_from('>II',pkg,5);count=struct.unpack_from('>I',pkg,14)[0];at=18;entries={}
 for _ in range(count):
  n=struct.unpack_from('>I',pkg,at)[0];at+=4;name=pkg[at:at+n].decode('utf8');at+=n
  off,size=struct.unpack_from('>II',pkg,at);at+=8
  need(name not in entries and off+size<=len(pkg),'bounded package entry')
  entries[name]={'offset':off,'bytes':size}
 need(count==76 and at==14+indexlen,'matching package index')
 selected=[]
 for name in ['appservice.app.js','app-service.js','chunk_14.appservice.js','chunk_2.appservice.js']:
  e=entries['/'+name];p=W/'apk-analysis/miniapp'/name
  need(pkg[e['offset']:e['offset']+e['bytes']]==p.read_bytes(),'existing JS matches exact APK member bytes')
  selected.append({'member':'/'+name,**e,'extracted':pin(p)})
 app=(W/'apk-analysis/miniapp/appservice.app.js').read_text(encoding='utf8')
 provenance=j(W/'apk-analysis/readable/provenance.json')
 texts={};module_map=[]
 for name in MODULES:
  row=next(x for x in provenance if x['module']==name);text=app[row['sourceStart']:row['sourceEnd']]
  p=SCOPE/name
  need(text.encode('utf8')==p.read_bytes() and sha(p.read_bytes())==row['originalSha256'],'exact existing module source range')
  texts[name]=text
  module_map.append({'module':name,'path':pin(p),'original_source':'apk-analysis/miniapp/appservice.app.js',
   'sourceStart_codepoints':row['sourceStart'],'sourceEnd_codepoints':row['sourceEnd'],'source_line':app.count('\n',0,row['sourceStart'])+1})
 source_rules(texts)
 # REA is supporting inert-analysis provenance, not proof of protocol runtime.
 summary=j(W/'apk-analysis/rea-ota-summary.json');ev=j(W/'apk-analysis/rea-ota-evidence.json')
 need(summary['evidence_id']==ev['evidence_id'],'existing REA evidence/summary identity')
 modules={}
 for n in ev['normalized_result']['graph']['nodes']:
  for obs in n.get('observations',[]):
   path=obs.get('properties',{}).get('path')
   if n['kind']=='javascript-module' and path in MODULES:modules[path]=n['identity']['artifact_sha256']
 need(set(modules)==set(MODULES) and all(modules[n]==sha(texts[n].encode()) for n in MODULES),'REA module sources match exact APK modules')
 # Source snippets are literal ranges, not execution, AST equivalence or a JS VM.
 anchors=[]
 for module,patterns in RULES.items():
  base=next(x for x in module_map if x['module']==module)['sourceStart_codepoints']
  for pattern in patterns:
   pos=texts[module].index(pattern)
   anchors.append({'module':module,'module_codepoint_offset':pos,'original_codepoint_offset':base+pos,
                   'original_line':app.count('\n',0,base+pos)+1,'source':pattern,'sha256':sha(pattern.encode())})
 sections=[]
 for module,label,start,end in [
  (UP,'updater.Verify','Verify:function(t){',',Plan:function'),
  (UP,'updater.Read','Read:function(t){',',Write:function'),
  (UP,'updater.rxCallback','rxCallback:function(t,e){',',Read:function'),
  (UP,'updater.Write','Write:function(){',',ErrInfo:function'),
  (UP,'updater.ready','ready:function(t){',',stop:function'),
  (BLE,'BLE.receive_registration','wx.onBLECharacteristicValueChange((function(e){','}))})),t);')]:
  text=texts[module];begin=text.index(start);finish=text.index(end,begin)
  if label=='BLE.receive_registration':finish+=3
  snippet=text[begin:finish];base=next(x for x in module_map if x['module']==module)['sourceStart_codepoints']
  sections.append({'name':label,'module':module,'module_path':(SCOPE/module).relative_to(W).as_posix(),
   'module_sha256':sha(text.encode()),'module_start_codepoint':begin,'module_end_codepoint':finish,
   'original_path':'apk-analysis/miniapp/appservice.app.js','original_start_codepoint':base+begin,
   'original_end_codepoint':base+finish,'original_line':app.count('\n',0,base+begin)+1,
   'source_utf8':snippet,'source_bytes':len(snippet.encode()),'sha256':sha(snippet.encode())})
 # Bound the no-definition observation to package JS, including duplicated bundle.
 packsize=[]
 for name,e in entries.items():
  if not name.endswith('.js'):continue
  text=pkg[e['offset']:e['offset']+e['bytes']].decode('utf8')
  if 'PackSize' in text:packsize.append({'member':name,'occurrences':text.count('PackSize')})
 need(sorted((x['member'],x['occurrences']) for x in packsize)==[('/app-service.js',2),('/appservice.app.js',2)],'known PackSize static references only')
 need('^' not in texts[UP] and 'atob(' not in texts[UP] and 'decrypt' not in texts[UP],'updater contains direct HEX decoding, no observed XOR/base64/decrypt')
 ui=(W/'apk-analysis/miniapp/chunk_14.appservice.js').read_text();router=(W/'apk-analysis/miniapp/chunk_2.appservice.js').read_text()
 need('var s=Number(i.currentTarget.dataset.isapp)' in ui and 'n.ready(s)' in ui,'manual UI passes target selector')
 need('case 85:case 82:case 83:case 87:case 69:n.rxCallback(a,i)' in router,'BLE router dispatches OTA commands')
 negative=[]
 for module,old,new in [(BLE,'c=[85,127,t]','c=[84,127,t]'),(BLE,'0==a.rxvar.len?a.rxvar.state=6','0==a.rxvar.len?a.rxvar.state=5'),
                        (UP,'return 0!=i','return 0==i'),(UP,'r.PageSize!=e.PackSize','r.PackSize!=e.PageSize'),
                        (UP,'s[d]!=o','s[d]==o'),('app.js','t.slice(4,18)','t.slice(4,17)')]:
  changed=dict(texts);need(old in texts[module],'negative fixture source');changed[module]=texts[module].replace(old,new,1)
  try:source_rules(changed)
  except AssertionError:negative.append({'module':module,'original':old,'mutation':new,'rejected':True})
  else:raise AssertionError('critical source mutation accepted')
 return {'schema':'APK127-inert-OTA-image-contract-v1','passed':True,'blocking_findings':[],
  'APK':pin(APK),'embedded_package':{'apk_member':entry,**pin(ep),'index_entries':count,'index_bytes':indexlen,'body_bytes':bodylen},
  'matching_existing_JS':selected,'module_provenance':module_map,'source_anchors':anchors,'source_sections':sections,
  'supporting_REA':{'summary':pin(W/'apk-analysis/rea-ota-summary.json'),'evidence':pin(W/'apk-analysis/rea-ota-evidence.json'),
   'evidence_id':summary['evidence_id'],'statistics':summary['statistics'],'static_limitations':summary['limitations']},
  'server_transport':{'kind':'application/x-www-form-urlencoded POST, JSON response via getjson',
   'selection':'update.geturl(update) plus isapp,target and pagestart=current accumulated page count,pagelen=0 or1 from local preference',
   'runtime_identifier':'12 info bytes[4:16] encoded24hex chars; no actual identifier read or printed',
   'BLE_UID_source':'14 info bytes[4:18]; independent of12B server id',
   'payload_decode':'server.hex strings parsed as hexadecimal pairs directly by Hex2Dec; these byte arrays are sent by W unchanged',
   'legacy_XOR_B7_or_OK_prefix_used_in_this_APK_path':False,
   'HEX_parser_is_strict':False,'hex_parser_limit':'regex matches hex pairs, not strict whole-string validation; no AES/base64/XOR observed in updater path',
   'server_response_verified_here':False},
  'download_validation':{'page_index':'first2B big-endian equals zero-based array index','CheckCode':'sum of all page-array bytes modulo65536, including2 index bytes',
   'PageCount':'accumulated page count equals final response PageCount','BytesCount':'nonzero total page bytes equals final response BytesCount',
   'derived_PageSize':'total bytes / page count; each W page later must equal derived PageSize',
   'schema_guard_source':'r.PageSize != e.PackSize','PackSize_source_occurrences':packsize,
   'PackSize_definition_found_in_package_JS':False,
   'schema_guard_limit':'With pristine own properties both absent/undefined compare equal. Server PackSize is not read. A present non-null PageSize differs from absent e.PackSize and rejects. Dynamic/prototype mutation is not excluded.',
   'fixed1024_data_or1026_page_enforced_by_APK_source':False,'fixed_flash_base_or_native_entry_enforced_by_APK_source':False,
   'image_hash_signature_vector_header_ROM_compatibility_checks_found_in_updater':False},
  'BLE_envelope':{'header_hex':'557f','fields':'header2 + command1 + payload_len_BE16 + payload + checksum1',
   'checksum':'sum(command,lengthHi,lengthLo,payload) modulo256; excludes2B header','overhead':6,
   'fragmentation':'single envelope sliced sequentially to txvar.mtu, initial20, MTUcallback subtract3, cap244; not one complete frame per BLE write',
   'RX_payload_limit':4096,'RX_inter_notification_timeout_ms':500,'target_receiver_limit_not_proved_by_APK':True,
   'write_property':'FFF0 service, FFF1 characteristic, write/writeNoResponse and notifications; actual device capabilities unverified'},
  'OTA_commands':[
   {'ASCII':'U','command':85,'request_bytes':15,'request_fields':'target1 + UID14','response_rule':'always handled; target1 starts if response[0]==0 else waits for later modeCheck; target0 starts only if response[0]==1'},
   {'ASCII':'S','command':83,'request_bytes':15,'request_fields':'target1 + UID14','response_rule':'response[0] must equal target; isRead true only2B reply second==1, forced false for hw20/admin'},
   {'ASCII':'W','command':87,'request_bytes':'derived PageSize','request_fields':'entire validated server page, including pageBE16','response_rule':'logical1B[0] or full PageSize matching echo; invalid reply still calls Write retry'},
   {'ASCII':'R','command':82,'request_bytes':16,'request_fields':'pageBE16 + UID14','response_rule':'Verify accepts any nonempty matching prefix; no full-page length guard'},
   {'ASCII':'E','command':69,'request_bytes':15,'request_fields':'target1 + UID14','response_rule':'while updating any E triggers updateok server reporting; no payload status check here'}],
  'APP_BOOT_transition':{'normal_target1':'runtime/APP','normal_target0':'BOOT','device_mode':'getinfo byte3 bit0==1 interpreted application mode',
   'APP_update_from_APP_mode':'U response nonzero sets is_start; later Check(!application) consumes pending flag and starts S; actual reset/reconnect is not proved',
   'APP_update_from_BOOT_mode':'U response0 starts S directly','BOOT_update':'requires U response1; BOOT response0 reports only runtime may be upgraded',
   'selection_validation':'Number(target) is not an explicit0/1 whitelist; normal UI/server convention supplies selector',
   'UI_boot_preconditions':'manual target0 has hw-dependent UI flags before ready; source-only, not a hardware safety proof',
   'onHide':'app calls updater.stop()','retry_thresholds':{'W_or_S':10,'R':5,'BLE_fragment_write':10}},
  'critical_receive_and_verify_quirks':{
   'wire_zero_payload':'parser len0 transitions to checksum without allocating/clearing buffer; callback receives rxvar.buf, not buf.slice(0,len)',
   'clean_zero_payload_delivery':'initial buffer and post-success buffer are Uint8Array([0]), so clean wire-empty ACK is delivered as logical1B[0]',
   'stale_zero_payload_delivery':'timeout/checksum failure resets state only; a retained non-default buffer may instead be delivered by a later valid zero-length frame',
   'callback_exception_boundary':'success calls callback first, then replacesbuf with[0], then state0. No local try/catch/finally. If callback throws, neither later reset executes; outer SDK exception handling is unknown.',
   'W_empty_ACK_compatibility':'clean wire-empty ACK can satisfy W one-zero-byte rule; do not infer rejection from wire length alone',
   'W_page_ACK2B':'a2B page-index ACK is not the one-zero-byte branch and not PageSize echo when PageSize1026',
   'R_prefix_weakness':'Verify loops only received length and returns nonempty; a matching1B prefix suffices. Clean wire-empty->[0] may match page-index high byte0 for indices<256.',
   'full_image_or_full_readback_integrity_proved':False},
  'compatibility_conditions':['Server page bytes, sequence, sum16 and total must match; avoid applying unrelated legacy transport XOR to APK page bytes.',
   'Receiver must accept target/UID/page forms and support the sender fragmentation/checksum; numeric flash placement comes from receiver, not this APK.',
   'For a1026B page the envelope is1032B;2 page-index bytes imply1024 image-data bytes only when server data actually has that form.',
   'Receiver ACK must be assessed after APK RX delivery semantics. W2B page ACK remains a mismatch; normal wire-empty ACK can be accepted.',
   'R stage is not proof of complete page/image equality; server CheckCode and envelope checksum are additive checks, not authenticity or native ABI checks.'],
  'negative_static_source_fixtures':negative,
  'limits':['No packaged JavaScript, app bootstrap, original firmware, BLE or backend was executed.',
   'All findings are source-bound static behavior/conditional state reasoning, not observed device or server behavior.',
   'No payload bytes, actual UID/VIN, OTA frame, transmission script, candidate package or ready verdict is produced.',
   'Physical compatibility, receiver flash ranges, installed BOOT/resident ABI and successful APP/BOOT handoff remain unproved.'],
  'network':False,'APK_executed':False,'JS_executed':False,'target_executed':False,'hardware':False,'emulation':False,
  'native_modified':False,'D_modified':False,'BIN_generated':False,'OTA_ready':False}
if __name__=='__main__':
 report=derive()
 sources={'schema':'APK127-exact-inert-source-sections-v1','sections':report['source_sections'],'JS_executed':False,'network':False}
 if '--check' in sys.argv:
  need(j(HERE/'report.json')==report,'readonly source-bound report replay')
  need(j(HERE/'sources.json')==sources,'readonly exact-source sections replay')
  seal=j(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'],'seal flags')
  for row in seal['members']:
   p=HERE/row['path'];need((p.stat().st_size,sha(p.read_bytes()))==(row['bytes'],row['sha256']),'sealed member')
  need(seal['review_sha256']==sha((HERE/'report.json').read_bytes()),'report hash')
  print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
 else:
  (HERE/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
  (HERE/'sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf8')
  print(json.dumps({'passed':True,'matched_APK_modules':4,'source_anchors':len(report['source_anchors']),'negative_fixtures':len(report['negative_static_source_fixtures'])}))
