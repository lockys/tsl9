"""Offline immutable firmware-byte inventory and exact shingle comparison.
No target instruction is executed. No firmware byte ranges are exported.
"""
from pathlib import Path
import collections
import hashlib
import itertools
import json
import re
import struct

A=Path(r'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis')
ROOT=A/'tsl9-version-download-2026-10-20/all-returned-options'
QUERY=A/'tsl9-version-download-2026-10-20/legacy-normal-client/attempt-e6b363f19bf7412592f957d6b4a1057c/receipt.json'
OUT=Path(__file__).resolve().parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
TAG=b'CH32V20x_BLE_LIB_V1.3'
K,STRIDE,FILL_MIN=32,2,32


def jal(word):
    if word&0x7f!=0x6f:return dict(is_RV32_JAL=False)
    immediate=((word>>31)&1)<<20|((word>>21)&0x3ff)<<1|((word>>20)&1)<<11|((word>>12)&0xff)<<12
    if immediate&(1<<20):immediate-=1<<21
    return dict(is_RV32_JAL=True,destination_register=(word>>7)&31,signed_displacement=immediate,target_file_offset=immediate,target_inside_file=None,
                limit='Only first 32-bit instruction bits decoded, with instruction PC at file offset zero; no execution or physical base proof')


def shingles(data):
    # Excluded spans are heuristic fill runs, not semantically proven padding.
    excluded=bytearray(len(data));runs=[]
    for m in re.finditer(rb'\x00{32,}|\xff{32,}',data):
        excluded[m.start():m.end()]=b'\x01'*(m.end()-m.start())
        runs.append(dict(offset=m.start(),size=m.end()-m.start(),fill_kind='zero' if data[m.start()]==0 else 'FF',sha256=SHA(m.group())))
    prefix=[0]
    for b in excluded:prefix.append(prefix[-1]+b)
    values=set();eligible=0
    for at in range(0,len(data)-K+1,STRIDE):
        if prefix[at+K]!=prefix[at]:continue
        eligible+=1;values.add(data[at:at+K])
    return values,dict(excluded_fill_bytes=sum(excluded),excluded_fill_runs=runs,eligible_windows=eligible,distinct_shingles=len(values))


