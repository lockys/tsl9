"""Read-only PE/opaque fingerprint checker. Never executes an input EXE/BIN."""
import argparse
import base64
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent;W=HERE.parents[1];A=W.parent;R=W/"eighty-second-round"
V=A/"vendor-updater";EXE=V/"ffkjFirmwareUpdate-v3.0.exe";GUARDS={};REPLAY_PREFIXES={}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,prefix=False):
    p=Path(p).resolve();b=p.read_bytes()
    if prefix and str(p) in REPLAY_PREFIXES:b=b[:REPLAY_PREFIXES[str(p)]]
    GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b),"prefix_only":prefix};return b
def load(p):return json.loads(read(p).decode("utf-8-sig"))
def write(n,j):(HERE/n).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def H(b):
    if not b:return 0.0
    return -sum((n/len(b))*math.log2(n/len(b)) for n in Counter(b).values())
def offsets(b,p):
    assert p;out=[];start=0
    while True:
        x=b.find(p,start)
        if x<0:return out
        out.append(x);start=x+1
def runs(hits,n):
    out=[]
    for x in hits:
        if out and x<=out[-1]["end_exclusive"]:
            r=out[-1];r["last_match_offset"]=x;r["end_exclusive"]=x+n;r["matches"]+=1
        else:out.append({"start":x,"end_exclusive":x+n,"last_match_offset":x,"matches":1})
    assert sum(x["matches"] for x in out)==len(hits)
    return out

