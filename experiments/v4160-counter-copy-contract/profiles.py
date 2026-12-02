"""Local candidate copy bodies and independently checked mapping operands."""
import hashlib
from pathlib import Path
from oracle import need,sx
ROOT=Path(__file__).resolve().parents[2]
COPY_PC=0x20000332
COPY_SHA='558a82658cb54901945d4c2884f2e87e763f64d57c0cafa831307beb44ae0c36'
SPECS={
    'v131':('carrier-dec2023','0006EA66',191078,'133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22',0x6de30,0x402b0),
    'v140':('carrier','0006EC56',191574,'b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941',0x6e020,0x402f0)}
def load():
    result={}
    for name,(directory,end,size,digest,pc,expected_source) in SPECS.items():
        path=ROOT/'analysis/wch-resident-candidate-2026-10-21'/directory/('REFERENCE-CANDIDATE-ONLY-00040000-'+end+'.bin')
        raw=path.read_bytes();need(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,'candidate identity '+name)
        def word(p):return int.from_bytes(raw[p-0x40000:p-0x40000+4],'little')
        def lui_addi(u_pc,a_pc,reg):
            u,a=word(u_pc),word(a_pc)
            need(u&127==0x37 and u>>7&31==reg and a&0x707f==0x13 and a>>7&31==reg and a>>15&31==reg,'copy mapping operand')
            return ((u&0xfffff000)+sx(a>>20,12))&0xffffffff
        last=lui_addi(pc,pc+14,12);destination=lui_addi(pc+4,pc+18,11);source=lui_addi(pc+8,pc+22,10)
        target=word(0x4004c)&~1
        need((source,destination,target)==(expected_source,0x20000040,COPY_PC) and target+58<=last,'first-copy body mapping')
        address=source+target-destination;body=raw[address-0x40000:address-0x40000+58]
        need(len(body)==58 and hashlib.sha256(body).hexdigest()==COPY_SHA,'copy body identity')
        result[name]=dict(raw=raw,body=body,receipt=dict(candidate_sha256=digest,copy_body_sha256=COPY_SHA,
            slot='0x4004c',target=hex(target),load_image_source=hex(source),mapping_destination=hex(destination),
            mapping_last_word_address=hex(last),copy_body_source=hex(address),startup_copy_executed=False,installed_identity_proved=False))
    need(result['v131']['body']==result['v140']['body'],'same copy body in both reference versions')
    return result
