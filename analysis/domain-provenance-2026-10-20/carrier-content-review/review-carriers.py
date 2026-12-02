"""Bounded offline archive-body / long-anchor carrier search.
No target execution, network, filesystem extraction, or exported firmware bytes.
"""
from pathlib import Path
import base64,binascii,bz2,collections,gzip,hashlib,io,json,lzma,re,struct,zipfile,zlib

A=Path(r'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis')
OUT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
LIMIT=dict(body_bytes=64*1024*1024,total_materialized_bytes=512*1024*1024,max_depth=3,max_bodies=10000,text_candidates_per_body=128,embedded_candidates_per_body=8)
EXPECTED={'TSL-electronic-module-1.2.7.apk':(48067278,'10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee'),
 'embedded/release_2_wx64f19032ca1ea79e.wxapkg':(946284,'6476a038c1861a431c5039b1644774cb60c338ce64ec64802955f069e19c37e3'),
 'vendor-updater/ffkjFirmwareUpdate-v3.0.exe':(360448,'b20ecb9524db1414b9ad2834c3b1df44a9dcfda6150b69662718a7215b3662f4')}
OLD=(A/'tsl9-server-current/TSL9-runtime-api-payload.bin').read_bytes()
assert len(OLD)==76800 and SHA(OLD)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
ANCHORS=[0x180,0x2180,0x4180,0x8180,0xc180,0x10180,0x11d10,0x12180]
ANCHOR_SIZE=256
for at in ANCHORS:
 assert OLD.count(OLD[at:at+ANCHOR_SIZE])==1 and len(set(OLD[at:at+ANCHOR_SIZE]))>=24