class PE:
    def __init__(self,b):
        self.b=b;self.touched=[]
        assert self.get(0,2)==b"MZ";self.pe=self.u32(60);assert self.get(self.pe,4)==b"PE\0\0"
        self.machine,self.nsections,self.timestamp,_,_,self.optional_size,self.characteristics=struct.unpack("<HHIIIHH",self.get(self.pe+4,20))
        self.op=self.pe+24;self.magic=self.u16(self.op);assert self.magic==0x10b
        self.entry=self.u32(self.op+16);self.base=self.u32(self.op+28);self.header_size=self.u32(self.op+60)
        self.section_alignment=self.u32(self.op+32);self.file_alignment=self.u32(self.op+36);self.subsystem=self.u16(self.op+68)
        self.size_image=self.u32(self.op+56);self.sections=[]
        for i in range(self.nsections):
            q=self.op+self.optional_size+40*i;s=self.get(q,40);name=s[:8].rstrip(b"\0").decode("ascii")
            vs,va,rs,rp=struct.unpack_from("<IIII",s,8);flags=struct.unpack_from("<I",s,36)[0]
            assert 0<=rp<=rp+rs<=len(b)
            self.sections.append({"name":name,"virtual_address":va,"virtual_size":vs,"raw_start":rp,"raw_end":rp+rs,"raw_bytes":rs,"flags":flags,"raw_sha256":sha(b[rp:rp+rs]),"raw_entropy":round(H(b[rp:rp+rs]),6)})
        s=sorted(self.sections,key=lambda x:x["raw_start"]);assert all(x["raw_end"]<=y["raw_start"] for x,y in zip(s,s[1:]))
        count=self.u32(self.op+92);assert count<=16
        self.directories=[]
        for i in range(count):
            rva,size=struct.unpack("<II",self.get(self.op+96+8*i,8));self.directories.append({"index":i,"rva_or_security_file_offset":rva,"bytes":size})
    def get(self,o,n):
        assert 0<=o<=o+n<=len(self.b),(o,n);self.touched.append((o,o+n));return self.b[o:o+n]
    def u16(self,o):return struct.unpack("<H",self.get(o,2))[0]
    def u32(self,o):return struct.unpack("<I",self.get(o,4))[0]
    def rva(self,x,n=1):
        if 0<=x and x+n<=self.header_size:return x
        found=[s["raw_start"]+x-s["virtual_address"] for s in self.sections if s["virtual_address"]<=x and x+n<=s["virtual_address"]+s["raw_bytes"]]
        assert len(found)==1,(hex(x),n);return found[0]
    def z(self,o,maxlen=4096):
        end=self.b.find(b"\0",o,min(len(self.b),o+maxlen));assert end>=0;return self.get(o,end-o).decode("ascii")
    def imports(self):
        d=self.directories[1];base=self.rva(d["rva_or_security_file_offset"],d["bytes"]);out=[];iat={}
        for k in range(100):
            q=base+20*k;oft,_,_,name,ft=struct.unpack("<IIIII",self.get(q,20))
            if not any((oft,name,ft)):break
            dll=self.z(self.rva(name));symbols=[];pos=self.rva(oft or ft)
            for t in range(2048):
                word=self.u32(pos+4*t)
                if not word:break
                if word&0x80000000:item={"ordinal":word&0xffff}
                else:
                    hint=self.rva(word,3);item={"hint":self.u16(hint),"name":self.z(hint+2)}
                item["IAT_VA"]=self.base+ft+4*t;symbols.append(item);iat[item["IAT_VA"]]=dict(item,dll=dll)
            else:raise AssertionError("unterminated import thunk table")
            out.append({"dll":dll,"symbols":symbols})
        else:raise AssertionError("unterminated import directory")
        return out,iat
    def resources(self):
        d=self.directories[2];base=self.rva(d["rva_or_security_file_offset"],d["bytes"]);end=base+d["bytes"];leaves=[];nodes=[];seen=set()
        def bounded(o,n):assert base<=o<=o+n<=end;return self.get(o,n)
        def walk(rel,path,depth):
            assert depth<=8 and len(nodes)<1000 and rel not in seen;seen.add(rel);q=base+rel
            raw=bounded(q,16);named,num=struct.unpack_from("<HH",raw,12);count=named+num;assert count<=1000
            nodes.append({"file_offset":q,"entries":count,"path":path})
            for k in range(count):
                n,c=struct.unpack("<II",bounded(q+16+8*k,8))
                if n&0x80000000:
                    p=base+(n&0x7fffffff);length=struct.unpack("<H",bounded(p,2))[0];key=bounded(p+2,2*length).decode("utf-16le")
                else:key=n
                pp=path+[key]
                if c&0x80000000:walk(c&0x7fffffff,pp,depth+1)
                else:
                    p=base+c;rva,size,cp,reserved=struct.unpack("<IIII",bounded(p,16));off=self.rva(rva,size);data=self.get(off,size)
                    leaves.append({"path":pp,"type_id":pp[0],"RVA":rva,"file_offset":off,"bytes":size,"sha256":sha(data),"codepage":cp,"reserved":reserved})
        walk(0,[],0)
        return {"directory_RVA":d["rva_or_security_file_offset"],"directory_file_offset":base,"directory_bytes":d["bytes"],"nodes":nodes,"leaves":leaves}

