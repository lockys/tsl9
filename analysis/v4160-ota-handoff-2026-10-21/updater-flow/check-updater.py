"""Inert original APK/ZIP/wxapkg/source audit; never evaluates JavaScript."""
import argparse,hashlib,json,re,struct,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
APK=W/'publish-tsl9/artifacts/apk/安卓-TSL电子模块-1.2.7-1.apk'
PRIOR=W/'experiments/tsl9-apk-ota-contract/source-map.json'
VERIFIER=W/'experiments/tsl9-apk-ota-contract/verify-source.py'
UP='7686EA01BD32C12F10E0820688FFC052.js';BLE='BDB12361BD32C12FDBD74B66CADFC052.js';DEV='7FE9D4A3BD32C12F198FBCA429EFC052.js'
APK_SHA='10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee'
PKG_SHA='6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3'
APP_SHA='98d0959f26747f9ec867dab56efe32cb3dfaa2769dd6aa32fd48679c3870a188'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(j):return (json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def need(v,m):
 if not v:raise AssertionError(m)
def load(p):return json.loads(p.read_bytes())
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def balanced(s,start,left='{',right='}'):
 need(s[start]==left,'Balanced delimiter start');depth=0;quote=None;i=start
 while i<len(s):
  c=s[i]
  if quote:
   if c=='\\':i+=2;continue
   if c==quote:quote=None
  elif c in ('"',"'",'`'):quote=c
  elif s.startswith('//',i):
   j=s.find('\n',i+2);i=len(s) if j<0 else j;continue
  elif s.startswith('/*',i):
   j=s.find('*/',i+2);need(j>=0,'Closed source comment');i=j+2;continue
  elif c==left:depth+=1
  elif c==right:
   depth-=1
   if depth==0:return i+1
  i+=1
 raise AssertionError('Unclosed source delimiter')
def module_span(s,name):
 marker='define("'+name+'",';at=s.find(marker);need(at>=0 and s.find(marker,at+1)<0,'Unique literal module '+name)
 end=balanced(s,s.index('(',at),'(',')')
 if s[end:end+1]==';':end+=1
 return at,end
def function_span(s,key,start=0,end=None):
 end=len(s)if end is None else end;pattern=re.compile(r'(?<![A-Za-z0-9_$])'+re.escape(key)+r':function\(');hits=list(pattern.finditer(s,start,end));need(len(hits)==1,'Unique function '+key)
 at=hits[0].start();body=s.index('{',hits[0].end(),end);return at,balanced(s,body)
def marker_function_span(s,marker):
 at=s.find(marker);need(at>=0 and s.find(marker,at+1)<0,'Unique literal function marker '+marker);body=s.index('{',at);return at,balanced(s,body)
def source_row(name,member,s,start,end,module=None):
 text=s[start:end];raw=text.encode('utf8');return dict(name=name,package_member=member,module=module,original_start_codepoint=start,original_end_codepoint=end,original_start_utf16_codeunit=len(s[:start].encode('utf-16-le'))//2,original_end_utf16_codeunit=len(s[:end].encode('utf-16-le'))//2,original_start_utf8_byte=len(s[:start].encode('utf8')),original_end_utf8_byte=len(s[:end].encode('utf8')),original_line=s.count('\n',0,start)+1,source_bytes=len(raw),sha256=sha(raw),source_utf8=text)
def require_tokens(text,tokens,label):
 for t in tokens:need(t in text,'Required original source fact '+label+': '+t)
def fact_gate(snips):
 require_tokens(snips['updater.ready'],['this.stop(),this.is_app=Number(t)','e.PageSize=g/n.length,r.PageSize!=e.PackSize','e.hexbuf=n,e.prepare()','r.BytesCount!=g','15e3','n[d][0]<<8|n[d][1]','o&=65535'],'ready order/fields')
 require_tokens(snips['updater.stop'],['this.updataIng=!1,this.PageSize=0,this.hexbuf=[],this.isRead=!1,clearInterval(this.timeoutid)'],'stop exact order')
 require_tokens(snips['updater.start'],['this.index=-1,this.retryCount=0,this.updataIng=!0,this.Write()'],'start order')
 require_tokens(snips['updater.prepare'],['this.TxSend(85','this.GetUidUint8Array()'],'U request')
 require_tokens(snips['updater.Write'],['clearInterval(this.timeoutid)','++this.retryCount>=10','setInterval(function(){this.Write()}.bind(this),1200)','this.TxSend(83','n=e[0]<<8|e[1]','e.length!=this.PageSize','this.TxSend(87,e)','this.index=-1,this.Read()','this.UpgradeEnd()','i&&this.stop()'],'Write guard/timer/transitions')
 require_tokens(snips['updater.Read'],['clearInterval(this.timeoutid)','++this.retryCount>=5','setInterval(function(){this.SendRead()}.bind(this),1e3)','this.index=0,this.retryCount=0','this.Verify(t)&&(this.index++,this.retryCount=0','this.SendRead()','this.UpgradeEnd()'],'Read guard/timer/transitions')
 need('this.PageSize'not in snips['updater.Read'],'No Read full-page-length gate')
 require_tokens(snips['updater.Verify'],['for(i=0;i<t.length;i++)','t[i]!=this.hexbuf[this.index][i]','return 0!=i'],'nonempty prefix comparison')
 require_tokens(snips['updater.rxCallback'],['this.updataIng||85==t','2==e.length&&1==e[1]','20==this.update.deviceinfo.hw_ver','i.isAdmin()','this.retryCount=0,this.index=0,e[0]==this.is_app?this.Write():this.ErrInfo','1==e.length&&0==e[0]||e.length==this.PageSize&&this.Verify(e)','case 69:this.UpdateVerNumber0x45()'],'rx source guards/order')
 require_tokens(snips['updater.UpgradeEnd'],['this.TxSend(69'],'E request');need('clearInterval'not in snips['updater.UpgradeEnd']and'this.stop'not in snips['updater.UpgradeEnd'],'E does not clear/stop')
 require_tokens(snips['updater.UpdateVerNumber0x45'],['this.stop(),wx.showLoading','this.is_app?this.update.deviceinfo.fw_ver:this.update.deviceinfo.bt_ver','geturl("updateok")','!1,1e4'],'E reply stops before remote metadata')
 require_tokens(snips['updater.SendRead'],['this.TxSend(82','this.index>>>8&255,255&this.index','this.GetUidUint8Array()'],'R BE index request')
 require_tokens(snips['updater.GetUidUint8Array'],['i.getUidUint8Array(this.update.deviceinfo.buf)'],'UID delegation')
 require_tokens(snips['app.getUidUint8Array'],['t.length>=18?t.slice(4,18):new Uint8Array(14)'],'14B source helper')
 require_tokens(snips['updater.TxSend'],['e.connIsOK()?e.tx(t,i):(this.stop(),this.ErrInfo'],'connection gate/stop')
 need(snips['updater.ErrInfo'].count('i.modal(')==1 and'this.stop'not in snips['updater.ErrInfo']and'clearInterval'not in snips['updater.ErrInfo'],'ErrInfo only modal')
 need('stop('not in snips['app.modal']and'clearInterval'not in snips['app.modal']and'stop('not in snips['app.msgClose']and'clearInterval'not in snips['app.msgClose'],'Modal/message helper does not stop updater')
 require_tokens(snips['app.onHide'],['require("'+UP+'").stop()'],'external onHide stop')
 require_tokens(snips['BLE.tx'],['var r=this.txvar.mtu;r>244&&(r=244)','c=[85,127,t]','s>>>8','255&s','for(a=2;a<c.length;a++)n+=c[a]','c.push(255&n)','c.splice(0,r)','this.txData.index=0,this.txData.buf=[]','this.txCallback(!0)'],'encoder/chunks')
 require_tokens(snips['BLE.txCallback'],['this.txData.retryCount=0','++this.txData.retryCount<10'],'BLE retry')
 require_tokens(snips['BLE.txData'],['e.txData.index++,e.txCallback(!0)','e.txCallback(!1)'],'async BLE completions')
 require_tokens(snips['BLE.connIsOK'],['this.txvar.notify&&this.txvar.deviceId&&this.txvar.serviceId&&this.txvar.characteristicId'],'truthy connection')
 require_tokens(snips['index.rxCallback'],['case 85:case 82:case 83:case 87:case 69:n.rxCallback(a,i)'],'page receive dispatch')
 require_tokens(snips['index.onLoad'],['a.init(this.rxCallback,this.connCallback,this.notifyCallback)'],'BLE callback wiring')
 require_tokens(snips['index.updater_require_context'],['a=require("../../'+BLE+'")','n=require("../../'+UP+'")'],'Original page relative module aliases')
def derive():
 need(APK.is_file()and APK.stat().st_size<128*1024*1024 and sha(APK.read_bytes())==APK_SHA,'Original local APK127 identity')
 need(sha(VERIFIER.read_bytes())=='05e86a93a7a2896058eee1354c1f17abce622757bc6af050e89a94ee2f6509aa','Prior complete-source verifier identity')
 need(sha(PRIOR.read_bytes())=='adb37a96b215077525fe109990fcf8fde4ffc630b59e4c217365c98297ff8129','Six-section original fixture')
 member='assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg'
 with zipfile.ZipFile(APK)as z:
  info=z.getinfo(member);need(info.file_size<2*1024*1024,'Bounded embedded package');pkg=z.read(member)
 need(sha(pkg)==PKG_SHA and pkg[0]==0xbe and pkg[13]==0xed,'Original embedded package')
 indexbytes,bodybytes=struct.unpack_from('>II',pkg,5);count=struct.unpack_from('>I',pkg,14)[0];at=18;files={};inventory=[]
 for _ in range(count):
  need(at+4<=14+indexbytes,'Index string bound');n=struct.unpack_from('>I',pkg,at)[0];at+=4;need(n<4096 and at+n+8<=14+indexbytes,'Bounded member name');name=pkg[at:at+n].decode('utf8');at+=n;off,z=struct.unpack_from('>II',pkg,at);at+=8
  need(name not in files and off>=14+indexbytes and off+z<=len(pkg),'Distinct bounded member body');raw=pkg[off:off+z];files[name]=raw;inventory.append(dict(name=name,package_offset=off,bytes=z,sha256=sha(raw)))
 need(count==76 and at==14+indexbytes and 14+indexbytes+bodybytes==len(pkg),'Exact76-package index/body extent')
 appraw=files['/appservice.app.js'];need(sha(appraw)==APP_SHA,'Original appservice identity');app=appraw.decode('utf8');texts={k:v.decode('utf8')for k,v in files.items()if k.endswith(('.js','.json','.html','.wxml','.wxss'))}
 snippets=[];snips={}
 def add(name,member,start,end,module=None):
  r=source_row(name,member,texts[member],start,end,module);snippets.append(r);snips[name]=r['source_utf8'];return r
 starts={}
 for name,label in[(UP,'updater'),(BLE,'BLE'),(DEV,'device')]:
  x,y=module_span(app,name);starts[label]=(x,y);add(label+'.full_module','/appservice.app.js',x,y,name)
 for name,label in[(UP,'updater'),(BLE,'BLE')]:
  merged=texts['/app-service.js'];x,y=module_span(merged,name);r=add(label+'.alternate_bundle_full_module','/app-service.js',x,y,name)
  need(r['source_utf8']==snips[label+'.full_module'],'Original alternate-bundle exact literal module identity')
 for key in ['Check','ready','stop','start','prepare','rxCallback','Read','Write','ErrInfo','SendRead','UpgradeEnd','Verify','Plan','UpdateVerNumber0x45','GetUidUint8Array','TxSend']:
  x,y=function_span(app,key,*starts['updater']);add('updater.'+key,'/appservice.app.js',x,y,UP)
 for key in ['tx','txvarinit']:
  x,y=function_span(app,key,*starts['BLE']);add('BLE.'+key,'/appservice.app.js',x,y,BLE)
 for key in ['txData','txCallback','connIsOK','init']:
  x,y=marker_function_span(app[starts['BLE'][0]:starts['BLE'][1]],'"'+key+'",(function(');x+=starts['BLE'][0];y+=starts['BLE'][0];add('BLE.'+key,'/appservice.app.js',x,y,BLE)
 for key in ['getUidUint8Array','Hex2Dec','getjson','modal','msgClose','isAdmin','onHide']:
  x,y=function_span(app,key);add('app.'+key,'/appservice.app.js',x,y,'app.js')
 x,y=function_span(texts['/app-service.js'],'getUidUint8Array');r=add('app.alternate_bundle_getUidUint8Array','/app-service.js',x,y,'app.js');need(r['source_utf8']==snips['app.getUidUint8Array'],'Same helper definition in both original bundles')
 for key in ['getinfo','geturl']:
  x,y=function_span(app,key,*starts['device']);add('device.'+key,'/appservice.app.js',x,y,DEV)
 index_member='/chunk_2.appservice.js';it=texts[index_member]
 for key in ['rxCallback','onLoad','connCallback','notifyCallback']:
  x,y=function_span(it,key);add('index.'+key,index_member,x,y,'pages/index/index.js')
 # Retain require prologues around the literal aliases used by the selected receive routing.
 import_literal='require("../../'+UP+'")';mi=it.find(import_literal);need(mi>=0,'Original page updater import');add('index.updater_require_context',index_member,max(0,mi-220),mi+len(import_literal)+80,'pages/index/index.js')
 # All six prior exact source sections rechecked through the original APK, independently of extracted copies.
 for r in load(PRIOR)['sections']:
  t=app[r['original_start_codepoint']:r['original_end_codepoint']];need(t==r['source_utf8']and sha(t.encode())==r['sha256']and app.count('\n',0,r['original_start_codepoint'])+1==r['original_line'],'Prior exact section '+r['name'])
 fact_gate(snips)
 term_scan={};terms=['PackSize','PageSize','GetUidUint8Array','getUidUint8Array','TxSend','UpdateVerNumber0x45','rxCallback']
 for term in terms:
  hits=[]
  for name,raw in files.items():
   # Raw ASCII token search covers all76 bodies, including non-JS files; source char positions only for UTF8 text.
   offsets=[m.start()for m in re.finditer(re.escape(term.encode()),raw)]
   if offsets:
    text=raw.decode('utf8');
    for off in offsets:
     pos=len(raw[:off].decode('utf8'));hits.append(dict(package_member=name,utf8_byte=off,codepoint=pos,line=text.count('\n',0,pos)+1,following_assignment_token=bool(re.match(r'\s*=(?!=)',text[pos+len(term):]))))
  term_scan[term]=dict(occurrences=len(hits),sites=hits)
 need(term_scan['PackSize']['occurrences']==4 and all(h['package_member']in('/appservice.app.js','/app-service.js')and not h['following_assignment_token']for h in term_scan['PackSize']['sites']),'Four literal PackSize reads in two original bundle copies; no simple assignments')
 # Named static assignments/definitions; do not claim dynamic keys/getters/prototype mutations are excluded.
 assignment_scan=[]
 for member,text in texts.items():
  for field in ['PageSize','PackSize','GetUidUint8Array','TxSend','getUidUint8Array']:
   for m in re.finditer(r'(?<![A-Za-z0-9_$])'+re.escape(field)+r'\s*(?::|=(?!=))',text):
    assignment_scan.append(dict(package_member=member,field=field,codepoint=m.start(),utf8_byte=len(text[:m.start()].encode()),literal_form=text[m.start():m.end()]))
 ready_calls=[];stop_calls=[]
 for member,text in texts.items():
  for m in re.finditer(r'\.ready\([^)]{0,100}\)',text):ready_calls.append(dict(package_member=member,codepoint=m.start(),literal=text[m.start():m.end()]))
  for m in re.finditer(r'\.stop\(\)',text):stop_calls.append(dict(package_member=member,codepoint=m.start()))
 responses=[];aggregate_indices=[];aggregate_bytes=0;all_checksums=True
 for suffix in ['0000','0020','0040','0060']:
  p=W/f'apk-analysis/tsl9-server-current/runtime-response-{suffix}.json';r=load(p);hexrows=r['hex'];lens=[];pageindices=[]
  for hi,h in enumerate(hexrows):
   need(isinstance(h,str)and len(h)%2==0 and re.fullmatch('[0-9A-Fa-f]+',h)is not None,'Saved response normal hexadecimal page');d=bytes.fromhex(h);lens.append(len(d));pageindices.append((d[0]<<8)|d[1])
   need(isinstance(r['CheckCode'][hi],int)and not isinstance(r['CheckCode'][hi],bool),'Actual numeric CheckCode shape');all_checksums=all_checksums and r['CheckCode'][hi]==sum(d)&65535
  aggregate_indices.extend(pageindices);aggregate_bytes+=sum(lens)
  responses.append(dict(source=meta(p),PageCount=r.get('PageCount'),BytesCount=r.get('BytesCount'),PackSize=r.get('PackSize'),PageSize_present='PageSize'in r,PageSize_numeric=isinstance(r.get('PageSize'),(int,float))and not isinstance(r.get('PageSize'),bool),page_rows=len(hexrows),page_lengths=sorted(set(lens)),page_first_index=min(pageindices),page_last_index=max(pageindices),parsed_page_byte_total=sum(lens)))
 need(all(r['PageCount']==75 and r['BytesCount']==76950 and r['PackSize']==1026 and not r['PageSize_present']and r['page_lengths']==[1026]for r in responses),'Actual saved schema is PackSize1026 and absent PageSize')
 need(aggregate_indices==list(range(75))and aggregate_bytes==76950 and all_checksums,'Complete saved75page source shape andsum16 checks')
 negative=[]
 mutants=[('Write_limit_moved_to11','updater.Write','++this.retryCount>=10','++this.retryCount>=11'),('Read_limit_moved_to6','updater.Read','++this.retryCount>=5','++this.retryCount>=6'),('Read_timer_wrongly_calls_Read','updater.Read','setInterval(function(){this.SendRead()}','setInterval(function(){this.Read()}'),('PageSize_compared_instead_PackSize','updater.ready','r.PageSize!=e.PackSize','r.PageSize!=e.PageSize'),('UID_wrong12Bslice','app.getUidUint8Array','t.slice(4,18)','t.slice(4,16)'),('S_mismatch_silently_stops','updater.ErrInfo','i.modal(','this.stop(),i.modal('),('E_silently_clears_interval','updater.UpgradeEnd','this.TxSend(69','clearInterval(this.timeoutid),this.TxSend(69'),('callback_BLE_retry_limit_changed','BLE.txCallback','++this.txData.retryCount<10','++this.txData.retryCount<9'),('Verify_full_length_invented','updater.Verify','return 0!=i','return i==this.PageSize'),('E_stop_order_changed','updater.UpdateVerNumber0x45','this.stop(),wx.showLoading','wx.showLoading')]
 for label,key,old,new in mutants:
  mm=dict(snips);need(old in mm[key],'Mutant source token exists');mm[key]=mm[key].replace(old,new,1)
  try:fact_gate(mm)
  except AssertionError as ex:negative.append(dict(case=label,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted source-fact mutation '+label)
 facts=dict(schema='APK127-original-updater-outer-flow-review-v1',passed=True,blocking_findings=[],source_chain=dict(APK=meta(APK),wxapkg_member='assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg',wxapkg_bytes=len(pkg),wxapkg_sha256=PKG_SHA,package_members=count,appservice_bytes=len(appraw),appservice_sha256=APP_SHA,prior_six_section_fixture=meta(PRIOR),prior_source_verifier=meta(VERIFIER),original_JS_not_evaluated=True),
  snippet_inventory=[{k:v for k,v in r.items()if k!='source_utf8'}for r in snippets],all76_literal_reference_scan=term_scan,static_named_property_definitions_or_assignments=assignment_scan,ready_call_literals=ready_calls,stop_call_sites=stop_calls,
  initialized_updater_state=dict(update=None,is_app=0,hexbuf=[],index=0,PageSize=0,is_start=False,timeoutid=None,isRead=False,retryCount=0,updataIng=0,PackSize_property_present_in_literal=False),
  outer_flow={
   'Check':dict(order=['update=e','if !t and is_start: is_start=false;start();return true','else if !t: page-dependent modal(ready1 callback) or reLaunch','return false'],updates_current_context_before_branch=True),
   'ready':dict(order=['Read update.deviceinfo.id.length before stop; require24','stop()','is_app=Number(t)','Create local downloaded page/checksum arrays','Download callback appends pages; recurse if count<PageCount','Require exact page count','Hex2Dec each page; require BE page index==array index andsum16 checksum','Require nonzero/equal BytesCount','Assign PageSize=total_bytes/page_count','Compare response.PageSize != updater.PackSize','Only then assign hexbuf andprepare()'],download_timeout_ms=15000,page_size_is_average_not_per_page_uniformity_gate=True,network_failure_helper_does_not_invoke_update_callback=True,request_cancellation_or_generation_token_present=False),
   'prepare':dict(order=['showLoading','Evaluate mode+GetUid helper/spread/Uint8Array','TxSend U85'],own_timer_installed=False),
   'start':dict(order=['index=-1','retryCount=0','updataIng=true','Write()']),
   'stop':dict(order=['updataIng=false','PageSize=0','hexbuf=[]','isRead=false','clearInterval(timeoutid)'],fields_not_reset=['index','retryCount','is_start','timeoutid handle value','is_app','update'],does_not_cancel_BLE_inflight_callbacks_or_download_callbacks=True),
   'Write':dict(order=['clearInterval(previous timeoutid)','if hexbuf.length==0:stop;ErrInfo;return','if inactive:stop;ErrInfo;return','preincrement retry; >=10:stop;ErrInfo;return','install repeating1200ms Write timer','index==-1: UId/control assembly;TxSend S83','0<=index<len normalcase: readBEindex; require equalindex andpage.length==PageSize;Plan;TxSend W87','index==len:loading100%; isRead?index=-1,Read():UpgradeEnd()','overflow/page validation localerror:ErrInfo then finalstop'],retry_increment_before_timer_and_completion_branch=True,max_entries_past_retry_gate_without_reset=9,not_guaranteed_send_count=True),
   'Read':dict(order=['clearInterval(previous timeoutid)','inactive:stop;ErrInfo;return','preincrement retry; >=5:stop;ErrInfo;return','install repeating1000ms SendRead timer','index==-1: index=0;retryCount=0;Plan;SendRead','index<len: if Verify(response), index++,retryCount=0,Plan; then SendRead unconditionally','index==len at method entry: loading100%;UpgradeEnd'],max_entries_past_retry_gate_without_reset=4,timer_callback_increments_retry=False,absent_reply_finite_retry_bound=False,last_successful_page_still_sends_R_at_index_length=True,completion_requires_later_Read_invocation=True,full_response_length_required=False),
   'Verify':dict(comparison='For each incoming byte, loose != againsthexbuf[index][i]; return incominglength!=0 after loop',nonempty_matching_prefix_accepted=True,exact_page_length_check_inside_Verify=False),
   'SendRead':dict(command=82,payload_shape='BE16 index followed by helper14 bytes under ordinary buffer semantics',payload_length=16,does_not_increment_retry_or_change_index=True),
   'UpgradeEnd':dict(command=69,payload_shape='mode byte followed by helper14 bytes',payload_length=15,does_not_clear_or_replace_timer=True,does_not_set_inactive=True),
   'UpdateVerNumber0x45':dict(order=['stop()','showLoading','read is_app-dependent fw_ver orbt_ver','geturl updateok andgetjson'],response_payload_checked=False,timeout_ms=10000,version_fields_are_current_named_fields_not_fw_ver_new_bt_ver_new=True,reply_while_inactive_ignored_by_rx_guard=True)},
  receive_transitions=dict(outer_guard='updataIng || type==85',separate_expected_command_or_phase_gate_present=False,U85='is_start=false; truthyis_app: e[0]==0 starts else is_start=true; falsyis_app: e[0]==1 starts elsemodal. No length guard.',S83=dict(order=['Set isRead iff length2 ande[1]==1','hw_ver==20 forcesfalse','isAdmin truthy forcesfalse','retryCount=0,index=0','e[0]==is_app?Write():ErrInfo()'],mismatch_calls_stop=False,mismatch_keeps_prior_Write_timer=True),W87='Accept singlebytezero OR length==PageSize andVerify; accepted incrementsindex/resetretry; alwaysWrite()',R82='Read(payload)',E69='UpdateVerNumber0x45() withoutpayload orcompletion-phase check'),
  source_callback_binding=dict(updater_interval_callbacks='Both timer function expressions use.bind(this).',download_callbacks='Capturelive exportas e; callbackreadsandwritescurrente state, nooperationgeneration/cancellation token.',BLE_receive_route='index.onLoad passesindexrx toBLE.init; receive parsercallsit; indexrx forwardsfivecommandtypes ton.rxCallback asamethod.',alternate_original_bundles='Both packageappservice andapp-service containexactlyidentical updaterandBLEmodule literals; bothGetUid helperdefinitions alsoidentical.'),
  timer_persistence=dict(prepare_missing_U='No own U retry/deadline afterinitialready.stop.',S_mismatch='ErrInfo->App.modal->msgClose affectsUI only; activeWrite timer remains andlaterWrite can send page0.',E_from_Write='1200msWrite interval alreadyinstalled andremains; each laterWrite mayresendE untilreply/stop/retryguard.',E_from_Read='1000msSendRead interval remains afterUpgradeEnd; withoutreply maykeep sendingR withoutretrygrowth.',stop='Clears only stored updaterinterval; noBLE/HTTPcancel.'),
  helper_contract=dict(GetUidUint8Array='Delegates App helper with update.deviceinfo.buf.',App_helper='buf.length>=18 ?buf.slice(4,18):newUint8Array(14)',ordinary_output_bytes=14,deviceinfo_id_source='getinfo computes24hexchars frombuffer.slice(4,16), only12bytes; controlhelper additionallyincludespositions16,17.',short_buffer_returns_zero14=True,undefined_buffer_throws_before_TxSend=True,real_UID_values_read_or_emitted=False,generated_UID_frames=False),
  PageSize_PackSize=dict(all76_raw_bodies_scanned=True,PackSize_literal_occurrences=4,PackSize_reads_per_identical_original_bundle_copy=2,PackSize_simple_named_definition_or_assignment_found=False,PageSize_definitions=['initial0','stop resets0','ready average assignment'],comparison_uses_distinct_fields=True,saved_response_schema=responses,saved_response_aggregate=dict(pages=75,BE_page_index_sequence_0_to74=True,BytesCount=76950,all_sum16_checks_match=True,computed_PageSize_average=1026,UID_or_response_raw_payloads_copied=False),
   ordinary_plain_export_cases=[dict(case='savedresponse PageSize absent, updaterPackSize absent',expression='undefined != undefined',result=False,ready_not_blocked_by_this_specific_check=True),dict(case='responsePageSize numeric1026 added; updaterPackSize absent',expression='1026 != undefined',result=True,ready_returns_afterPageSize_assignment_beforehexbuf_prepare=True),dict(case='external updaterPackSize also1026, responsePageSize1026',expression='1026 !=1026',result=False,externalmutation_not_established=True)],
   constant1026_is_in_saved_pages_not_the_updater_algorithm=True,dynamic_bracket_properties_prototypes_getters_external_aliases_not_excluded=True),
  error_effects=dict(ErrInfo_transitive='updater.ErrInfo onlyApp.modal; App.modal firstmsgClose(UI only), thenpossiblyshowModal; no updaterstop/clearInterval.',
   caught_exceptions_in_selected_outer_functions=False,examples=[
    dict(site='ready field access beforestop',already_done=[],if_throw='No automaticcleanup/stop fromthis function.'),
    dict(site='prepare UID/helper/transport exception',already_done=['ready PageSize andhexbuf assigned','prepare loading'],if_throw='No automaticrollback orU retrytimer.'),
    dict(site='Write UID/Plan/TxSend/validationErrInfo exception',already_done=['priorinterval cleared','retry incremented','newWrite interval installed'],if_throw='Finalstop afterErrInfo maynotexecute; existing sideeffectsremain.'),
    dict(site='Read Verify/Plan/SendRead exception',already_done=['priorinterval cleared','retry incremented','newSendRead interval installed'],if_throw='No source-levelcatch/cleanup; currenttimerremains unlessanotherstop.'),
    dict(site='UpdateVerNumber0x45 latergetter/API exception',already_done=['stop completed'],if_throw='Alreadyinactive/pagescleared; no rollback.'),
    dict(site='BLE receive callback exception',already_done=['frame checksum accepted'],if_throw='Buffer normalizationto[0] andstate0 statements areaftercallback andcanbeskipped.')]),
  transport_source_contract=dict(frame='55 7F type lenBE16 payload sum8(type+lenbytes+payload)',chunk_limit='initial20; MTUevents assignATT_MTU−3; upperclamp244; no localpositive lowerbound',W_page1026_frame_bytes_if_saved_schema=1032,UID_control_frames_not_generated=True,
   shared_txData_identity='Literalstateobject isoverwritten bydefineProperty txData function;tx attaches.index/.buf tofunctionobject;txCallbacksuccess sets.retryCount=0.',
   async_success='writeBLE success increments sharedindex then txCallback(true); resetsretry eachsuccess andsendsnextchunk.',async_failure='pre++sharedretry<10 resendscurrentchunk; thresholddoesnotstopupdater.',
   overlapping_tx_replaces_shared_buffers_index=True,TxSend_return_is_not_delivery_or_ACK=True,connIsOK_returns_truthy_last_identifier_not_necessarily_boolean=True,noqueue_or_callback_cancellation_proved=True),
  FSM_implementation_boundary=dict(source_supported_components=['DistinctWrite-entry andRead-entry transitionrules','External1000/1200ms timerevents withoriginalcallback identities','OrderedUI/helper/transport effects thatmaythrow','IndependentBLEchunk-completion events andshared queue state','ExactdefaultPageSize/PackSize andloose equalitycases underdeclaredplain-value profile'],
   unproved=['Externalmoduleproperty mutation/getters/aliases','Exacttimer scheduling andinflightcallback interleavings','Platformwxexceptions/callbackreturn/cancellation semantics','Serverfuture-response schema/order/remote effects','ActualBLEdelivery,receivercompatibility,residentABI,physicalupdate andboot'],automatic_fix_toPackSize_or_retry_behavior_proposed=False),
  negative_literal_fixtures=negative,JS_executed=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False,original_UID_packet_generated=False,OTA_ready=False)
 return dict(schema='APK127-bounded-inert-module-function-source-v1',sections=snippets,JS_executed=False),dict(schema='APK127-original-wxapkg76-member-inventory-v1',members=inventory,package_sha256=PKG_SHA),facts
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();literal,inventory,report=derive()
 for n,j in [('literal-sources.json',literal),('package-inventory.json',inventory),('updater-flow.json',report)]:
  raw=enc(j);p=HERE/n
  if a.check:need(p.read_bytes()==raw,'Readonly exact '+n)
  else:need(not(HERE/'seal.json').exists(),'No sealedoverwrite');p.write_bytes(raw)
 for name,key in [('original-updater-module.js.txt','updater.full_module'),('original-BLE-module.js.txt','BLE.full_module')]:
  r=next(r for r in literal['sections']if r['name']==key);raw=r['source_utf8'].encode('utf8');p=HERE/name
  need(sha(raw)==r['sha256'],'Full inert module exact source')
  if a.check:need(p.read_bytes()==raw,'Readonly inert full module '+name)
  else:need(not(HERE/'seal.json').exists(),'No sealedoverwrite');p.write_bytes(raw)
 if a.check:
  ss=load(HERE/'seal.json');need(ss['passed'],'Ownsealpassed')
  for r in ss['members']:
   raw=(HERE/r['path']).read_bytes();need(len(raw)==r['bytes'] and sha(raw)==r['sha256'],'Ownsealmember')
 print(json.dumps(dict(passed=True,readonly=a.check,original_package_files=76,literal_sections=len(literal['sections']),PackSize_literal_occurrences=report['PageSize_PackSize']['PackSize_literal_occurrences'],negative_count=len(report['negative_literal_fixtures']),JS_executed=False,network=False,UID_frames_generated=False)))
if __name__=='__main__':main()
