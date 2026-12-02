"""Offline, bounded source/operand audit. Never executes firmware or builds packets."""
import argparse, hashlib, json, re, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
BOOT = W/'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
BASE = 0x1000
def sha(b): return hashlib.sha256(b).hexdigest()
def meta(p):
    b=p.read_bytes(); return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def sx(n,b): return n-(1<<b) if n&(1<<(b-1)) else n
def word(b,p,n=4): return int.from_bytes(b[p-BASE:p-BASE+n],'little')
def imm(b,p):
    x=word(b,p); assert x&127==0x13; return sx(x>>20,12)
def cli(b,p):
    x=word(b,p,2); assert x&0xe003==0x4001; return sx(((x>>12)&1)*32+((x>>2)&31),6)
def clui(b,p):
    x=word(b,p,2); assert x&0xe003==0x6001; return sx(((x>>12)&1)*32+((x>>2)&31),6)<<12
def branch(b,p):
    x=word(b,p); assert x&127==0x63
    d=((x>>31)<<12)|(((x>>7)&1)<<11)|(((x>>25)&63)<<5)|(((x>>8)&15)<<1)
    return {'funct3':(x>>12)&7,'rs1':(x>>15)&31,'rs2':(x>>20)&31,'target':p+sx(d,13)}
def gates(b):
    # Operand gates, independent of r2 opcode text and the whole-file hash.
    x=word(b,0x25f4); assert x&127==3 and (x>>12)&7==4 and (x>>15)&31==15 and (x>>7)&31==15 and x>>20==0
    assert imm(b,0x25f8)==0x6f
    assert branch(b,0x25fc)=={'funct3':0,'rs1':14,'rs2':15,'target':0x260a}
    assert cli(b,0x256a)==1
    assert branch(b,0x256c)['target']==0x2596 and branch(b,0x256c)['funct3']==1
    assert cli(b,0x25ec)==2 and branch(b,0x25ee)['target']==0x2600
    assert word(b,0x20e2,2)==0x6321 and word(b,0x20e4,2)==0x8302
    assert (word(b,0x213a)&0xfffff000)+imm(b,0x2140)==0x08077b00
    assert cli(b,0x2134)==8 and cli(b,0x218e)==5
    assert imm(b,0x2208)==1026 and branch(b,0x220c)['funct3']==1
    assert imm(b,0x223c)==-256 and branch(b,0x2240)['funct3']==6
    assert imm(b,0x3068)==256 and word(b,0x304c)&127==0x13 and (word(b,0x304c)>>12)&7==7 and imm(b,0x304c)==-256
    assert word(b,0x22f2,2)==0x4509 # a0=2; next call result not tested before restoring response
    assert word(b,0x22f6,2)==0x4622 and word(b,0x22f8,2)==0x46b2
    return True

RANGES=[(0x1000,4),(0x1a52,18),(0x1c26,36),(0x1c82,66),(0x1ff6,24),
 (0x20e2,68),(0x2126,152),(0x21be,414),(0x235c,38),(0x24a8,102),
 (0x2542,216),(0x261a,948),(0x2ad0,142),(0x2bd8,138),(0x3044,100),(0x1720,290)]