def version_info(pe,leaf):
    b=pe.b;start=leaf["file_offset"];end=start+leaf["bytes"];values=[];fixed=None;length_notes=[]
    allowed={"CompanyName","FileDescription","FileVersion","InternalName","LegalCopyright","OriginalFilename","ProductName","ProductVersion"}
    def walk(o,limit,depth):
        nonlocal fixed
        assert depth<=8 and o+6<=limit;length,vl,typ=struct.unpack("<HHH",pe.get(o,6));assert length>=6 and o+length<=limit
        p=o+6;q=p
        while q+2<=o+length and b[q:q+2]!=b"\0\0":q+=2
        assert q+2<=o+length;key=pe.get(p,q-p).decode("utf-16le");data=(q+2+3)&~3;vbytes=vl*2 if typ==1 else vl
        if data+vbytes>o+length:
            assert typ==1 and vl%2==0 and data+vl<=o+length
            length_notes.append({"key":key,"node_file_offset":o,"declared_value_length":vl,"type":typ,"UTF16_character_count_would_overrun_node":True,"bounded_byte_count_fits":True,"decoded_byte_count":vl,"original_declared_length_unit_proved":False})
            vbytes=vl
        if key=="VS_VERSION_INFO" and vl:
            v=pe.get(data,vbytes);assert len(v)>=52 and struct.unpack_from("<I",v)[0]==0xfeef04bd
            ms,ls,pms,pls=struct.unpack_from("<IIII",v,8);fixed={"file_version":[ms>>16,ms&65535,ls>>16,ls&65535],"product_version":[pms>>16,pms&65535,pls>>16,pls&65535]}
        if key in allowed:
            raw=pe.get(data,vbytes);value=raw.decode("utf-16le").rstrip("\0");assert len(value)<=512
            item={"key":key,"file_offset":data,"bytes":vbytes,"sha256":sha(raw),"characters":len(value),"value_not_printed":True}
            if key in("FileVersion","ProductVersion") and re.fullmatch(r"[0-9., ]+",value):item["public_numeric_version"]=value
            values.append(item)
        child=(data+vbytes+3)&~3
        while child+6<=o+length:
            ln=pe.u16(child)
            if not ln:break
            walk(child,o+length,depth+1);child=(child+ln+3)&~3
    walk(start,end,0)
    return {"fixed":fixed,"selected_version_fields":values,"length_unit_observations":length_notes,"standard_VERSION_tree_validated":False,"scope":"Bounded VERSION fields; nonnumeric values/paths not printed. Six leaf lengths require byte-count interpretation to fit their own nodes; this nonstandard/malformed-length caveat is retained and actual consumer semantics are not proved."}

def signature_windows(refs):
    out={}
    for image,lo,hi in(("runtime",0x11844-0x8000,0x12388-0x8000),("boot",0x2bd8-0x1000,0x2c6c-0x1000)):
        source=refs[image+"-payload"]
        def score(k):q=source[k:k+64];return len(set(q)),H(q),-k
        at=max(range(lo,hi-63),key=score);win=source[at:at+64];where=offsets(refs[image+"-transport"],win)
        assert len(set(win))>1 and where,"No corresponding admitted code signature in transport"
        out[image+"-payload"]={"offset":at,"bytes":win,"selection_domain":[lo,hi],"basis":"maximum unique bytes, then entropy, then lowest offset in already-admitted code interval"}
        out[image+"-transport"]={"offset":where[0],"bytes":win,"matching_payload_code_offset":at,"payload_window_occurrences_in_transport":where,"basis":"same contiguous admitted code signature, not an independent firmware image"}
    return out

