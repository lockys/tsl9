"""Offline snapshot review: raw bytes/ELF/source identities; no target execution."""
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
W = CASE.parent.parent
MODEL = W / 'experiments/tsl9-wch-memcmp-contract'
def sha(data): return hashlib.sha256(data).hexdigest()
def readj(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def pin(p): return {'path': p.relative_to(W).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}

# Exact raw instruction partition, independently read with r2 in this review.
# The custom halfword is interpreted only under the pinned LLVM Xwchc profile.
PARTS = [
('b7470240','LUI a5,0x40024'),('03a7c720','LW a4,524(a5)'),
('23a60720','SW zero,524(a5)'),('0f100000','FENCE.I'),
('01c5','BEQZ a0,equal_restore'),('99c1','BEQZ a1,equal_restore'),
('8147','LI a5,0'),('11ea','BNEZ a2,read_loop'),
('b7470240','LUI a5,0x40024'),('23a6e720','SW a4,524(a5)'),
('0545','LI a0,1'),('8280','RET'),('8507','ADDI a5,1'),
('e309f6fe','BEQ a2,a5,equal_restore'),('3308f500','ADD a6,a0,a5'),
('b386f500','ADD a3,a1,a5'),('03480800','LBU a6,0(a6)'),
('9422','conditional Xwchc LBU a3,0(a3)'),('e306d8fe','BEQ a6,a3,increment'),
('b7470240','LUI a5,0x40024'),('23a6e720','SW a4,524(a5)'),
('0145','LI a0,0'),('8280','RET')]
RAW = bytes.fromhex(''.join(x[0] for x in PARTS))
assert len(RAW) == 72
def raw_check(data):
    assert data == RAW, 'captured instruction bytes differ'
    h = int.from_bytes(data[54:56], 'little')
    assert h & 3 == 0 and h >> 13 == 1
    rd, rs1 = 8 + ((h >> 2) & 7), 8 + ((h >> 7) & 7)
    imm = ((h >> 12) & 1) | (((h >> 10) & 3) << 3) | (((h >> 5) & 3) << 1)
    assert (rd, rs1, imm) == (13, 13, 0)

def elf_inspect(p):
    b = p.read_bytes()
    assert b[:6] == b'\x7fELF\x01\x01'
    kind, machine = struct.unpack_from('<HH', b, 16)
    assert (kind, machine) == (1, 243)
    off = struct.unpack_from('<I', b, 32)[0]
    stride, count, strings_idx = struct.unpack_from('<HHH', b, 46)
    rows = [struct.unpack_from('<10I', b, off + i*stride) for i in range(count)]
    sr = rows[strings_idx]; snames = b[sr[4]:sr[4]+sr[5]]
    def zstring(buf, pos): return buf[pos:buf.index(0, pos)].decode('utf8')
    sections = []
    symbols = []
    for i,r in enumerate(rows):
        sections.append({'name':zstring(snames,r[0]), 'type':r[1], 'flags':r[2], 'size':r[5]})
        if r[1] != 2: continue
        st = rows[r[6]]; names = b[st[4]:st[4]+st[5]]
        for pos in range(r[4], r[4]+r[5], r[9]):
            n,v,s,info,other,idx = struct.unpack_from('<IIIBBH', b, pos)
            symbols.append({'name':zstring(names,n), 'value':v, 'size':s,
                            'bind':info>>4, 'type':info&15, 'section_index':idx})
    und = [s['name'] for s in symbols if s['name'] and not s['section_index']]
    assert und == [], und
    exported = [s for s in symbols if s['bind'] == 1 and s['section_index']]
    assert {s['name'] for s in exported} == {'mc_init','mc_compare'}
    assert all(s['type'] == 2 and s['size'] > 0 and s['section_index'] < 0xff00 for s in exported)
    return {'kind':kind,'machine':machine,'named_undefined':und,'exports':exported,
            'sections':sections,'sha256':sha(b),'bytes':len(b)}

def review():
    source_map = readj(MODEL/'source-map.json')
    inputs = []
    for row in source_map['inputs']:
        p = CASE/row['path']; actual = pin(p)
        assert (actual['bytes'],actual['sha256']) == (row['bytes'],row['sha256']), p
        inputs.append(actual)
    assert len(inputs) == 18
    # Verify the profile evidence's own full member set, not only its terminal hash.
    profile_seal = readj(CASE/'instruction-reference/final-audit.json')
    assert profile_seal['passed'] and profile_seal['sealed']
    for r in profile_seal['members'] + profile_seal['input_dependencies']:
        p = CASE/'instruction-reference'/r['path']
        assert (p.stat().st_size,sha(p.read_bytes())) == (r['bytes'],r['sha256'])
    ranges = []
    for r in source_map['ranges']:
        assert r['linked_RAM_VA'] == 0x20000442 and r['bytes'] == 72
        assert r['flash_VA'] - 0x40000 == r['offset']
        data = (CASE/r['path']).read_bytes()[r['offset']:r['offset']+72]
        raw_check(data)
        assert sha(data) == r['sha256'] and data.hex() == r['raw_hex']
        ranges.append(r)
    assert len(ranges) == 2 and {r['flash_VA'] for r in ranges} == {0x406f2,0x406b2}
    # Static negative fixtures test this raw snapshot checker, not the production C.
    negative = []
    for pos, label in [(16,'null guard'),(54,'custom opcode'),(64,'restore SW')]:
        d = bytearray(RAW); d[pos] ^= 4
        try: raw_check(d)
        except AssertionError: negative.append({'offset':pos,'case':label,'rejected':True})
        else: raise AssertionError('raw mutation accepted')
    names = ['src/memcmp_contract.c','src/memcmp_contract.h','tests/test_memcmp_contract.c',
             'verify.ps1','source-map.json','README.md']
    sources = {n:pin(MODEL/n) for n in names}
    receipts = []
    for dirname in ['67013f762aea4532a232d77e2889ba75-c','e4275197f55f4d6e8e815a3b4287ba81-cpp']:
        p = MODEL/'build'/dirname/'verification.json'; rec = readj(p)
        assert rec['passed'] and rec['tests'] == {'passed':True,'groups':7,'checks':68077}
        for n,v in rec['source_sha256'].items(): assert sha((MODEL/n.replace('\\','/')).read_bytes()) == v
        for k in ['executable','target_object']:
            assert sha(Path(rec[k]).read_bytes()) == rec[k+'_sha256']
        assert all(rec[k] is False for k in ['original_executed','target_executed','emulation','network','hardware','native_bin','OTA_ready','native_providers_changed'])
        receipts.append({'receipt':pin(p),'mode':rec['mode'],'tests':rec['tests'],
                         'host_executable':pin(Path(rec['executable'])),
                         'target_object':pin(Path(rec['target_object'])),
                         'actual_ELF':elf_inspect(Path(rec['target_object']))})
    assert receipts[0]['actual_ELF']['sha256'] == receipts[1]['actual_ELF']['sha256']
    pc = 0x20000442; instruction_map = []
    for raw, meaning in PARTS:
        instruction_map.append({'linked_RAM_PC':pc,'raw_hex':raw,'interpretation':meaning})
        pc += len(bytes.fromhex(raw))
    assert pc == 0x2000048a
    return {'schema':'independent-memcmp-port-review-v1','passed':True,'blocking_findings':[],
            'reviewed_sources':sources,'reviewed_source_inputs':inputs,'ranges':ranges,
            'instruction_partition':instruction_map,'raw_snapshot_negative_fixtures':negative,
            'receipts':receipts,
            'manual_semantic_review':{
              'MMIO_read_clear_fence_precede_null_and_length_guards':True,
              'source_reads_interleaved_left_then_right':True,
              'unsigned_addresses_and_index_wrap_modulo_32':True,
              'normal_restore_pc_equal':0x2000045e,'normal_restore_pc_mismatch':0x20000482,
              'return_is_Boolean_1_equal_0_mismatch_not_ISO_memcmp':True,
              'unknown_completion_has_no_invented_cleanup_or_known_return':True,
              'profile_unknown_stops_only_when_custom_opcode_reached':True,
              'boundary_pc_478_preserves_last_completed_read_pc_474':True},
            'limitations':[
              'Manual source/raw correspondence and bounded host fixtures are not universal formal equivalence.',
              'Backend test failures occur before mock effects; arbitrary partial backend effects remain unknown.',
              'Host budget is observation-only, not an original timeout.',
              'A stale return_value/saved_mmio is invalid unless its known flag is set.',
              'Xwchc is explicitly selected candidate decoding, not measured original TSL9 ISA.',
              'No installed ROM identity, original call ABI, interrupt behavior or MMIO hardware proof.',
              'No native provider or original application canonical dependency changed; original 31 UND remain.'],
            'original_executed':False,'target_executed':False,'emulation':False,'network':False,
            'hardware':False,'native_bin':False,'OTA_ready':False,'native_providers_changed':False}

if __name__ == '__main__':
    report = review()
    if '--check' in sys.argv:
        assert readj(HERE/'review.json') == report, 'review replay differs'
        seal = readj(HERE/'final-audit.json')
        assert seal['passed'] and seal['sealed']
        for row in seal['members']:
            p = HERE/row['path']
            assert (p.stat().st_size,sha(p.read_bytes())) == (row['bytes'],row['sha256'])
        assert seal['review_sha256'] == sha((HERE/'review.json').read_bytes())
        print(json.dumps({'passed':True,'readonly_byteexact_replay':True,'members':len(seal['members'])}))
    else:
        (HERE/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
        print(json.dumps({'passed':True,'receipt_modes':len(report['receipts']),
                          'named_UND':0,'own_exports':['mc_init','mc_compare']}))
