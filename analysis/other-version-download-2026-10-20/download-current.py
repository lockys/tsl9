"""Bounded normal-permission download for the user's screenshot device.

Identity enters via stdin only, is posted only to the authorized HTTPS endpoint,
and is never printed or retained. No historical-version guessing, alternate IDs,
admin changes, auth/reset/updateok, hardware or firmware execution.
"""
from pathlib import Path
import sys, json, re, urllib.request, urllib.parse, urllib.error, hashlib, time, uuid, ctypes
from ctypes import wintypes
from datetime import datetime, timezone

ENDPOINT = 'https://www.iffrc.com/ffkj/user/ble.php'
OUTPUT = Path(__file__).resolve().parent/'live-normal-client'/('attempt-'+uuid.uuid4().hex)
# Explicit retained input also works when this script is archived in re-tsl9.
OLD = Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin')
MAX_REQUESTS, MAX_RESPONSE_BYTES = 6, 2_000_000

def sha(data):
    return hashlib.sha256(data).hexdigest()

def version(value):
    if type(value) is not int or not 0 <= value <= 65535:
        return None
    return f'V{value>>12:x}.{(value>>8)&15:x}.{value&255:02x}'

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def private_identity_line():
    """Require a Windows console with input echo disabled before accepting data."""
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetStdHandle.argtypes=[wintypes.DWORD];kernel.GetStdHandle.restype=wintypes.HANDLE
    kernel.GetConsoleMode.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.GetConsoleMode.restype=wintypes.BOOL
    kernel.SetConsoleMode.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.SetConsoleMode.restype=wintypes.BOOL
    handle=kernel.GetStdHandle(wintypes.DWORD(-10).value);mode=wintypes.DWORD()
    if not kernel.GetConsoleMode(handle,ctypes.byref(mode)):
        raise RuntimeError('interactive_console_required_no_request_sent')
    if not kernel.SetConsoleMode(handle,mode.value & ~4):
        raise RuntimeError('cannot_disable_identity_echo_no_request_sent')
    try:
        print('Private identity input ready; console echo disabled; no request sent yet.',flush=True)
        line=sys.stdin.readline()
    finally:
        kernel.SetConsoleMode(handle,mode.value)
    return line