def fingerprints(b):
    refs={}
    for image in("runtime","boot"):
        for kind in("payload","transport"):
            refs[image+"-"+kind]=read(A/"tsl9-server-current"/f"TSL9-{image}-api-{kind}.bin")
    assert sha(refs["runtime-payload"])=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert sha(refs["boot-payload"])=="650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb"
    windows=signature_windows(refs);results=[];summaries=[]
    for name,source in refs.items():
        chunks=[("complete",0,source),("head64",0,source[:64]),("tail64",len(source)-64,source[-64:]),("distinctive64",windows[name]["offset"],windows[name]["bytes"])]
        summaries.append({"name":name,"bytes":len(source),"sha256":sha(source),"tail64_unique_bytes":len(set(source[-64:])),"distinctive_window":{k:v for k,v in windows[name].items() if k!="bytes"},"distinctive64_sha256":sha(windows[name]["bytes"]),"distinctive64_unique_bytes":len(set(windows[name]["bytes"]))})
        for chunk,source_offset,raw in chunks:
            for transform,needle in(("identity",raw),("retained_vendor_fixed_XOR_model",bytes(x^0xb7 for x in raw))):
                rep={"raw":needle,"hex-lower-ascii":needle.hex().encode(),"hex-upper-ascii":needle.hex().upper().encode(),"base64-standard-ascii":base64.b64encode(needle)}
                rep.update({k.replace("ascii","utf16le"):v.decode("ascii").encode("utf-16le") for k,v in list(rep.items()) if k!="raw"})
                for encoding,p in rep.items():
                    hits=offsets(b,p);rr=runs(hits,len(p));assert sum(x["matches"] for x in rr)==len(hits)
                    results.append({"source":name,"window":chunk,"source_offset":source_offset,"source_bytes":len(raw),"source_window_sha256":sha(raw),"source_window_unique_bytes":len(set(raw)),"low_entropy_uniform_source":len(set(raw))==1,"transform":transform,"representation":encoding,"pattern_bytes":len(p),"pattern_sha256":sha(p),"matches":len(hits),"match_runs":rr,"complete_exact_pattern_comparison":True,"firmware_identity_proved_by_partial_match":False})
    assert len(results)==224
    full=[x for x in results if x["window"]=="complete"];distinct=[x for x in results if x["window"]=="distinctive64"]
    return {"references":summaries,"searches":results,"search_count":len(results),"full_file_search_range":[0,len(b)],"complete_reference_matches":sum(x["matches"] for x in full),"distinctive64_matches":sum(x["matches"] for x in distinct),"uniform_tail_warning":"All tail64 matches are low-entropy candidate runs, never identity evidence.","representation_limits":["Only explicitly listed exact representations: no arbitrary whitespace folding, chunk framing, byte permutation or compression/encryption proof.","Base64 tests describe exact standalone standard encodings; arbitrary enclosing alignment/line wraps may prevent exact hits.","XOR model is taken from retained static report; no device-specific seed/key value was read or used.","No match is not proof that no firmware/ROM exists in unparsed/custom representations."]}

