"""Classify actual current unresolved symbols without changing their binding."""
from pathlib import Path
import argparse, hashlib, json, runpy

HERE=Path(__file__).resolve().parent;W=HERE.parents[1]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())


def inspect():
    assert sha(RECEIPT)=='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'
    r=read(RECEIPT);spec=read(ROOT/'evidence/residual-callbacks-integration.json')
    ELF=runpy.run_path(str(ROOT/'verify.py'))['ELF']
    expected=spec['expected_undefined_symbols'];assert len(expected)==31
    rows=[];categories={};mode_pins={}
    represented_entries={0x901a,0xb0d0,0x11442,0x119c8,0x17476,0x174ee,0x1979a,0x197be,0x197f0,0x1995c}
    elves={}
    for mode in ('c','cpp'):
        m=r['modes'][mode];p=Path(m['integrated_object']);assert sha(p)==m['integrated_sha256']
        e=ELF(p);assert {s['name'] for s in e.symbols if s['name'] and s['index']==0}==set(expected)
        assert len(e.relocations)==8107 and len(r['allocations'])==640
        elves[mode]=e;mode_pins[mode]=dict(object_sha256=sha(p),actual_UND_count=31,strict_link_rejected=m['strict_rejected'])
    for name,address in sorted(expected.items(),key=lambda x:x[1]):
        if address==0x40000:category='external-resident-entry'
        elif address in represented_entries:category='represented-local-code-with-open-callback-contract'
        else:category='opaque-materialized-address-contract'
        categories[category]=categories.get(category,0)+1
        storage=[dict(section=n,offset=address-a['originalVA'],kind=a['kind'],carrier_bytes=a['bytes']) for n,a in r['allocations'].items() if a['originalVA']<=address<a['originalVA']+a['bytes']]
        assert len(storage)<=1
        if address in represented_entries:assert storage and storage[0]['kind']=='code'
        ref_modes={}
        for mode,e in elves.items():
            symbol=e.symbol[name];assert symbol['index']==0 and symbol['value']==0 and symbol['size']==0
            refs=[dict(section=x['section'],offset=x['offset'],type_number=x['type'],addend=x['addend'],original_reference_PC=r['allocations'][x['section']]['originalVA']+x['offset']) for x in e.relocations if x['target']==name]
            assert refs
            ref_modes[mode]=refs
        assert ref_modes['c']==ref_modes['cpp']
        rows.append(dict(name=name,originalVA=address,category=category,true_UND=True,numeric_storage_at_same_address=storage,
                         semantic_references=ref_modes['c'],provider_contract_closed=False,
                         same_address_storage_is_not_ABI_or_lifetime_proof=True))
    assert sorted(categories.values())==[1,10,20]
    return dict(schema='ID2966-current-canonical-obligation-ledger-v1',passed=True,receipt_sha256=sha(RECEIPT),
                firmware_sha256=r['firmware_sha256'],mode_pins=mode_pins,category_counts=categories,obligations=rows,
                canonical_contracts_closed=0,all31_are_missing_function_bodies=False,
                target_executed=False,network=False,hardware=False,OTA_ready=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    result=inspect();data=(json.dumps(result,indent=2)+'\n').encode();out=HERE/'canonical-obligations.json'
    if a.check:assert out.read_bytes()==data
    else:
        with out.open('xb') as f:f.write(data)
    print(json.dumps(dict(passed=True,path=str(out),sha256=sha(out),categories=result['category_counts'],check=a.check)))


if __name__=='__main__':main()
