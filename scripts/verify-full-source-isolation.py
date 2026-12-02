#!/usr/bin/env python3
"""Rebuild the full candidate from a bounded source-only copy."""
import argparse,json,runpy,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser();p.add_argument('--tool-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();out=a.out.resolve()
if out.exists() or out==ROOT or ROOT in out.parents:raise SystemExit('Output must be a new directory outside the project')
support=runpy.run_path(str(ROOT/'scripts/source-build-support.py'))
manifest=support['metadata']()
paths=[x['destination'] for x in manifest['files']]
paths += ['src/source-build-manifest.json','src/compact-layout.json','src/native/tx_candidate/verify-linked.py',
          'src/native/tx_candidate/verify.py','src/native/tx_candidate/full-image-payload.json',
          'src/native/receive/ota_epilogue_14098.inc','src/native/receive/ota_entry_14056.inc',
          'src/native/receive/ota_more_140a6.inc','src/native/receive/ota_ae_140dc.inc','src/native/receive/ota_dispatch_14122.inc',
          'src/native/receive/ota_ad_1417a.inc','src/native/receive/ota_dispatch_141ac.inc','src/native/receive/ota_dispatch_141d6.inc','src/native/receive/ota_dispatch_14230.inc','src/native/receive/ota_dispatch_14288.inc','src/native/receive/ota_dispatch_142c0.inc','src/native/receive/ota_dispatch_142fc.inc','src/native/receive/ota_dispatch_1432e.inc','src/native/receive/ota_dispatch_14370.inc','src/native/receive/ota_dispatch_143a4.inc','src/native/receive/ota_dispatch_143ea.inc','src/native/receive/ota_dispatch_14446.inc','src/native/receive/ota_dispatch_1447a.inc','src/native/receive/ota_dispatch_144c2.inc','src/native/receive/ota_dispatch_144f8.inc','src/native/receive/ota_dispatch_1452e.inc','src/native/receive/ota_dispatch_14552.inc','src/native/receive/ota_dispatch_14576.inc','src/native/receive/ota_dispatch_145a0.inc','src/native/receive/ota_dispatch_145e6.inc','src/native/receive/ota_dispatch_14636.inc','src/native/receive/ota_dispatch_1467a.inc','src/native/receive/ota_dispatch_146ac.inc','src/native/receive/ota_dispatch_146e8.inc','src/native/receive/ota_dispatch_1471a.inc','src/native/receive/ota_dispatch_1473e.inc','src/native/receive/ota_dispatch_14774.inc','src/native/receive/ota_dispatch_147ae.inc']
paths += ['src/native/receive/ota_dispatch_147e4.inc','src/native/receive/ota_dispatch_147f4.inc','src/native/receive/ota_dispatch_14810.inc','src/native/receive/ota_dispatch_1482e.inc','src/native/receive/ota_dispatch_14848.inc']
paths += ['src/native/receive/ota_dispatch_1487e.inc','src/native/receive/ota_dispatch_1488e.inc','src/native/receive/ota_dispatch_1489a.inc','src/native/receive/ota_dispatch_148b4.inc']
paths += ['src/native/receive/ota_dispatch_148de.inc','src/native/receive/ota_dispatch_148fc.inc','src/native/receive/ota_dispatch_1491a.inc','src/native/receive/ota_dispatch_14928.inc','src/native/receive/ota_dispatch_14934.inc']
paths += ['src/native/receive/ota_dispatch_1494c.inc','src/native/receive/ota_dispatch_14964.inc','src/native/receive/ota_dispatch_14968.inc','src/native/receive/ota_dispatch_14970.inc']
paths += ['src/native/receive/ota_dispatch_14974.inc','src/native/receive/ota_dispatch_14976.inc','src/native/receive/ota_dispatch_1499a.inc']
paths += ['src/native/receive/ota_dispatch_149b0.inc','src/native/receive/ota_dispatch_149c2.inc','src/native/receive/ota_dispatch_149d4.inc','src/native/receive/ota_dispatch_149ea.inc']
paths += ['src/native/receive/ota_dispatch_149fc.inc','src/native/receive/ota_dispatch_14a1e.inc','src/native/receive/ota_dispatch_14a24.inc','src/native/receive/ota_dispatch_14a40.inc']
paths += ['src/native/receive/ota_dispatch_14a56.inc','src/native/receive/ota_dispatch_14a6c.inc','src/native/receive/ota_dispatch_14a96.inc']
paths += ['src/native/receive/ota_dispatch_14a9e.inc','src/native/receive/ota_dispatch_14ad4.inc','src/native/receive/ota_dispatch_14af4.inc','src/native/receive/ota_dispatch_14b08.inc']
paths += ['src/native/receive/ota_dispatch_14b1c.inc','src/native/receive/ota_dispatch_14b3a.inc','src/native/receive/ota_dispatch_14b50.inc','src/native/receive/ota_dispatch_14b64.inc']
paths += ['src/native/receive/ota_dispatch_14b8c.inc','src/native/receive/ota_dispatch_14b9c.inc','src/native/receive/ota_dispatch_14bb8.inc','src/native/receive/ota_dispatch_14bc0.inc']
paths += ['src/native/receive/ota_dispatch_14bda.inc','src/native/receive/ota_dispatch_14be4.inc','src/native/receive/ota_dispatch_14bf6.inc','src/native/receive/ota_dispatch_14c10.inc']
paths += ['src/native/receive/ota_dispatch_14c28.inc','src/native/receive/ota_dispatch_14c32.inc','src/native/receive/ota_dispatch_14c50.inc','src/native/receive/ota_dispatch_14c78.inc']
paths += ['src/native/tx_candidate/postpass/'+x for x in ('elf32.py','decode.py','schedule.py','policy.json')]
paths += ['scripts/build-compact-source-layout.py','scripts/verify-source-aggregate.py','scripts/source-build-support.py',
          'scripts/build-source-spans.py','scripts/build-v4160-source-candidate.py','scripts/source-ota-epilogue.py',
          'scripts/verify-conditional-tx-storage.py','scripts/verify-conditional-full-payload-link.py']
if len(paths)!=275 or len(set(paths))!=275:raise ValueError('Unexpected isolation inventory')
tree=out/'source-only'
for name in paths:
    source,dest=(ROOT/name).resolve(),(tree/name).resolve()
    if not source.is_relative_to(ROOT) or not dest.is_relative_to(tree) or not source.is_file():
        raise ValueError('Rejected source path')
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
if any((tree/name).exists() for name in ('experiments','analysis','artifacts','firmware-downloads')):
    raise ValueError('Unexpected isolated input')
proc=subprocess.run([sys.executable,'-B',str(tree/'scripts/build-v4160-source-candidate.py'),
                     '--tool-dir',str(a.tool_dir),'--out',str(out/'build')],capture_output=True,text=True)
if proc.returncode:raise ValueError('Isolated candidate build failed: '+proc.stderr[:1000])
f=json.loads(proc.stdout)
if (not f['passed'] or f['compiled_epilogue_bytes_replacing_carrier']!=14 or f['compiled_entry_bytes_replacing_carrier']!=66 or f['compiled_more_bytes_replacing_carrier']!=54 or f['compiled_ae_bytes_replacing_carrier']!=70 or f['compiled_ad_bytes_replacing_carrier']!=50 or f['compiled_dispatch_bytes_replacing_carrier']!=90 or f['compiled_dispatch2_bytes_replacing_carrier']!=88 or f['compiled_dispatch3_bytes_replacing_carrier']!=56 or f['compiled_dispatch4_bytes_replacing_carrier']!=60 or f['compiled_dispatch5_bytes_replacing_carrier']!=50 or f['compiled_dispatch6_bytes_replacing_carrier']!=66 or f['compiled_dispatch7_bytes_replacing_carrier']!=52 or f['compiled_dispatch8_bytes_replacing_carrier']!=70 or f['compiled_dispatch9_bytes_replacing_carrier']!=92 or f['compiled_dispatch10_bytes_replacing_carrier']!=52 or f['compiled_dispatch11_bytes_replacing_carrier']!=72 or f['compiled_dispatch12_bytes_replacing_carrier']!=54 or f['compiled_dispatch13_bytes_replacing_carrier']!=54 or f['compiled_dispatch14_bytes_replacing_carrier']!=36 or f['compiled_dispatch15_bytes_replacing_carrier']!=36 or f['compiled_dispatch16_bytes_replacing_carrier']!=42 or f['compiled_dispatch17_bytes_replacing_carrier']!=70 or f['compiled_dispatch18_bytes_replacing_carrier']!=80 or f['compiled_dispatch19_bytes_replacing_carrier']!=68 or f['compiled_dispatch20_bytes_replacing_carrier']!=50 or f['compiled_dispatch21_bytes_replacing_carrier']!=60 or f['compiled_dispatch22_bytes_replacing_carrier']!=50 or f['compiled_dispatch23_bytes_replacing_carrier']!=36 or f['compiled_dispatch24_bytes_replacing_carrier']!=54 or f['compiled_dispatch25_bytes_replacing_carrier']!=58 or f['compiled_dispatch26_bytes_replacing_carrier']!=54 or f['historical_candidate_read_during_build']
    or f['compiled_dispatch51_bytes_replacing_carrier']!=18 or f['compiled_dispatch50_bytes_replacing_carrier']!=22 or f['compiled_dispatch49_bytes_replacing_carrier']!=18 or f['compiled_dispatch48_bytes_replacing_carrier']!=18 or f['compiled_dispatch47_bytes_replacing_carrier']!=22 or f['compiled_dispatch46_bytes_replacing_carrier']!=36 or f['compiled_dispatch45_bytes_replacing_carrier']!=2 or f['compiled_dispatch44_bytes_replacing_carrier']!=4 or f['compiled_dispatch43_bytes_replacing_carrier']!=8 or f['compiled_dispatch42_bytes_replacing_carrier']!=4 or f['compiled_dispatch41_bytes_replacing_carrier']!=24 or f['compiled_dispatch40_bytes_replacing_carrier']!=24 or f['compiled_dispatch39_bytes_replacing_carrier']!=12 or f['compiled_dispatch38_bytes_replacing_carrier']!=14 or f['compiled_dispatch37_bytes_replacing_carrier']!=30 or f['compiled_dispatch36_bytes_replacing_carrier']!=30 or f['compiled_dispatch35_bytes_replacing_carrier']!=42 or f['compiled_dispatch34_bytes_replacing_carrier']!=26 or f['compiled_dispatch33_bytes_replacing_carrier']!=12 or f['compiled_dispatch32_bytes_replacing_carrier']!=16 or f['compiled_dispatch31_bytes_replacing_carrier']!=54 or f['compiled_dispatch30_bytes_replacing_carrier']!=26 or f['compiled_dispatch27_bytes_replacing_carrier']!=16 or f['compiled_dispatch28_bytes_replacing_carrier']!=28 or f['compiled_dispatch29_bytes_replacing_carrier']!=30
    or f['compiled_dispatch52_bytes_replacing_carrier']!=34 or f['compiled_dispatch53_bytes_replacing_carrier']!=6 or f['compiled_dispatch54_bytes_replacing_carrier']!=28 or f['compiled_dispatch55_bytes_replacing_carrier']!=22
    or f['compiled_dispatch78_bytes_replacing_carrier']!=18 or f['compiled_dispatch77_bytes_replacing_carrier']!=40 or f['compiled_dispatch76_bytes_replacing_carrier']!=30 or f['compiled_dispatch75_bytes_replacing_carrier']!=10 or f['compiled_dispatch74_bytes_replacing_carrier']!=24 or f['compiled_dispatch73_bytes_replacing_carrier']!=26 or f['compiled_dispatch72_bytes_replacing_carrier']!=18 or f['compiled_dispatch71_bytes_replacing_carrier']!=10 or f['compiled_dispatch70_bytes_replacing_carrier']!=26 or f['compiled_dispatch69_bytes_replacing_carrier']!=8 or f['compiled_dispatch68_bytes_replacing_carrier']!=28 or f['compiled_dispatch67_bytes_replacing_carrier']!=16 or f['compiled_dispatch66_bytes_replacing_carrier']!=40 or f['compiled_dispatch65_bytes_replacing_carrier']!=20 or f['compiled_dispatch64_bytes_replacing_carrier']!=22 or f['compiled_dispatch63_bytes_replacing_carrier']!=30 or f['compiled_dispatch62_bytes_replacing_carrier']!=20 or f['compiled_dispatch61_bytes_replacing_carrier']!=20 or f['compiled_dispatch60_bytes_replacing_carrier']!=32 or f['compiled_dispatch59_bytes_replacing_carrier']!=54 or f['compiled_dispatch56_bytes_replacing_carrier']!=22 or f['compiled_dispatch57_bytes_replacing_carrier']!=42 or f['compiled_dispatch58_bytes_replacing_carrier']!=8
    or f['compiled_dispatch79_bytes_replacing_carrier']!=88 or f['compiled_dispatch80_bytes_replacing_carrier']!=42
    or f['hardware_validated'] or f['flashable_proved'] or not f['conditional_link_verified']
    or not f['resident_rom_still_undefined_in_strict_link'] or len(f['outputs'])!=2):
    raise ValueError('Unexpected isolated build result')
checker=tree/'scripts/verify-conditional-full-payload-link.py'
original=checker.read_bytes()
marker=b'ROOT = Path(__file__).resolve().parent.parent'
if original.count(marker)!=1:raise ValueError('Unexpected conditional checker marker')
negative=out/'negative'
try:
    checker.write_bytes(original.replace(marker,b"raise SystemExit('synthetic conditional link failure')\n"+marker))
    rejected=subprocess.run([sys.executable,'-B',str(tree/'scripts/build-v4160-source-candidate.py'),
                             '--tool-dir',str(a.tool_dir),'--out',str(negative)],capture_output=True,text=True)
    if (rejected.returncode==0 or 'synthetic conditional link failure' not in rejected.stderr
        or any((negative/('NOT-FLASH-VALIDATED-v4160-source-'+mode+'.bin')).exists() for mode in ('c','cpp'))):
        raise ValueError('Conditional link failure did not stop candidate production')
finally:
    checker.write_bytes(original)
fragment = tree/'src/native/receive/ota_dispatch_14c78.inc'
original_fragment = fragment.read_bytes()
marker = b'c.li a1, 2' 
if original_fragment.count(marker) != 1: raise ValueError('Unexpected fragment mutation marker')
try:
    fragment.write_bytes(original_fragment.replace(marker, b'c.li a1, 3'))
    mutation_out = out/'negative-fragment'
    rejected = subprocess.run([sys.executable, '-B', str(tree/'scripts/build-v4160-source-candidate.py'),
                               '--tool-dir', str(a.tool_dir), '--out', str(mutation_out)], capture_output=True, text=True)
    if (rejected.returncode == 0 or not any(message in rejected.stderr for message in ('Compiled dispatcher 14c78 differs from original bytes', 'Compiled dispatcher 78 differs from original bytes'))
        or any((mutation_out/('NOT-FLASH-VALIDATED-v4160-source-'+mode+'.bin')).exists() for mode in ('c', 'cpp'))):
        raise ValueError('Fragment mutation was not rejected before candidate production')
finally:
    fragment.write_bytes(original_fragment)
fragment79 = tree/'src/native/receive/ota_dispatch_14122.inc'
original79 = fragment79.read_bytes()
marker79 = b'li a1, 168'
if original79.count(marker79) != 1: raise ValueError('Unexpected dispatcher79 mutation marker')
try:
    fragment79.write_bytes(original79.replace(marker79, b'li a1, 169'))
    negative79 = out/'negative-dispatch79'
    rejected79 = subprocess.run([sys.executable, '-B', str(tree/'scripts/build-v4160-source-candidate.py'),
                                '--tool-dir', str(a.tool_dir), '--out', str(negative79)], capture_output=True, text=True)
    if (rejected79.returncode == 0 or 'Compiled dispatcher 14122 differs from original bytes' not in rejected79.stderr
        or any((negative79/('NOT-FLASH-VALIDATED-v4160-source-'+mode+'.bin')).exists() for mode in ('c','cpp'))):
        raise ValueError('Dispatcher79 mutation was not rejected before candidate production')
finally:
    fragment79.write_bytes(original79)
fragment80 = tree/'src/native/receive/ota_dispatch_141ac.inc'
original80 = fragment80.read_bytes()
marker80 = b'li a2, 300'
if original80.count(marker80) != 1: raise ValueError('Unexpected dispatcher80 mutation marker')
try:
    fragment80.write_bytes(original80.replace(marker80, b'li a2, 301'))
    negative80 = out/'negative-dispatch80'
    rejected80 = subprocess.run([sys.executable, '-B', str(tree/'scripts/build-v4160-source-candidate.py'), '--tool-dir', str(a.tool_dir), '--out', str(negative80)], capture_output=True, text=True)
    if (rejected80.returncode == 0 or 'Compiled dispatcher 141ac differs from original bytes' not in rejected80.stderr
        or any((negative80/('NOT-FLASH-VALIDATED-v4160-source-'+mode+'.bin')).exists() for mode in ('c','cpp'))):
        raise ValueError('Dispatcher80 mutation was not rejected before candidate production')
finally:
    fragment80.write_bytes(original80)
try:
    jump80 = b'c.j .Ld80-0x4e'
    if original80.count(jump80) != 1: raise ValueError('Unexpected dispatcher80 jump marker')
    fragment80.write_bytes(original80.replace(jump80, b'c.j .Ld80-0x4c'))
    negative_jump = out/'negative-dispatch80-jump'
    rejected_jump = subprocess.run([sys.executable, '-B', str(tree/'scripts/build-v4160-source-candidate.py'), '--tool-dir', str(a.tool_dir), '--out', str(negative_jump)], capture_output=True, text=True)
    if (rejected_jump.returncode == 0 or 'Unexpected dispatcher80 section or relocations' not in rejected_jump.stderr
        or any((negative_jump/('NOT-FLASH-VALIDATED-v4160-source-'+mode+'.bin')).exists() for mode in ('c','cpp'))):
        raise ValueError('Dispatcher80 jump mutation was not rejected before candidate production')
finally:
    fragment80.write_bytes(original80)
print(json.dumps({'passed':True,'compiled_dispatch80_bytes':42,'dispatch80_jump_negative_control':True,'dispatch80_mutation_negative_control':True,'compiled_dispatch79_bytes':88,'dispatch79_mutation_negative_control':True,'copied_files':len(paths),'source_contains_opaque_original_bytes':True,
                  'historical_bin_present':False,'compiled_epilogue_bytes':14,'compiled_entry_bytes':66,'compiled_more_bytes':54,'compiled_ae_bytes':70,'compiled_ad_bytes':50,'compiled_dispatch_bytes':90,'compiled_dispatch2_bytes':88,'compiled_dispatch3_bytes':56,'compiled_dispatch4_bytes':60,'compiled_dispatch5_bytes':50,'compiled_dispatch6_bytes':66,'compiled_dispatch7_bytes':52,'compiled_dispatch8_bytes':70,'compiled_dispatch9_bytes':92,'compiled_dispatch10_bytes':52,'compiled_dispatch11_bytes':72,'compiled_dispatch12_bytes':54,'compiled_dispatch13_bytes':54,'compiled_dispatch14_bytes':36,'compiled_dispatch15_bytes':36,'compiled_dispatch16_bytes':42,'compiled_dispatch17_bytes':70,'compiled_dispatch18_bytes':80,'compiled_dispatch19_bytes':68,'compiled_dispatch20_bytes':50,'compiled_dispatch21_bytes':60,'compiled_dispatch22_bytes':50,'compiled_dispatch23_bytes':36,'compiled_dispatch24_bytes':54,'compiled_dispatch25_bytes':58,'compiled_dispatch26_bytes':54,'outputs':f['outputs'],
                  'compiled_dispatch51_bytes':18,'compiled_dispatch50_bytes':22,'compiled_dispatch49_bytes':18,'compiled_dispatch48_bytes':18,'compiled_dispatch47_bytes':22,'compiled_dispatch46_bytes':36,'compiled_dispatch45_bytes':2,'compiled_dispatch44_bytes':4,'compiled_dispatch43_bytes':8,'compiled_dispatch42_bytes':4,'compiled_dispatch41_bytes':24,'compiled_dispatch40_bytes':24,'compiled_dispatch39_bytes':12,'compiled_dispatch38_bytes':14,'compiled_dispatch37_bytes':30,'compiled_dispatch36_bytes':30,'compiled_dispatch35_bytes':42,'compiled_dispatch34_bytes':26,'compiled_dispatch33_bytes':12,'compiled_dispatch32_bytes':16,'compiled_dispatch31_bytes':54,'compiled_dispatch30_bytes':26,'compiled_dispatch27_bytes':16,'compiled_dispatch28_bytes':28,'compiled_dispatch29_bytes':30,'conditional_link_verified':True,'conditional_failure_negative_control':True,'fragment_mutation_negative_control':True,
                  'compiled_dispatch52_bytes':34,'compiled_dispatch53_bytes':6,'compiled_dispatch54_bytes':28,'compiled_dispatch55_bytes':22,'compiled_dispatch56_bytes':22,'compiled_dispatch57_bytes':42,'compiled_dispatch58_bytes':8,'compiled_dispatch59_bytes':54,'compiled_dispatch60_bytes':32,'compiled_dispatch61_bytes':20,'compiled_dispatch62_bytes':20,'compiled_dispatch63_bytes':30,'compiled_dispatch64_bytes':22,'compiled_dispatch65_bytes':20,'compiled_dispatch66_bytes':40,'compiled_dispatch67_bytes':16,'compiled_dispatch68_bytes':28,'compiled_dispatch69_bytes':8,'compiled_dispatch70_bytes':26,'compiled_dispatch74_bytes':24,'compiled_dispatch73_bytes':26,'compiled_dispatch72_bytes':18,'compiled_dispatch71_bytes':10,
                  'compiled_dispatch75_bytes':10,'compiled_dispatch76_bytes':30,'compiled_dispatch77_bytes':40,'compiled_dispatch78_bytes':18,
                  'resident_rom_still_undefined_in_strict_link':True,
                  'hardware_validated':False,'flashable_proved':False}))
