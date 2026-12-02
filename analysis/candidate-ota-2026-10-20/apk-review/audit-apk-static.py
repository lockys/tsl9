"""Read-only source-text audit. Does not evaluate any JavaScript or send data."""
from pathlib import Path
import hashlib
import json
import re
import collections

W = Path(r'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
A = W/'apk-analysis'
M = A/'miniapp'
OUT = Path(__file__).resolve().parent
OTA = '7686EA01BD32C12F10E0820688FFC052.js'
BLE = 'BDB12361BD32C12FDBD74B66CADFC052.js'
APP = 'app.js'
sha = lambda b: hashlib.sha256(b).hexdigest()


def location(path, text, start, end):
    """Byte offsets are zero-based UTF-8, end exclusive, over original bytes."""
    return dict(file=path.relative_to(A).as_posix(), sha256=sha(path.read_bytes()),
                byte_offset=len(text[:start].encode('utf-8')),
                byte_end_exclusive=len(text[:end].encode('utf-8')),
                source=text[start:end])


def witness(path, snippet):
    text = path.read_text(encoding='utf-8')
    assert text.count(snippet) == 1, (path, snippet)
    start = text.index(snippet)
    return location(path, text, start, start+len(snippet))


def main():
    files = sorted(f for f in M.rglob('*') if f.is_file())
    assert len(files) == 76
    inventory = [dict(file=f.relative_to(A).as_posix(), bytes=f.stat().st_size, sha256=sha(f.read_bytes())) for f in files]
    occurrences, imports, mechanisms = [], [], collections.defaultdict(list)
    escaped_additional_hits = []
    terms = ['Object.assign', 'Object.defineProperty', 'Object.setPrototypeOf', '__proto__', 'Reflect.set', 'Proxy', 'eval(', 'new Function']
    for f in files:
        if f.suffix not in ['.js', '.json', '.html']: continue
        text = f.read_text(encoding='utf-8')
        for m in re.finditer(r'PackSize|PageSize', text):
            start, end = m.start(), m.end()
            after = text[end:end+3]
            kind = 'object_literal_definition' if after.startswith(':') else 'assignment' if after.startswith('=') and not after.startswith('==') else 'read'
            row = location(f, text, start, end)
            row.update(property=m.group(), use=kind, context=text[max(0,start-32):min(len(text),end+65)])
            occurrences.append(row)
        normalized = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1),16)), text)
        if any(normalized.count(k) != text.count(k) for k in ['PackSize','PageSize']):
            escaped_additional_hits.append(f.relative_to(A).as_posix())
        for m in re.finditer(re.escape(OTA), text):
            imports.append(location(f,text,max(0,m.start()-40),min(len(text),m.end()+55)))
        for term in terms:
            count = text.count(term)
            if count: mechanisms[term].append(dict(file=f.relative_to(A).as_posix(),count=count))
    assert not escaped_additional_hits
    counts = collections.Counter((x['file'],x['property'],x['use']) for x in occurrences)
    assert sum(x['property']=='PackSize' for x in occurrences) == 4
    assert all(x['use']=='read' for x in occurrences if x['property']=='PackSize')
    assert {x['file'] for x in occurrences} == {'miniapp/app-service.js','miniapp/appservice.app.js'}
    assert not mechanisms['Object.assign'] and not mechanisms['Reflect.set'] and not mechanisms['Object.setPrototypeOf']

    provenance = json.loads((A/'readable/provenance.json').read_text(encoding='utf-8'))
    modules = {}
    original = M/'appservice.app.js'
    text = original.read_text(encoding='utf-8')
    for name in [OTA,BLE,APP]:
        entry = next(x for x in provenance if x['module']==name)
        sliced = text[entry['sourceStart']:entry['sourceEnd']]
        assert sha(sliced.encode('utf-8')) == entry['originalSha256']
        modules[name] = dict(character_start=entry['sourceStart'],character_end_exclusive=entry['sourceEnd'],
                             utf8_byte_start=len(text[:entry['sourceStart']].encode('utf-8')),
                             utf8_byte_end_exclusive=len(text[:entry['sourceEnd']].encode('utf-8')),
                             original_module_slice_sha256=sha(sliced.encode('utf-8')),
                             original_file_sha256=sha(original.read_bytes()))

    snippets = {
      'initial_object':'module.exports={update:null,is_app:0,hexbuf:[],index:0,PageSize:0,is_start:!1,timeoutid:null,isRead:!1,retryCount:0,updataIng:0,Check:',
      'ready_alias':'this.stop(),this.is_app=Number(t);var e=this,n=[],s=[];',
      'guard':'if(e.PageSize=g/n.length,r.PageSize!=e.PackSize)return void e.ErrInfo("数据页大小"+r.PageSize,"下载时校验出错"+e.PackSize);e.hexbuf=n,e.prepare()',
      'stop_assignment':'this.updataIng=!1,this.PageSize=0,this.hexbuf=[],this.isRead=!1,clearInterval(this.timeoutid)',
      'page_accumulation':'for(var a=0;a<r.hex.length;a++)s.push(r.CheckCode[a]),n.push(r.hex[a]);',
      'page_number':'if(n[d]=i.Hex2Dec(n[d]),(f=n[d][0]<<8|n[d][1])!=d)return void e.ErrInfo("数据序号"+f,"下载时校验出错"+d);',
      'page_checksum':'for(o=0,u=0;u<n[d].length;u++)o+=n[d][u],o&=65535,g++;if(s[d]!=o)return void e.ErrInfo("数据校验"+s[d],"下载时校验出错"+o)',
      'page_count':'if(n.length!=r.PageCount)return void e.ErrInfo("数据过长"+n.length,"下载时校验出错"+r.PageCount);',
      'byte_count':'if(r.BytesCount!=g)return void e.ErrInfo("数据长度"+r.BytesCount,"下载时校验出错"+g);',
      'response_passthrough':'success:function(t){n&&getApp().msgClose(),e&&e(t.data)}',
      'frame_header':'var r=this.txvar.mtu;r>244&&(r=244);var a,i,s=e?e.length:0,c=[85,127,t];for(c.push(s>>>8),c.push(255&s),a=0;a<s;a++)c.push(e[a]);',
      'frame_checksum':'var n=0;for(a=2;a<c.length;a++)n+=c[a];c.push(255&n);',
      'frame_chunking':'for(this.txData.index=0,this.txData.buf=[];c.length>0;)x.push(c.splice(0,r));',
      'mtu_change':'a.txvar.mtu=t.mtu-3',
    }
    evidence = {}
    for name,snippet in snippets.items():
        if name == 'mtu_change':
            hits = [m for m in re.finditer(re.escape(snippet),text)]
            assert len(hits) == 2
            evidence[name] = [location(original,text,m.start(),m.end()) for m in hits]
        else:
            evidence[name] = witness(original,snippet)
    consumer_calls = []
    consumer_patterns = {
       M/'chunk_14.appservice.js': [r'\bn\.ready\(s\)'],
       M/'chunk_2.appservice.js': [r'\bn\.rxCallback\(a,i\)'],
       original: [r'\bn\.Check\(o,this\)',r'\bn\.ready\(0\)',r'require\("7686EA01BD32C12F10E0820688FFC052.js"\)\.stop\(\)'],
    }
    for path,patterns in consumer_patterns.items():
        content=path.read_text(encoding='utf-8')
        for pattern in patterns:
            matches=list(re.finditer(pattern,content));assert len(matches)==1
            m=matches[0];consumer_calls.append(location(path,content,m.start(),m.end()))
    response_metadata = []
    for suffix in ['0000','0020','0040','0060']:
        p = A/'tsl9-server-current'/('runtime-response-'+suffix+'.json')
        raw = p.read_bytes();obj=json.loads(raw)
        assert obj['PageCount']==75 and obj['BytesCount']==76950 and obj['PackSize']==1026
        assert 'PageSize' not in obj
        response_metadata.append(dict(file=p.relative_to(A).as_posix(),sha256=sha(raw),keys=sorted(obj),PageCount=obj['PageCount'],BytesCount=obj['BytesCount'],PackSize=obj['PackSize'],PageSize_present=False))
    mp=Path(r'C:/Users/locky/Documents/projects/re-tsl9/candidate-bin/ch32v208-2026-10-20/manifest.json')
    manifest=json.loads(mp.read_text(encoding='utf-8'))
    candidate=manifest['outputs']['tsl9-ch32v208-candidate.bin']
    assert candidate['bytes']==76800
    result = dict(schema='APK-OTA-complete-source-reference-audit-v1',inventory=inventory,extracted_file_count=len(files),
      modules=modules,occurrences=occurrences,counts=[dict(file=f,property=p,use=u,count=c) for (f,p,u),c in sorted(counts.items())],
      ota_module_references=imports,dynamic_mechanism_literal_inventory=dict(mechanisms),escaped_property_additional_hits=escaped_additional_hits,
      direct_import_consumer_calls=consumer_calls,
      reference_analysis_limit='Complete literal and unicode-normalized PackSize/PageSize search over 76 extracted files; direct import consumers manually traced. This does not prove absence of arbitrary computed-name mutation or externally supplied prototype properties.',
      evidence=evidence,saved_responses=response_metadata,candidate=dict(manifest_sha256=sha(mp.read_bytes()),bytes=candidate['bytes'],sha256=candidate['sha256'],target_ready=manifest['target_ready'],ota_verified=manifest['ota_verified']),
      static_semantics_cases=[
       dict(case='saved_response_no_PageSize_ordinary_prototype',lhs='undefined',rhs='undefined',not_equal=False,guard_returns=False,meaning='May reach hexbuf assignment and prepare after prior validations'),
       dict(case='hypothetical_numeric_PageSize_1026_no_PackSize',lhs='number 1026',rhs='undefined',not_equal=True,guard_returns=True,meaning='Returns ErrInfo; this is not the saved response schema'),
       dict(case='unobserved_inherited_or_external_PackSize',lhs='response-dependent',rhs='environment-dependent',not_equal='unknown',guard_returns='unknown',meaning='No captured-source evidence of this mutation; host runtime was not observed')],
      frame_contract=dict(prefix=[85,127],command_bytes=1,length_bytes=2,length_endian='big',checksum='sum(command + two length bytes + payload) & 255',overhead_bytes=6,page_payload_bytes=1026,write_frame_bytes=1032,att_mtu_vs_value_limit=[dict(att_mtu=23,value_limit=20,chunks=52,last_bytes=12),dict(att_mtu=247,value_limit=244,chunks=5,last_bytes=56)]),
      boundary=dict(target_js_executed=False,synthetic_js_executed=False,network=False,device=False,control_frames_generated=False,raw_identifiers_output=False,complete_runtime_alias_analysis_claimed=False))
    (OUT/'apk-static-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(files=len(files),literal_counts=result['counts'],response_count=len(response_metadata),source_manifest_sha256=result['candidate']['manifest_sha256'],semantic_cases=result['static_semantics_cases'],boundary=result['boundary']),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