def static_content(pe,iat):
    b=pe.b
    wanted=[("vendor_project","FeiFanKeJi"),("server_base","http://www.iffrc.com/ffkj/user/"),("COM_HTTP","Microsoft.XMLHTTP"),("method","POST"),("header_name","Content-Type"),("content_type","application/x-www-form-urlencoded;charset=utf-8"),("firmware_action","action=GetFirmware&f_UID="),("firmware_ID_field","&f_FirmwareID="),("version_action","action=GetVerInfo&f_UID="),("notice_action","action=GetUpdateNotice&f_UID="),("fulfil_action","action=GetFulfilCheckValue&f_UID="),("client_version_field","&ver="),("HTTP_Open","Open"),("HTTP_set_header","setRequestHeader"),("HTTP_send","send"),("HTTP_ready_state","ReadyState"),("HTTP_response_text","responseText"),("HTTP_response_body","responseBody")]
    strings=[]
    for label,s in wanted:
        for enc in("ascii","utf-16le"):
            pattern=s.encode(enc);hits=offsets(b,pattern)
            if hits:strings.append({"label":label,"program_literal":s,"encoding":enc,"byte_offsets":hits,"constant_only_no_values_or_requests_used":True})
    model=[]
    for token in("TSL9","TSL6","CH32V208","CH32","CH573","CH582","STM32","WCH","BOOT","ROM","非凡科技","司令官"):
        for enc in("utf-8","utf-16le"):
            hits=offsets(b,token.encode(enc))
            model.append({"literal":token,"encoding":enc,"matches":len(hits),"byte_offsets":hits,"physical_identity_proved":False})
    entry=pe.rva(pe.entry,10);data=pe.get(entry,10);assert data[0]==0x68 and data[5]==0xe8
    vb=struct.unpack_from("<I",data,1)[0];callee=pe.base+pe.entry+10+struct.unpack_from("<i",data,6)[0]
    vb_off=pe.rva(vb-pe.base,4);assert pe.get(vb_off,4)==b"VB5!"
    thunk_off=pe.rva(callee-pe.base,6);thunk=pe.get(thunk_off,6);assert thunk[:2]==b"\xff\x25";iv=struct.unpack_from("<I",thunk,2)[0];assert iv in iat
    site=0x415ab1;off=pe.rva(site-pe.base,5);code=pe.get(off,5);assert code[0]==0xe8
    target=site+5+struct.unpack_from("<i",code,1)[0];assert target==0x41a110
    assert pe.get(pe.rva(0x41a110-pe.base,3),3)==b"\x55\x8b\xec"
    assert pe.get(pe.rva(0x415340-pe.base,3),3)==b"\x55\x8b\xec"
    xrefs=[]
    for field_va,text in((0x4159cd,"action=GetFirmware&f_UID="),(0x4159e8,"&f_FirmwareID="),(0x41a211,"http://www.iffrc.com/ffkj/user/"),(0x41a17b,"Microsoft.XMLHTTP"),(0x41a205,"POST")):
        q=pe.rva(field_va-pe.base,4);ptr=pe.u32(q)
        if pe.get(q-1,1)==b"\x68":instruction=field_va-1;opcode="PUSH imm32"
        else:
            assert pe.get(q-3,2)==b"\xc7\x45" # MOV [EBP+disp8],imm32
            instruction=field_va-3;opcode="MOV [EBP+signed-disp8],imm32"
        target_off=pe.rva(ptr-pe.base,len(text)*2);assert pe.get(target_off,len(text)*2)==text.encode("utf-16le")
        xrefs.append({"instruction_VA":instruction,"opcode":opcode,"pointer_field_VA":field_va,"pointer_target_VA":ptr,"string_file_offset":target_off,"program_literal":text})
    assert pe.get(pe.rva(0x4185bf-pe.base,4),4)==b"\x66\x83\xf1\x48" # XOR CX,48h
    assert pe.get(pe.rva(0x4185d6-pe.base,2),2)==b"\xf6\xd2" # NOT DL
    for n in range(256):assert(~(n^0x48))&255==n^0xb7
    selected=load(V/"selected-strings.json");assert isinstance(selected,list)
    checked=0
    for s in selected:
        if s["value"] not in {x[1] for x in wanted}:continue
        codec={"utf16le":"utf-16le"}.get(s["encoding"],s["encoding"])
        raw=s["value"].encode(codec);assert b[s["offset"]:s["offset"]+len(raw)]==raw;checked+=1
    read(V/"source-findings.md");read(V/"native-pointer-references.json");read(V/"rea-pe-resource-evidence.json")
    # Unparsed-format indicators are merely candidate signatures, not containers.
    candidates=[]
    for name,sig in(("ZIP-local",b"PK\x03\x04"),("ZIP-end",b"PK\x05\x06"),("gzip",b"\x1f\x8b\x08"),("7z",b"7z\xbc\xaf\x27\x1c"),("RAR",b"Rar!\x1a\x07"),("CAB",b"MSCF")):
        hits=offsets(b,sig);candidates.append({"signature":name,"matches":len(hits),"byte_offsets":hits,"container_validated":False})
    ascii_count=sum(1 for _ in re.finditer(rb"[\x20-\x7e]{4,}",b));wide_count=sum(1 for _ in re.finditer(rb"(?:[\x20-\x7e]\x00){4,}",b))
    return {"strings":strings,"hardware_model_literal_searches":model,"ASCII_printable_runs_min4":ascii_count,"UTF16LE_ASCII_runs_min4":wide_count,"strings_not_whole_program_data_decode":True,
      "native_entry":{"entry_VA":pe.base+pe.entry,"entry_file_offset":entry,"push_metadata_VA":vb,"VB5_marker_file_offset":vb_off,"call_target_VA":callee,"thunk_IAT":iat[iv]},
      "firmware_download_call":{"PC":site,"file_offset":off,"opcode":"E8 rel32","signed_displacement":struct.unpack_from("<i",code,1)[0],"target":target,"candidate_download_entry":0x415340,"prologue_is_not_function_boundary_proof":True},"pointer_operands_verified":xrefs,
      "fixed_transform_evidence":{"source_report":"vendor-updater/source-findings.md lines114..130","independent_code_sites":[{"VA":0x4185bf,"operation":"XOR CX,48h"},{"VA":0x4185d6,"operation":"NOT DL"}],"algebra_cases":256,"full_native_dataflow_reproved_this_round":False,"device_specific_seed_or_key_used":False},
      "selected_existing_string_records_rechecked":checked,"unvalidated_container_signature_candidates":candidates,
      "mechanism_limit":"Static code/literals support an HTTP text-download path via dynamic XMLHTTP. No request was sent; server responses, selected FirmwareID/model, actual firmware bytes, full protocol/control flow and hardware ROM identity remain unknown."}