def run():
    b=BOOT.read_bytes(); assert len(b)==12288 and sha(b)=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
    archive=W/'exports/TSL-firmware-options-22-BINs-2026-10-20'
    cat=json.loads((archive/'catalog.json').read_text(encoding='utf-8'))
    identities=[]
    for row in cat['images']:
        if row['FirmwareID'] not in (2349,2492,2580,2815): continue
        f=next(v for k,v in row['files'].items() if k.endswith('-decoded.bin'))
        p=archive/f['path']; m=meta(p); assert m['bytes']==f['bytes']==12288 and m['sha256']==f['sha256']
        identities.append({'FirmwareID':row['FirmwareID'],**m,'saved_API_identical':p.read_bytes()==b})
    assert len(identities)==4 and [r['FirmwareID'] for r in identities if r['saved_API_identical']]==[2580]
    txtproof=[]
    for name,base,p in [('boot-frame-parser.txt',BASE,BOOT),('boot-ota-dispatch.txt',BASE,BOOT),('boot-secondary-ota-dispatch.txt',BASE,BOOT),('runtime-ota-dispatch.txt',0x8000,W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin')]:
        t=W/'apk-analysis/tsl9-reconstruction-analysis'/name; raw=p.read_bytes(); count=0
        for line in t.read_text(encoding='utf-8').splitlines():
            q=re.match(r'^([0-9a-fA-F]{8})\s+([0-9a-fA-F]+)\s',line)
            if not q: continue
            pc=int(q[1],16); rb=bytes.fromhex(q[2]); assert raw[pc-base:pc-base+len(rb)]==rb; count+=1
        assert count>0; txtproof.append({**meta(t),'verified_instruction_rows':count,'model_base':base,'image':meta(p)})
    rows={}; ranges=[]
    for pc,n in RANGES:
        out=subprocess.run([str(R2),'-n','-q','-a','riscv','-b32','-m0x1000','-c',f'pDj {n} @ {pc:#x}','-c','q',str(BOOT)],capture_output=True,text=True,check=True,timeout=40)
        rr=json.loads(out.stdout); end=pc
        for r in rr:
            a=r['addr']; rb=bytes.fromhex(r['bytes']); assert a==end and a+len(rb)<=pc+n and b[a-BASE:a-BASE+len(rb)]==rb
            assert r['size']==len(rb) and r['opcode']!='invalid',(hex(pc),hex(a),r); end+=len(rb)
            rows[a]={k:r[k] for k in ('addr','size','bytes','opcode','jump','fail') if k in r}
        assert end==pc+n
        ranges.append({'originalVA':pc,'bytes':n,'sha256':sha(b[pc-BASE:pc-BASE+n]),'instruction_count':len(rr)})
    gates(b)
    # Actual byte-field mutants each enter the same operand gate (not a source-hash gate).
    mutants=[]
    changes=[('header_compare_7f',0x25f8,word(b,0x25f8)^0x1000000,4),
      ('header_load_word',0x25f4,word(b,0x25f4)^0x6000,4),('jump_9000',0x20e2,0x6325,2),
      ('metadata_wrong_page',0x2140,word(b,0x2140)^0x100000,4),('selector_not_two',0x25ec,word(b,0x25ec,2)^4,2),
      ('W_wrong_length',0x2208,word(b,0x2208)^0x100000,4),('W_signed_bound',0x2240,word(b,0x2240)^0x2000,4),
      ('retry_four',0x218e,word(b,0x218e,2)^4,2),('program_128',0x3068,word(b,0x3068)^0x18000000,4)]
    for name,pc,v,n in changes:
        m=bytearray(b); m[pc-BASE:pc-BASE+n]=v.to_bytes(n,'little')
        try: gates(m)
        except AssertionError: mutants.append({'case':name,'PC':pc,'rejected':True,'gate':'decoded raw operands'})
        else: raise AssertionError(name+' incorrectly accepted')
    pagebase=((word(b,0x222a)&0xfffff000)+imm(b,0x222e))<<10 & 0xffffffff
    limit=clui(b,0x2238)+imm(b,0x223c)
    bias=word(b,0x2218)&0xfffff000
    accepted=[p for p in range(65536) if ((((pagebase+(p<<10))&0xffffffff)+bias)&0xffffffff)<=limit]
    assert accepted==list(range(96)) and pagebase==0x08008000 and limit==0x17f00
    table=[]
    for i in range(19):
        d=struct.unpack_from('<i',b,0x3e18-BASE+i*4)[0]
        table.append({'index':i,'command':i+69,'signed_delta':d,'target':0x3e18+d})
    targets={e['command']:e['target'] for e in table}
    assert {c:targets[c] for c in (69,73,82,83,85,87)}=={69:0x28a2,73:0x27b4,82:0x28d4,83:0x2846,85:0x283c,87:0x28ea}
    current=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    assert len(current.read_bytes())==76800 and sha(current.read_bytes())=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    return {'schema':'TSL9-BOOT-image-acceptance-bounded-static-v1','passed':True,
      'checker_policy':'No target execution, packet construction, credentials, network, or hardware. r2 static decode and host integer/operand checks only.',
      'sources':{'BOOT':meta(BOOT),'catalog':meta(archive/'catalog.json'),'current_runtime':meta(current),
        'variant_review':meta(W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/boot-variants/review.json')},
      'BOOT_options':identities,'prior_disassembly_raw_verification':txtproof,'source_ranges':ranges,
      'source_instruction_rows':list(sorted(rows.values(),key=lambda r:r['addr'])),
      'raw_operand_mutants':mutants,'page_formula':{'model_alias_base':pagebase,'page_bytes':1024,'unsigned_start_limit':limit,
        'exhaustive_uint16_indices':65536,'accepted_indices':[0,95],'write_range':[0x08008000,0x08020000],'current_runtime_pages':75,'physical_map_proved':False},
      'secondary_relative_dispatch':{'base':0x3e18,'entries':table,'R_is_reset_event_not_readpage':True},
      'metadata':{'address':0x08077b00,'read_request_bytes':8,'selector_byte_offset':4,'marker_byte_offset':0,'marker_value':16,
        'program_bytes':256,'frame_bytes':272,'local_explicit_copy_bytes':8,'remaining_program_buffer_locally_initialized':False,
        'selector_retry_count':5,'S_ignores_selector_helper_return':True,'persistence_proved':False},
      'acceptance':{'startup_selector_1':{'request_event':2,'nominal_delay':16000,'skips_APP_byte_guard':True},
        'startup_selector_2':'stay BOOT path','other_selector':{'load_PC':0x25f4,'load_width':1,'APP_address':0x8000,'expected_byte':111,'branch_PC':0x25fc,'nominal_delay':320},
        'event2':{'call_PC':0x24f6,'helper':0x20e2,'unconditional_JR_target':0x8000},
        'E':{'active_gate':True,'length_gate_in_case':False,'callback_schedule':[[0x192c,200],[0x20e2,400]],'selector1_update_in_case':False,'whole_image_validation_in_case':False},
        'whole_image_length_hash_signature_partition_header_not_found_in_audited_paths':True,'global_absence_proved':False},
      'command_contracts':{
        'S_GATT':'mode1 and uint8(n-1)==14 plus identity match; cancel startup; active=1; request selector2 ignoring result; echo original payload/n. Not strict n15.',
        'U_GATT':'clear active first; uint8(n-1)==14 and identity match; status response; does not start write session.',
        'W_GATT':'active; n1026; BE16 page0..95; possibly overlapping aligned copy1024; four program256; word readback; no page bitmap/whole-image check in bounded case.',
        'E_GATT':'active; schedule disconnect then direct jump8000, clear active. No case length/header/full-image/hash gate.',
        'R_GATT':'not routed by audited generic2AD0; no page-read branch established.',
        'W_secondary':'session2; same page range; frame ceiling1026 but no explicit W n1026 gate; fixed1024 decode/program/readback may consume stale/cleared buffer bytes for incomplete payload.',
        'E_secondary':'session2 plus two-byte symbolic key/XOR accumulator relation; session3; ACK then event2 nominal48. Not a cryptographic image hash/coverage proof.',
        'S_secondary':'session1 plus symbolic key check; session2; selector2 request; ACK. Distinct from GATT S.',
        'U_secondary':'relative table default target283C; no U unlock case established.',
        'R_secondary':'ACK then event4 nominal48; 2506 calls1FF6 CSR800 clear0x88/storeBEEF0080 toE000E048/selfloop; candidate reset semantics, no readpage.'},
      'frame_contract':{'sync':[85,127],'payload_length_order':'BE16','checksum':'uint8(command+length_high+length_low+payload bytes), excludes sync/checksum','frame_overhead':6,'GATT_ceiling':1040,'secondary_ceiling':1026,'W_canonical_frame_bytes':1032,'UID_values_not_read_or_reported':True},
      'limitations':['Applies startup/metadata conclusions only to saved API BOOT=ID2580, not all catalog options.',
        'Empty W helper request does not establish APK rejection: original APK normalizes empty payload to [0]; existing ACK shape evidence is reused without a new compatibility claim.',
        'Root0000..1000, metadata flash contents, resident40000 and physical flash aliases/capacity/IRQ/timer/Flash/TX behavior absent or unproved.',
        'No resident/backend execution, installed BOOT identity, SKU compatibility, update completion or OTA-ready claim.',
        'Numeric fit of current75 pages does not prove accepted/safe executable image. No firstword/SP/entry/hash/fullimage validation established by these bounded paths.',
        'Old runtime-ota-dispatch belongs to SHA32639d..., not ID2966; source rows verified but no V4.1.60 address mapping inferred.']}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    result=run(); data=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    p=HERE/'review.json'
    if a.check:
        assert p.read_bytes()==data,'report changed'
        seal=json.loads((HERE/'seal.json').read_text(encoding='utf-8'))
        for r in seal['members']:
            bb=(HERE/r['path']).read_bytes(); assert len(bb)==r['bytes'] and sha(bb)==r['sha256']
        assert seal['passed']
    else:
        assert not p.exists(),'sealed report must not be overwritten'; p.write_bytes(data)
    print(json.dumps({'passed':True,'readonly':a.check,'r2_source_rows':len(result['source_instruction_rows']),'operand_mutants_rejected':len(result['raw_operand_mutants']),'BOOT_API_catalog_ID':2580}))
if __name__=='__main__': main()
