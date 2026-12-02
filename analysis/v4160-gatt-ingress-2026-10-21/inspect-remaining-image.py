"""Measure actual original-image storage coverage; never infer function semantics."""
from pathlib import Path
import argparse,hashlib,json,runpy
W=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def analyze():
    assert sha(RECEIPT)=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
    r=json.loads(RECEIPT.read_bytes());assert r['passed']
    fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes()
    assert sha(fw)==r['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    ELF=runpy.run_path(str(ROOT/'verify.py'))['ELF'];used=bytearray(len(raw));alloc=r['allocations'];members=[]
    for mode in ('c','cpp'):
        p=RECEIPT.parent/mode/'ADDRESS-WITNESS-ONLY.elf';assert sha(p)==r['modes'][mode]['numeric_witness_sha256'];elf=ELF(p)
        for n,s in alloc.items():
            if s['kind']=='RAM':continue
            a=s['originalVA']-0x8000;z=a+s['bytes'];section=elf.byname[n]
            assert 0<=a<z<=len(raw) and section['address']==s['originalVA'] and section['data']==raw[a:z],n
            if mode=='c':
                assert not any(used[a:z]);used[a:z]=b'\x01'*(z-a);members.append(dict(section=n,start=s['originalVA'],bytes=s['bytes'],kind=s['kind']))
    gaps=[];i=0
    while i<len(raw):
        if used[i]:i+=1;continue
        a=i
        while i<len(raw) and not used[i]:i+=1
        b=raw[a:i];gaps.append(dict(start=0x8000+a,end_exclusive=0x8000+i,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),all_zero=not any(b),all_FF=all(x==255 for x in b)))
    spec=json.loads((ROOT/'evidence/gatt-ingress-integration.json').read_bytes());contracts=[]
    for name,va in sorted(spec['expected_undefined_symbols'].items()):
        hits=[x for x in members if x['start']<=va<x['start']+x['bytes']]
        contracts.append(dict(name=name,originalVA=va,inside_original_image=0x8000<=va<0x8000+len(raw),actual_storage_at_address=hits,canonical_contract_closed=False))
    return dict(schema='ID2966-actual-numeric-witness-image-coverage-v1',passed=True,source_receipt=str(RECEIPT),source_receipt_sha256=sha(RECEIPT),source_firmware_sha256=sha(fw),image_bytes=len(raw),covered_original_bytes=sum(used),uncovered_original_bytes=len(raw)-sum(used),gap_count=len(gaps),gaps=gaps,open_canonical_contracts=contracts,limits=['Counts are actual source-identical allocated storage, not recovered high-level functionality.','A gap is not proven padding, dead code, an object extent or safe to omit.','An opaque canonical may share a numeric address with captured private storage; this does not close its original contract.','Only this downloaded ID2966 image is measured; ROM, physical RAM/Flash, installed BOOT and hardware remain unproved.'],target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args();r=analyze();raw=(json.dumps(r,indent=2)+'\n').encode();target=HERE/'remaining-image-coverage.json'
    if args.check:assert target.read_bytes()==raw
    else:
        assert not target.exists()
        with target.open('xb') as f:f.write(raw)
    print(json.dumps(dict(passed=True,byte_exact=args.check,covered=r['covered_original_bytes'],uncovered=r['uncovered_original_bytes'],gaps=r['gap_count'],open_canonical=len(r['open_canonical_contracts']),sha256=sha(target))))
if __name__=='__main__':main()