def check(persist=True):
    if persist:assert not(HERE/"final-audit.json").exists()
    GUARDS.clear();b=read(EXE);assert len(b)==360448 and sha(b)=="b20ecb9524db1414b9ad2834c3b1df44a9dcfda6150b69662718a7215b3662f4"
    artifact=load(V/"artifact.json");assert artifact["sha256"].lower()==sha(b) and artifact["bytes"]==len(b) and artifact["executed"] is False
    oldpe=load(V/"pe-format.json");assert oldpe["executed"] is False
    pe=PE(b);imports,iat=pe.imports();resources=pe.resources()
    assert pe.machine==0x14c and len(pe.sections)==3 and pe.directories[14]["bytes"]==0
    end=max(s["raw_end"] for s in pe.sections);assert end==len(b)
    assert sorted((r["type_id"],r["file_offset"],r["bytes"]) for r in resources["leaves"])==[(3,353172,3240),(14,353152,20),(16,352496,656)]
    version=version_info(pe,next(x for x in resources["leaves"] if x["type_id"]==16))
    content=static_content(pe,iat);patterns=fingerprints(b);read(R/"SCOPE.md",True)
    touching=[]
    for lo,hi in sorted(pe.touched):
        if touching and lo<=touching[-1][1]:touching[-1][1]=max(hi,touching[-1][1])
        else:touching.append([lo,hi])
    result={"schema":"R82-independent-updater-content-draft","passed":True,"review_status":"draft for parent review; not final-sealed","findings":[],"target_ready":False,
      "source":{"file":str(EXE.resolve()),"bytes":len(b),"sha256":sha(b)},"PE":{"signature_offset":pe.pe,"machine":pe.machine,"optional_magic":pe.magic,"entry_RVA":pe.entry,"image_base":pe.base,"headers_bytes":pe.header_size,"size_image":pe.size_image,"subsystem":pe.subsystem,"section_alignment":pe.section_alignment,"file_alignment":pe.file_alignment,"sections":pe.sections,"directories":pe.directories,"overlay":{"start":end,"bytes":len(b)-end},"imports":imports,"resources":resources,"version":version},
      "fingerprint_search":patterns,"static_content":content,"coverage":{"entire_EXE_bytes_read_hashed_and_exact_pattern_searched":len(b),"file_half_open":[0,len(b)],"PE_or_selected_instruction_field_read_intervals":touching,"PE_or_selected_instruction_field_read_union_bytes":sum(hi-lo for lo,hi in touching),"unparsed_semantics":["Most native x86 control/data flow is not reconstructed in this round.","VB6 object/form/project blobs and arbitrary .text/.data constants are not completely semantically decoded.","Resource directory/leaf ranges and standard VERSION metadata are parsed; icon pixel content is hashed, not a firmware decoder.","Unrecognized compression/encryption/custom containers and line-wrapped or differently framed encodings remain unknown; absence of literal fingerprints is not a global absence proof."]},
      "privacy":{"payload_or_identifier_bytes_printed":False,"credential_values_recorded":False,"only_static_program_field_names_and_public_version_values_retained":True},"checker_corrections":[{"initial_exit":1,"failure":"artifact SHA string compared case-sensitively to lowercase digest","actual_metadata":"uppercase hexadecimal of the same SHA256","correction":"Normalize metadata hexadecimal case only; fixed independently computed EXE SHA/size assertions unchanged","source_artifact_modified":False},{"exit":1,"failure":"VERSION type1 value lengths as UTF16 character counts overrun string nodes","correction":"Record exact length-unit ambiguity; require even declared byte count to fit own node before bounded UTF16 decode; do not claim standard consumer semantics or print paths","source_artifact_modified":False},{"exit":1,"failure":"LookupError for retained metadata encoding label utf16le","correction":"Map that metadata label to Python codec utf-16le; original offsets and exact-byte equality unchanged","source_artifact_modified":False}],"exe_executed":False,"network_API_hardware_emulation":False,"product_or_source_modified":False,"input_guards":sorted(GUARDS.values(),key=lambda x:x["path"])}
    if persist:
        write("evidence.json",result)
        print(json.dumps({"passed":True,"draft":True,"PE_bytes":len(b),"resources":len(resources["leaves"]),"overlay_bytes":0,"fingerprint_searches":patterns["search_count"],"complete_matches":patterns["complete_reference_matches"],"distinctive64_matches":patterns["distinctive64_matches"],"full_file_covered":True,"target_ready":False}))
    return result

