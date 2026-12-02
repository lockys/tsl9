"""Independent data-only verification of a completed normal-client download."""
from pathlib import Path
import argparse, json, hashlib

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def main(directory,previous):
    directory,previous=Path(directory).resolve(),Path(previous).resolve()
    output=directory/'verification.json'
    assert not output.exists(), 'Preserve previous verification'
    receipt=read(directory/'receipt.json')
    assert receipt['status']=='downloaded_and_verified'
    assert len(receipt['requests'])<=6 and all(r['http_status']==200 for r in receipt['requests'])
    assert [r['function'] for r in receipt['requests']][0]=='getinfo'
    assert set(r['function'] for r in receipt['requests'])=={'getinfo','update'}
    assert receipt['isAdmin']==0 and receipt['isWeChat']==0 and receipt['appVer']==5 and receipt['moveid']==0
    assert not receipt['identity_retained'] and not receipt['auth_reset_updateok_called']
    transport=bytearray();payload=bytearray();pages=0;records=[];schema=None
    for p in sorted(directory.glob('runtime-response-*.json')):
        reply=read(p)
        assert set(reply)<=set(['success','PageCount','BytesCount','PackSize','hex','CheckCode','PageSize'])
        assert reply['success'] is True
        numeric=(reply['PageCount'],reply['BytesCount'],reply['PackSize'])
        if schema is None:schema=numeric
        assert numeric==schema
        assert len(reply['hex'])==len(reply['CheckCode'])
        start=pages
        for h,c in zip(reply['hex'],reply['CheckCode']):
            data=bytes.fromhex(h)
            assert len(data)==schema[2] and data[0]*256+data[1]==pages
            assert sum(data)%65536==c
            transport.extend(data);payload.extend(data[2:]);pages+=1
        records.append(dict(file=p.name,sha256=sha(p),start_page=start,pages=pages-start))
    assert pages==schema[0] and len(transport)==schema[1] and len(payload)==pages*(schema[2]-2)
    assert bytes(transport)==(directory/'TSL9-runtime-api-transport.bin').read_bytes()
    assert bytes(payload)==(directory/'TSL9-runtime-api-payload.bin').read_bytes()
    assert hashlib.sha256(payload).hexdigest()==receipt['payload_sha256']
    assert hashlib.sha256(transport).hexdigest()==receipt['transport_sha256']
    info=read(directory/'getinfo-summary.json')
    assert set(info)<=set(['name','hw_ver','bt_ver','fw_ver','bt_ver_new','fw_ver_new','state'])
    assert info['hw_ver']==19 and info['fw_ver_new']==0x4100
    same=bytes(payload)==previous.read_bytes()
    assert same==receipt['identical_to_previous_Runtime']
    report=dict(schema='TSL9-live-download-independent-data-audit-v1',passed=True,
        directory=str(directory),requests=len(receipt['requests']),all_http_200=True,
        responses=records,page_count=pages,transport_bytes=len(transport),payload_bytes=len(payload),
        payload_sha256=hashlib.sha256(payload).hexdigest(),transport_sha256=hashlib.sha256(transport).hexdigest(),
        same_as_previous_Runtime=same,offered_Runtime_raw=info['fw_ver_new'],offered_Runtime='V4.1.00',
        registered_Runtime='V4.1.60',version_source='getinfo fields; update data has no version field',
        requested_historical_version=False,other_version_BIN_obtained=False,
        response_files_exclude_identity_and_auth_fields=True,
        receipt_sha256=sha(directory/'receipt.json'),getinfo_sha256=sha(directory/'getinfo-summary.json'),
        target_ready=False,ota_verified=False,hardware=False,firmware_executed=False)
    output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,page_count=pages,requests=len(receipt['requests']),
                         payload_bytes=len(payload),sha256=report['payload_sha256'],
                         same_as_previous_Runtime=same,output=str(output))))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',required=True);p.add_argument('--previous',required=True)
    a=p.parse_args();main(a.directory,a.previous)
