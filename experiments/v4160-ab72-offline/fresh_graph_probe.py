#!/usr/bin/env python3
"""Fresh stock aggregate followed by AB72 diagnostic placement, not integration."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import full_graph_probe as graph
import owner_split_diagnostic as owner
import verify_compiled as v

ROOT=owner.ROOT
PINS={ROOT/'scripts/verify-source-aggregate.py':'e6fd9bb60f2414fe7a60f25d3e751c0d459978a25487c234b926ce4248674a37',
      ROOT/'scripts/source-build-support.py':'50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
      v.TOOL/'llvm-objcopy.exe':'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469'}
BASELINE_HASHES={
 'NOT-FLASHABLE-unplaced-c.o':'9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
 'NOT-FLASHABLE-unplaced-cpp.o':'4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77',
 'NOT-FLASHABLE-candidate-aliases-c.o':'453c4af6fdd4956a7d3b0b982592881989649825c66d01800c08c4ff482cb388',
 'NOT-FLASHABLE-candidate-aliases-cpp.o':'402fa6b4aeb78667988b9ba7214c0cc9dcce65427ceac6120e805261b65431a3'}


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def need(value,message):
    if not value: raise ValueError(message)


def validate_gate(report):
    need(report.get('passed') is True and report.get('flashable') is False and
         report.get('uses_historical_object_for_comparison') is False and
         report.get('original_coordinate_layout_proved') is False and
         report.get('relocation_semantics_proved') is False and
         report.get('tx_candidate_integrated') is False and
         report.get('candidate_bytes_read')==0 and report.get('excluded_read') is False,
         'unexpected stock gate result')
    expected=[{'mode':mode,'fresh_objects':140,'candidate_aliases':72,'remaining_undefined':7}
              for mode in ('c','cpp')]
    need(report.get('results')==expected,'unexpected stock gate inventory')


def verify_files(directory,pins):
    for path,expected in pins.items():
        need(digest(directory/path)==expected,'file identity: '+str(path))


def experiment():
    verify_files(Path('.'),PINS)
    for name,d in v.PINS.items(): need(digest(v.TOOL/name)==d,'compiler/linker identity '+name)
    with tempfile.TemporaryDirectory(prefix='tsl9-ab72-fresh-run-') as td:
        baseline=Path(td)/'stock'
        proc=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/verify-source-aggregate.py'),
                             '--tool-dir',str(v.TOOL),'--out',str(baseline),'--compact-map'],
                            cwd=ROOT,capture_output=True,text=True,timeout=300)
        need(proc.returncode==0,'fresh stock gate: '+proc.stderr[-1000:])
        report=json.loads(proc.stdout); validate_gate(report)
        verify_files(baseline,BASELINE_HASHES)
        old=owner.BASELINE
        try:
            owner.BASELINE=baseline
            observed=graph.experiment()
        finally:
            owner.BASELINE=old
        need(observed['isolated_checks_passed'] is True and observed['passed'] is False,'graph result')
        profiles={}
        for mode in ('c','cpp'):
            row=observed['profiles'][mode]['placed_observation']; candidate=row['cases']['candidate']
            need(row['paired_sections_equal'] and candidate['bytes']==76800 and
                 candidate['bin_different_bytes']==0 and candidate['zero_pt_load'],
                 'fresh graph mismatch '+mode)
            profiles[mode]={'sections':candidate['sections'],'bytes':candidate['bytes'],
                            'bin_different_bytes':candidate['bin_different_bytes'],
                            'zero_pt_load':candidate['zero_pt_load']}
        verify_files(Path('.'),PINS)
        verify_files(baseline,BASELINE_HASHES)
    return {'passed':False,'isolated_checks_passed':True,'stock_gate':report,'profiles':profiles,
            'limitations':['stock gate does not integrate AB72 candidate',
                           'graph uses numeric witnesses and BIN-derived default bytes',
                           'compiler dependency closure and runtime ABI are unverified',
                           'no PT_LOAD: result is not firmware or flashable']}

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