def main():
    receipt=json.loads((ROOT/'receipt.json').read_text(encoding='utf-8'))
    options=json.loads(QUERY.read_text(encoding='utf-8'))['options']
    assert receipt['source_list_sha256']==SHA(QUERY.read_bytes())
    order={o['FirmwareID']:o for o in options};assert len(order)==len(options)==22
    assert collections.Counter(i['FirmwareID'] for i in receipt['images'])==collections.Counter(order.keys())
    blobs={};rows=[];sets={}
    for image in sorted(receipt['images'],key=lambda i:order[i['FirmwareID']]['slot']):
        fid=image['FirmwareID'];directory=ROOT/image['directory'];path=next(directory.glob('*-decoded.bin'))
        data=path.read_bytes();assert len(data)==image['files'][path.name]['bytes'] and SHA(data)==image['files'][path.name]['sha256']
        blobs[fid]=data;entry=jal(struct.unpack_from('<I',data)[0]);entry['target_inside_file']=0<=entry.get('target_file_offset',-1)<len(data)
        values,meta=shingles(data);sets[fid]=values
        tags=[m.start() for m in re.finditer(re.escape(TAG),data)]
        rows.append(dict(FirmwareID=fid,version_labels=order[fid]['version_labels'],source_option_slot=order[fid]['slot'],source_option_label_sha256=order[fid]['label_sha256'],
                         file=str(path.relative_to(A)),bytes=len(data),sha256=SHA(data),first_instruction=entry,marker_offsets=tags,
                         shingle_metadata=meta,model_specific_applicability='unknown',semantic_equivalence_proved=False))
    pairs=[]
    for left,right in itertools.combinations(order,2):
        a,b=sets[left],sets[right];intersection=len(a&b);union=len(a)+len(b)-intersection
        pairs.append(dict(left=left,right=right,shared_distinct_shingles=intersection,left_distinct=len(a),right_distinct=len(b),union_distinct=union,
                          exact_set_Jaccard=intersection/union if union else 0,smaller_set_containment=intersection/min(len(a),len(b)) if a and b else 0))
    nearest={}
    for fid in order:
        near=sorted((p for p in pairs if fid in [p['left'],p['right']]),key=lambda p:(-p['exact_set_Jaccard'],-p['smaller_set_containment']))
        nearest[str(fid)]=[dict(other=p['right'] if p['left']==fid else p['left'],Jaccard=p['exact_set_Jaccard'],smaller_set_containment=p['smaller_set_containment']) for p in near[:3]]
    old=blobs[2581];assert len(old)==76800 and SHA(old)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
    base,startva,endva=0x8000,0x19d10,0x1ad10
    start,end=startva-base,endva-base;known=old[start:]
    assert len(known)==3824 and end-len(old)==272
    candidates=[]
    for fid in [2873,2914]:
        data=blobs[fid];assert len(data)==77824
        prefix=data[start:len(old)];full=data[start:end];tail=data[len(old):end]
        assert len(full)==4096 and len(tail)==272
        candidates.append(dict(FirmwareID=fid,version_labels=order[fid]['version_labels'],image_bytes=len(data),
          assumed_same_base_end_exclusive=base+len(data),same_offset_4096_window=dict(file_offset=start,bytes=len(full),sha256=SHA(full)),
          original_known_3824_corresponding_window=dict(file_offset=start,bytes=len(prefix),sha256=SHA(prefix),byte_equal_to_2581=(prefix==known),different_bytes=sum(a!=b for a,b in zip(prefix,known))),
          would_cover_missing_272=dict(file_offset=len(old),bytes=len(tail),sha256=SHA(tail)),
          whole_original_capture_prefix_different_bytes=sum(a!=b for a,b in zip(old,data)),
          same_version_as_2581=False,same_object_or_VMA_alignment_proved=False,same_version_replacement_evidence=False,substitution_performed=False))
    assert candidates[0]['would_cover_missing_272']['sha256']!=candidates[1]['would_cover_missing_272']['sha256']
    method=dict(window_bytes=K,stride_bytes=STRIDE,start_alignment='file offset 0 modulo 2',comparison='Exact byte-string sets, no hash approximations; Jaccard=|A intersection B|/|A union B|; containment=intersection/min(|A|,|B|)',
      fill_filter='Exclude every candidate window intersecting a maximal run of >=32 zero bytes or >=32 FF bytes. Disjoint windows are not concatenated. Runs are heuristically fill-like, not proven padding.',
      score_limit='Structural byte-sharing score only. No semantic/function equivalence, ancestry, product identity, ABI, hardware compatibility or safe replacement is inferred.')
    inventory=dict(schema='independent-22-firmware-structural-cohort-v1',passed=True,source_batch_receipt_sha256=SHA((ROOT/'receipt.json').read_bytes()),source_option_receipt_sha256=SHA(QUERY.read_bytes()),images=rows,
      image_count=22,unique_payload_hashes=len({r['sha256'] for r in rows}),size_distribution=dict(collections.Counter(str(r['bytes']) for r in rows)),
      method=method,nearest_structural_neighbors=nearest,pairwise_scores=pairs,network=False,firmware_executed=False,target_ready=False,ota_verified=False)
    missing=dict(schema='independent-2581-missing-domain-cross-version-v1',original_FirmwareID=2581,original_version_labels=order[2581]['version_labels'],original_sha256=SHA(old),
      address_model=dict(assumed_base=base,observed_image_end_exclusive=base+len(old),requested_start=startva,requested_end_exclusive=endva,requested_bytes=4096,observed_covered_bytes=3824,missing_bytes=272),
      original_observed_window=dict(file_offset=start,bytes=len(known),sha256=SHA(known)),other_versions=candidates,
      all_options_sharing_original_version_label=[dict(FirmwareID=r['FirmwareID'],bytes=r['bytes'],sha256=r['sha256']) for r in rows if 'V4.1.00' in r['version_labels']],
      all22_inventory_boundary='All 22 returned options; only IDs2873 and2914 extend beyond the 76800-byte Runtime length. Neither is the original V4.1.00 ID2581 image. Complete product labels are unavailable.',
      conclusion='No same-version replacement evidence. Larger other-version files supply bytes at a numeric offset only under an unproved shared address model, and already disagree with 2581 across the known 3824-byte prefix. They cannot close the original missing 272-byte obligation.',
      no_bytes_borrowed=True,same_version_replacement_proved=False,semantic_object_identity_proved=False,target_ready=False,ota_verified=False,network=False,firmware_executed=False)
    (OUT/'cohort-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'missing-domain-review.json').write_text(json.dumps(missing,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,images=22,pairs=len(pairs),unique_hashes=inventory['unique_payload_hashes'],longer_IDs=[2873,2914],known_prefix_mismatches=[c['original_known_3824_corresponding_window']['different_bytes'] for c in candidates],same_version_replacement_proved=False)))


if __name__=='__main__':main()