def main():
    if OUTPUT.exists():
        raise RuntimeError('preserve_existing_download')
    OUTPUT.mkdir(parents=True)
    receipt = dict(schema='bounded-user-TSL9-normal-download-v1',
        observedUTC=datetime.now(timezone.utc).isoformat(),endpoint=ENDPOINT,
        identity_source='user screenshot and prior explicit use-own-device authorization',
        identity_retained=False,isAdmin=0,isWeChat=0,appVer=5,moveid=0,
        max_requests=MAX_REQUESTS,requests=[],network=True,hardware=False,
        firmware_executed=False,auth_reset_updateok_called=False,
        historical_version_parameters_added=False,status='started')
    def save():
        (OUTPUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        identity = json.loads(private_identity_line())
        if not (isinstance(identity,dict) and set(identity)=={'uid','vin'} and
                re.fullmatch('[0-9A-Fa-f]{24}',identity['uid']) and
                re.fullmatch('[A-HJ-NPR-Z0-9]{17}',identity['vin'])):
            raise RuntimeError('invalid_user_identity_shape')
        context = dict(id=identity.pop('uid'),vin=identity.pop('vin'),
                       isWeChat=0,isAdmin=0,appVer=5,moveid=0)
        opener = urllib.request.build_opener(NoRedirect)
        def request(fun,**extra):
            if len(receipt['requests']) >= MAX_REQUESTS:
                raise RuntimeError('request_budget_reached')
            if receipt['requests']:
                time.sleep(1)
            fields = dict(fun=fun,**context,**extra)
            entry = dict(function=fun,**extra)
            receipt['requests'].append(entry);save()
            req = urllib.request.Request(ENDPOINT,data=urllib.parse.urlencode(fields).encode(),
                headers={'Content-Type':'application/x-www-form-urlencoded',
                         'User-Agent':'TSL9-local-firmware-download/1.0'},method='POST')
            try:
                with opener.open(req,timeout=20) as response:
                    entry['http_status']=response.status
                    if response.status != 200:
                        raise RuntimeError('unexpected_http_status')
                    raw=response.read(MAX_RESPONSE_BYTES+1)
                if len(raw)>MAX_RESPONSE_BYTES:
                    raise RuntimeError('response_size_limit')
                entry.update(response_bytes=len(raw),response_sha256=sha(raw));save()
                return json.loads(raw)
            except urllib.error.HTTPError as exc:
                entry['http_status']=exc.code;save()
                raise RuntimeError('http_error_stop') from None
            except urllib.error.URLError:
                raise RuntimeError('network_or_TLS_error_stop') from None
        info=request('getinfo')
        if not isinstance(info,dict) or info.get('success') is False:
            raise RuntimeError('getinfo_rejected_stop')
        allowed=('name','hw_ver','bt_ver','fw_ver','bt_ver_new','fw_ver_new','state')
        safe_info={k:info[k] for k in allowed if k in info}
        if safe_info.get('hw_ver') != 19 or not isinstance(safe_info.get('name'),str) or not safe_info['name'].startswith('TSL9'):
            raise RuntimeError('expected_TSL9_hw19_not_confirmed_stop')
        receipt['versions']={k:version(safe_info.get(k)) for k in ('bt_ver','fw_ver','bt_ver_new','fw_ver_new')}
        (OUTPUT/'getinfo-summary.json').write_text(json.dumps(safe_info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        rows=[];meta=None
        while True:
            start=len(rows)
            reply=request('update',isapp=1,pagestart=start,pagelen=0)
            if not isinstance(reply,dict) or reply.get('success') is not True:
                raise RuntimeError('update_rejected_stop')
            keys=('PageCount','BytesCount','PackSize')
            if any(type(reply.get(k)) is not int for k in keys):
                raise RuntimeError('invalid_update_metadata_stop')
            current={k:reply[k] for k in keys}
            if meta is None:meta=current
            if current!=meta or not 1<=meta['PageCount']<=96 or meta['PackSize']!=1026 or meta['BytesCount']!=meta['PageCount']*1026:
                raise RuntimeError('unexpected_or_changed_page_shape_stop')
            hexes,checks=reply.get('hex'),reply.get('CheckCode')
            if not isinstance(hexes,list) or not isinstance(checks,list) or not hexes or len(hexes)!=len(checks) or len(rows)+len(hexes)>meta['PageCount']:
                raise RuntimeError('invalid_page_arrays_stop')
            for text,check in zip(hexes,checks):
                if not isinstance(text,str) or not re.fullmatch('(?:[0-9A-Fa-f]{2})+',text):
                    raise RuntimeError('invalid_hex_stop')
                page=bytes.fromhex(text)
                if len(page)!=1026 or int.from_bytes(page[:2],'big')!=len(rows) or type(check) is not int or sum(page)&65535!=check:
                    raise RuntimeError('page_integrity_failed_stop')
                rows.append(page)
            safe=dict(success=True,**meta,hex=hexes,CheckCode=checks)
            if 'PageSize' in reply and type(reply['PageSize']) is int:safe['PageSize']=reply['PageSize']
            (OUTPUT/f'runtime-response-{start:04d}.json').write_text(json.dumps(safe,separators=(',',':'))+'\n',encoding='utf-8')
            save()
            if len(rows)==meta['PageCount']:break
        transport=b''.join(rows);payload=b''.join(row[2:] for row in rows)
        (OUTPUT/'TSL9-runtime-api-transport.bin').write_bytes(transport)
        (OUTPUT/'TSL9-runtime-api-payload.bin').write_bytes(payload)
        receipt.update(status='downloaded_and_verified',page_count=len(rows),payload_bytes=len(payload),
            payload_sha256=sha(payload),transport_sha256=sha(transport),
            identical_to_previous_Runtime=payload==OLD.read_bytes(),
            version_association='inferred from same-session getinfo; update pages contain no version field',
            target_ready=False,ota_verified=False)
        context.clear();save()
        print(json.dumps({k:receipt[k] for k in ('status','versions','page_count','payload_bytes','payload_sha256','identical_to_previous_Runtime','target_ready','ota_verified')}),flush=True)
    except Exception as exc:
        # Never stringify network exceptions, request bodies or arbitrary server messages.
        reason=str(exc) if type(exc) is RuntimeError else type(exc).__name__
        if not re.fullmatch('[A-Za-z0-9_]+',reason):reason='unexpected_failure_stop'
        receipt.update(status='stopped',reason=reason);save()
        print(json.dumps(dict(status='stopped',reason=reason,requests=len(receipt['requests']),
                              http_statuses=[r.get('http_status') for r in receipt['requests']])),flush=True)
        return 1
    return 0

if __name__=='__main__':
    raise SystemExit(main())