def guards(j):
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes();b=b[:x["bytes"]] if x.get("prefix_only") else b
        assert len(b)==x["bytes"] and sha(b)==x["sha256"],x["path"]
def seal():
    assert not(HERE/"final-audit.json").exists();e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));assert e["passed"];guards(e)
    members=[]
    for n in("README.md","audit.py","evidence.json"):
        b=(HERE/n).read_bytes();members.append({"path":n,"bytes":len(b),"sha256":sha(b)})
    write("final-audit.json",{"schema":"R82-independent-updater-content-seal","passed":True,"sealed":True,"findings":[],"target_ready":False,"phase":"R82 original-carrier read-only analysis; no product behavior change","evidence_status":"Successful draft-named producer retained unchanged; parent reviewed method/results; this receipt seals the analysis","actual_checker_exit":0,"readonly_replay_mode":"Recompute PE, strings and 224 patterns in memory; byte-exact compare evidence, then verify; optional original --workspace for relocated package","members":members,"input_guards":e["input_guards"],"non_build_files_including_this_receipt":4,"stop_after_seal":True})
    verify()
def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"));guards(j)
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","evidence.json","final-audit.json"]
    b=(HERE/"final-audit.json").read_bytes();print(json.dumps({"passed":True,"files":4,"final_audit_bytes":len(b),"sha256":sha(b),"target_ready":False}))
def replay():
    expected=(HERE/"evidence.json").read_bytes();record=json.loads(expected.decode("utf-8"))
    REPLAY_PREFIXES.clear();REPLAY_PREFIXES.update({x["path"]:x["bytes"] for x in record["input_guards"] if x.get("prefix_only")})
    fresh=check(False);text=json.dumps(fresh,ensure_ascii=False,indent=2)+"\n"
    # Preserve the evidence producer's newline bytes when replaying elsewhere.
    actual=text.replace("\n","\r\n").encode("utf-8") if b"\r\n"in expected else text.encode("utf-8")
    assert actual==expected,"Read-only replay differs from retained evidence bytes"
    verify()
    print(json.dumps({"passed":True,"readonly_replay":True,"recomputed_pattern_searches":224,"evidence_bytes":len(expected),"evidence_sha256":sha(expected),"byte_exact":True,"files_written":0,"target_ready":False}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["check","seal","verify","replay"]);p.add_argument("--workspace",help="Original workspace root containing apk-analysis; also accepts its tsl9-function-hardware directory");a=p.parse_args()
    if a.workspace:
        root=Path(a.workspace).resolve();assert root.is_absolute()
        A=root/"apk-analysis" if(root/"apk-analysis").is_dir() else root.parent if root.name=="tsl9-function-hardware" else root
        W=A/"tsl9-function-hardware";R=W/"eighty-second-round";V=A/"vendor-updater";EXE=V/"ffkjFirmwareUpdate-v3.0.exe"
        assert EXE.is_file(),"--workspace must locate the original admitted inputs"
    {"check":check,"seal":seal,"verify":verify,"replay":replay}[a.action]()