PATTERNS=[]
for mode,source in [('raw',OLD),('official_xor_b7',bytes(b^0xb7 for b in OLD))]:
 for at in ANCHORS:PATTERNS.append((mode,at,at,source[at:at+ANCHOR_SIZE]))
 for fmt,encoded,offsetfn in [('hex_lower',source.hex().encode(),lambda n:n*2),('hex_upper',source.hex().upper().encode(),lambda n:n*2),('base64',base64.b64encode(source),lambda n:(n//3)*4),('base64url',base64.urlsafe_b64encode(source),lambda n:(n//3)*4)]:
  for at in ANCHORS:
   encat=offsetfn(at);size=ANCHOR_SIZE*2 if fmt.startswith('hex') else (ANCHOR_SIZE//3)*4
   p=encoded[encat:encat+size]
   for charset,needle in [('ascii',p),('utf16le',p.decode('ascii').encode('utf-16le')),('utf16be',p.decode('ascii').encode('utf-16be'))]:PATTERNS.append((mode+'_'+fmt+'_'+charset,at,encat,needle))


class Review:
 def __init__(self):self.rows=[];self.hits=[];self.unknown=[];self.total=0;self.cache={};self.decoded=collections.Counter();self.container_counts=collections.Counter()
 def issue(self,origin,reason,**more):self.unknown.append(dict(origin=origin,reason=reason,**more))
 def scan(self,data,origin,depth=0,kind='source-body'):
  if len(data)>LIMIT['body_bytes'] or self.total+len(data)>LIMIT['total_materialized_bytes'] or len(self.rows)>=LIMIT['max_bodies']:
   self.issue(origin,'materialization budget limit',bytes=len(data),depth=depth);return
  self.total+=len(data);digest=SHA(data);row=dict(origin=origin,depth=depth,kind=kind,bytes=len(data),sha256=digest)
  if digest in self.cache:
   row['duplicate_of']=self.cache[digest];self.rows.append(row);return
  self.cache[digest]=origin;self.rows.append(row)
  for mode,oldat,encat,needle in PATTERNS:
   pos=data.find(needle)
   if pos>=0:
    # Multiple long anchors at a consistent base remain only a candidate until
    # the entire original source image is compared. No adjacent tail is adopted.
    allpos=[]
    while pos>=0 and len(allpos)<16:allpos.append(pos);pos=data.find(needle,pos+1)
    self.hits.append(dict(origin=origin,body_sha256=digest,representation=mode,original_anchor_offset=oldat,canonical_encoded_anchor_offset=encat,anchor_bytes=len(needle),anchor_sha256=SHA(needle),match_offsets=allpos))
  if depth>=LIMIT['max_depth']:
   if self.identify(data):self.issue(origin,'container at maximum recursive depth',format=self.identify(data))
   return
  fmt=self.identify(data)
  if fmt=='zip':
   self.container_counts['zip']+=1
   try:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
     for entry in z.infolist():
      if entry.is_dir():continue
      child=origin+'!/'+entry.filename
      if entry.flag_bits&1:self.issue(child,'encrypted ZIP member',declared_bytes=entry.file_size);continue
      if entry.file_size>LIMIT['body_bytes'] or self.total+entry.file_size>LIMIT['total_materialized_bytes']:
       self.issue(child,'ZIP declared size exceeds budget',declared_bytes=entry.file_size);continue
      try:
       with z.open(entry) as f:body=f.read(LIMIT['body_bytes']+1)
       assert len(body)==entry.file_size
       self.scan(body,child,depth+1,'zip-member')
      except Exception as e:self.issue(child,'ZIP read/CRC failure',error_type=type(e).__name__)
   except Exception as e:self.issue(origin,'ZIP parse failure',error_type=type(e).__name__)
   return
  if fmt=='wxapkg':
   self.container_counts['wxapkg']+=1
   try:
    idxlen,bodylen=struct.unpack_from('>II',data,5);idxend=14+idxlen;assert idxend+bodylen==len(data)
    count=struct.unpack_from('>I',data,14)[0];assert count<=LIMIT['max_bodies'];cursor=18;ranges=[]
    for _ in range(count):
     n=struct.unpack_from('>I',data,cursor)[0];cursor+=4;assert 0<n<=4096 and cursor+n+8<=idxend
     name=data[cursor:cursor+n].decode('utf-8');cursor+=n;off,size=struct.unpack_from('>II',data,cursor);cursor+=8
     assert off>=idxend and off+size<=len(data);ranges.append((off,off+size,name))
     self.scan(data[off:off+size],origin+'!/'+name.lstrip('/'),depth+1,'wxapkg-member')
    assert cursor==idxend
    boundary=idxend;overlap_events=0
    for start,end,name in sorted(ranges):
     if start<boundary:overlap_events+=1
     boundary=max(boundary,end)
    owner=bytearray(bodylen)
    for start,end,name in ranges:
     for at in range(start-idxend,end-idxend):owner[at]=min(2,owner[at]+1)
    row['wxapkg_index_bytes']=idxlen;row['wxapkg_member_count']=count;row['body_unclaimed_bytes']=owner.count(0);row['body_shared_view_bytes']=owner.count(2)
    row['wxapkg_overlap_events']=overlap_events
   except Exception as e:self.issue(origin,'wxapkg parse failure',error_type=type(e).__name__)
   return
  if fmt in ['gzip','xz','bzip2','zlib']:
   self.inflate(data,origin,depth,fmt);return
  if fmt in ['7z','rar','zstd','png','jpeg','gif','webp','woff','woff2']:
   self.issue(origin,'internally compressed or unsupported format: bytes searched, semantic payload not decoded',format=fmt,bytes=len(data))
  # Recognizable embedded compressed streams inside non-container bodies only.
  embedded=[]
  for sig,codec in [(b'PK\x03\x04','zip'),(b'\x1f\x8b\x08','gzip'),(b'\xfd7zXZ\0','xz'),(b'BZh','bzip2'),(b'7z\xbc\xaf\x27\x1c','7z'),(b'Rar!\x1a\x07','rar')]:
   positions=[m.start() for m in re.finditer(re.escape(sig),data) if m.start()>0]
   for pos in positions[:LIMIT['embedded_candidates_per_body']]:embedded.append((pos,codec))
   if len(positions)>LIMIT['embedded_candidates_per_body']:self.issue(origin,'embedded signature candidate bound',format=codec,candidates=len(positions))
  for pos,codec in embedded:
   if codec in ['7z','rar']:self.issue(origin,'unsupported embedded container signature',format=codec,offset=pos);continue
   self.scan(data[pos:],origin+'!@'+str(pos)+':'+codec,depth+1,'embedded-signature-candidate')
  self.text_decode(data,origin,depth)
 def inflate(self,data,origin,depth,codec):
  self.container_counts[codec]+=1
  try:
   if codec in ['gzip','zlib']:
    d=zlib.decompressobj(31 if codec=='gzip' else 15);decoded=d.decompress(data,LIMIT['body_bytes']+1)
   else:
    d=lzma.LZMADecompressor() if codec=='xz' else bz2.BZ2Decompressor();decoded=d.decompress(data,max_length=LIMIT['body_bytes']+1)
   if not d.eof:self.issue(origin,'compressed stream incomplete or output limit',format=codec);return
   self.decoded[codec]+=1;self.scan(decoded,origin+'!decode:'+codec,depth+1,'decompressed-stream')
   if d.unused_data:self.issue(origin,'trailing bytes after compressed stream',format=codec,bytes=len(d.unused_data))
  except Exception as e:self.issue(origin,'compressed signature is invalid or unsupported',format=codec,error_type=type(e).__name__)
 def text_decode(self,data,origin,depth):
  for regex,codec in [(rb'[0-9A-Fa-f \t\r\n]{512,}','hex-text'),(rb'[A-Za-z0-9+/_= \t\r\n-]{512,}','base64-text')]:
   matches=re.finditer(regex,data);count=0
   for m in matches:
    count+=1
    if count>LIMIT['text_candidates_per_body']:self.issue(origin,'text candidate bound',format=codec);break
    text=re.sub(rb'[ \t\r\n]',b'',m.group())
    try:
     if codec=='hex-text':
      if len(text)%2:continue
      decoded=bytes.fromhex(text.decode('ascii'))
     else:
      if len(text)%4:continue
      decoded=base64.b64decode(text.translate(bytes.maketrans(b'-_',b'+/')),validate=True)
     if len(decoded)<256:continue
     self.decoded[codec]+=1;self.scan(decoded,origin+'!text:'+codec+'@'+str(m.start()),depth+1,'decoded-text-candidate')
    except (ValueError,binascii.Error):pass
 @staticmethod
 def identify(data):
  for sig,fmt in [(b'PK\x03\x04','zip'),(b'PK\x05\x06','zip'),(b'\x1f\x8b\x08','gzip'),(b'\xfd7zXZ\0','xz'),(b'BZh','bzip2'),(b'7z\xbc\xaf\x27\x1c','7z'),(b'Rar!\x1a\x07','rar'),(b'\x28\xb5\x2f\xfd','zstd'),(b'\x89PNG','png'),(b'\xff\xd8\xff','jpeg'),(b'GIF8','gif'),(b'wOFF','woff'),(b'wOF2','woff2')]:
   if data.startswith(sig):return fmt
  if len(data)>=14 and data[0]==0xbe and data[13]==0xed:return 'wxapkg'
  if data.startswith(b'RIFF') and data[8:12]==b'WEBP':return 'webp'
  if len(data)>2 and data[0]&15==8 and (data[0]*256+data[1])%31==0 and data[0]>>4<=7:return 'zlib'
  return None


def main():
 sources=[]
 for name,(size,digest) in EXPECTED.items():
  data=(A/name).read_bytes();assert len(data)==size and SHA(data)==digest
  sources.append(dict(file=name,bytes=size,sha256=digest))
 apk=(A/'TSL-electronic-module-1.2.7.apk').read_bytes();wx=(A/'embedded/release_2_wx64f19032ca1ea79e.wxapkg').read_bytes()
 with zipfile.ZipFile(io.BytesIO(apk)) as z:
  entry='assets/SaaA_embed/release_2_wx64f19032ca1ea79e.wxapkg';assert z.read(entry)==wx
  apkdeclared=dict(entries=len(z.infolist()),file_members=sum(not i.is_dir() for i in z.infolist()),declared_total_member_bytes=sum(i.file_size for i in z.infolist()),maximum_member_bytes=max(i.file_size for i in z.infolist()))
 previous=json.loads((A/'wxapkg-extraction.json').read_text(encoding='utf-8'));assert previous['sha256']==SHA(wx) and previous['count']==76
 unpack=[]
 for e in previous['entries']:
  body=wx[e['offset']:e['offset']+e['length']];p=A/'miniapp'/e['relative'];actual=p.read_bytes()
  assert body==actual and SHA(body)==e['sha256'];unpack.append(dict(file=e['relative'],bytes=len(body),sha256=SHA(body),container_offset=e['offset']))
 assert len([f for f in (A/'miniapp').rglob('*') if f.is_file()])==len(unpack)==76
 r=Review();r.scan(apk,'APK');r.scan(wx,'EXTRACTED-WX-SAME-APK-MEMBER');r.scan((A/'vendor-updater/ffkjFirmwareUpdate-v3.0.exe').read_bytes(),'UPDATER-EXE')
 direct=[row for row in r.rows if row['origin'].startswith('APK!/') and row['origin'].count('!')==1]
 assert len(direct)==apkdeclared['file_members'] and sum(row['bytes'] for row in direct)==apkdeclared['declared_total_member_bytes']
 wxrows=[row for row in r.rows if row.get('wxapkg_member_count')];assert len(wxrows)==1
 assert wxrows[0]['wxapkg_overlap_events']==len(previous['overlappingRanges'])==33 and wxrows[0]['body_unclaimed_bytes']==0
 unknown_reasons=dict(collections.Counter(u['reason'] for u in r.unknown))
 unknown_formats=dict(collections.Counter(u.get('format','unspecified') for u in r.unknown))
 summary=dict(schema='bounded-original-carrier-content-audit-v1',passed=True,source_identities=sources,APK_declared_inventory=apkdeclared,
  limits=LIMIT,patterns=dict(anchor_bytes=ANCHOR_SIZE,original_offsets=ANCHORS,each_raw_anchor_unique_in_original=True,minimum_distinct_byte_values=24,pattern_count=len(PATTERNS),representations='raw and XOR-B7, ASCII lower/upper hex, standard/URL base64, plus UTF16LE/BE text forms; whitespace-normalized ASCII hex/base64 candidates also decoded'),
  observed=dict(scanned_body_records=len(r.rows),unique_body_digests=len(r.cache),total_materialized_bytes=r.total,anchor_hit_records=len(r.hits),decoded_candidate_counts=dict(r.decoded),container_counts=dict(r.container_counts),unknown_records=len(r.unknown),unknown_reason_counts=unknown_reasons,unknown_format_counts=unknown_formats,all_APK_file_members_read_and_size_matched=True,all_APK_file_member_bytes=apkdeclared['declared_total_member_bytes']),
  wx_embedded_equals_APK_member=True,existing_unpack_76_files_byte_equal_to_WX_views=True,existing_unpack_not_new_sources=True,
  original_Runtime=dict(bytes=len(OLD),sha256=SHA(OLD)),anchor_hits=r.hits,unknowns=r.unknown,body_inventory=r.rows,wx_unpack_verification=unpack,
  limitations=['Negative result limited to the explicit sources, representations, parser formats, depth and budgets; it is not global absence.',
   'Arbitrary encryption, custom compression, Java/native transformations, split/reordered carriers, escaped-code arrays, other textual alphabets and nonrecognized embedded formats remain unknown.',
   'Raw/encoded anchors are long and unique in the original image, but a lone/shared-library match would not establish the same full Runtime or an attributable extra 272 bytes.',
   'PNG/JPEG/GIF/WEBP/WOFF/7z/RAR/zstd semantic payloads are not decoded; complete carrier bytes still receive direct encoded-pattern searches.',
   'UTF16 text encodings are searched as contiguous long patterns; whitespace normalization is ASCII only. Embedded zlib streams are recognized at body offset zero only.',
   'The absent original 272 bytes have no known digest or contents, so cannot be searched in isolation. Attribution would require corroborated same-image/context evidence; none is supplied by this negative search.',
   'No model-root, prior-product, export or multi-version image is scanned as a new source. No tail is synthesized or borrowed.'],
  same_Runtime_plus_missing_tail_found=False if not r.hits else 'requires full candidate adjudication',network=False,target_executed=False,hardware=False,tail_bytes_borrowed=False,target_ready=False,ota_verified=False)
 (OUT/'carrier-content-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,APK_members=apkdeclared['file_members'],WX_members=76,scanned_records=len(r.rows),materialized_bytes=r.total,anchor_hits=len(r.hits),unknown_records=len(r.unknown))))


if __name__=='__main__':main()
