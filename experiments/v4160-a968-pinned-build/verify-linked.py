#!/usr/bin/env python3
"""Inspect both strict diagnostics and diagnostic links; do not run target code."""
import json, re, runpy, subprocess, sys
from pathlib import Path
w = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).absolute()
if out.exists() or out.is_symlink() or out.parent.resolve() != Path(__file__).resolve().parent:
 raise SystemExit('output must be a new direct child of this experiment')
out.mkdir()
b = w / 'retry-output-3/baseline/selected/build'
t = w / 'tree'
E = runpy.run_path(str(t / 'src/native/tx_candidate/postpass/elf32.py'))['ELF']
ld = Path(json.loads((w / 'attempt.json').read_text())['command'][4]) / 'ld.lld.exe'
witness = {'state_byte':0x2000bed1, 'tsl9_boot_resident_40000':0x40000, 'tsl9_incoming_external_14056':0x14056, 'tsl9_input_state_decoders_static_data_1ab48':0x1ab48, 'tsl9_record_field_transitions_static_data_1a078':0x1a078, 'tsl9_registered_callbacks_static_data_1a638':0x1a638, 'tsl9_settings_default_data_1a69c':0x1a69c, '__tsl9v4160_data_2000b18c':0x2000b18c}
def parse(s):
 errors = [m for line in s.splitlines() for m in [re.search(r'\b(?:fatal(?:\s+error)?|error|failure)\b\s*:(.*)', line, re.IGNORECASE)] if m]
 if any(not m.group().startswith('error:') or not re.fullmatch(r' undefined (?:hidden )?symbol: [^\r\n]+', m.group(1)) for m in errors): raise ValueError('unexpected linker error')
 hidden = re.findall(r'undefined hidden symbol: ([^\r\n]+)', s)
 if hidden != ['state_byte']: raise ValueError('hidden inventory')
 ordinary = re.findall(r'undefined symbol: ([^\r\n]+)', s)
 if len(ordinary) != len(set(ordinary)) or set(ordinary) & set(hidden): raise ValueError('duplicate undefined diagnostic')
 missing = set(ordinary) | set(hidden)
 if missing != set(witness): raise ValueError('inventory')
 return sorted(missing)
results = {}
for mode in ('c','cpp'):
 obj = b / 'source' / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
 cmd = [str(ld), '--no-undefined', '--no-relax', '-T', str(b / 'diagnostic-c.ld'), str(obj)]
 strict = subprocess.run(cmd + ['-o', str(out / ('verify-strict-' + mode + '.elf'))], capture_output=True, text=True)
 if strict.returncode == 0: raise ValueError('strict link unexpectedly succeeded')
 missing = parse(strict.stderr)
 for mutated in (strict.stderr.replace('undefined hidden symbol: state_byte', 'undefined hidden symbol: other'), strict.stderr.replace('undefined symbol: tsl9_boot_resident_40000', 'undefined symbol: unexpected'), strict.stderr.replace('undefined hidden symbol: state_byte', 'undefined symbol: state_byte'), strict.stderr + '\nld.lld: error: unrelated failure\n', strict.stderr + '\nld.lld: fatal: unrelated failure\n', strict.stderr + '\nld.lld: fatal error: unrelated failure\n', strict.stderr + '\nld.lld: failure: unrelated failure\n', strict.stderr + '\nld.lld: error: undefined symbol: tsl9_boot_resident_40000\n'):
  try: parse(mutated)
  except ValueError: pass
  else: raise AssertionError('accepted mutated diagnostic')
 dest = out / ('verify-linked-' + mode + '.elf')
 link = subprocess.run(cmd + ['--defsym='+k+'='+hex(v) for k,v in witness.items()] + ['-o', str(dest)], capture_output=True, text=True, check=True)
 e = E(dest)
 syms = [s for s in e.symbols if s['name'] == 'state_byte']
 if len(syms)!=1 or syms[0]['index']!=0xfff1 or syms[0]['value']!=0x2000bed1: raise ValueError('absolute state_byte address mismatch')
 secs = [s for s in e.sections if s['flags'] & 2 and s['address'] == 0xa968]
 if len(secs)!=1 or secs[0]['size']!=14: raise ValueError('linked section mismatch')
 actual = e.data(secs[0]); reference = (w/'reference.bin').read_bytes()[0xa968-0x8000:0xa976-0x8000]
 hi,lo = int.from_bytes(actual[:4],'little'), int.from_bytes(actual[4:8],'little')
 signed=lo>>20; signed-=4096 if signed&2048 else 0
 if not (hi&127==0x37 and lo&0x707f==0x4003 and (hi>>7)&31 and ((hi>>7)&31)==((lo>>15)&31) and ((hi&0xfffff000)+signed)&0xffffffff==0x2000bed1): raise ValueError('encoded address mismatch')
 results[mode] = dict(strict_stderr=strict.stderr, missing=missing, mutations_rejected=8, linked=actual.hex(), reference=reference.hex(), bytes_equal=actual==reference, witness='0x2000bed1', link_stderr=link.stderr)
(out/'linked-checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
