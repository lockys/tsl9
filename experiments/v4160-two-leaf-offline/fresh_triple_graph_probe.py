#!/usr/bin/env python3
"""Fresh stock aggregate and joint 105C4/AB72/B3DA diagnostic graph, not integration."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import triple_full_graph_probe as graph

ab=graph.ab
owner=ab.d.owner
v=ab.d.v
ROOT=owner.ROOT
PINS={ROOT/'scripts/verify-source-aggregate.py':'e6fd9bb60f2414fe7a60f25d3e751c0d459978a25487c234b926ce4248674a37',
      ROOT/'scripts/source-build-support.py':'50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
      ROOT/'experiments/v4160-two-leaf-offline/triple_full_graph_probe.py':'cd7246b9866613c43b28bb0dcac58897d61f8ccaf02a4eab8d6ad3ac9f622c5c',
      ROOT/'experiments/v4160-two-leaf-offline/triple_aggregate_probe.py':'7da4469b367a01de7b699886e16720e86f900c9ee4ff2e45e7bd412dd754d761',
      ROOT/'experiments/v4160-two-leaf-offline/dual_aggregate_probe.py':'7f4efcc315682545d7ab3a8261f20a3fca59ae765c1cc5ceb7032a6c5be2a0b1',
      v.TOOL/'llvm-objcopy.exe':'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469'}
BASELINE_HASHES={
 'NOT-FLASHABLE-unplaced-c.o':'9583c6d3ce2e51117900db6bdf081add49e8d65c59e127933a70ad2c719013e8',
 'NOT-FLASHABLE-unplaced-cpp.o':'4cb54d0def34bb20c767b7c9db75c92fc49cf40e859e196163a54c8776be1c77',
 'NOT-FLASHABLE-candidate-aliases-c.o':'453c4af6fdd4956a7d3b0b982592881989649825c66d01800c08c4ff482cb388',
 'NOT-FLASHABLE-candidate-aliases-cpp.o':'402fa6b4aeb78667988b9ba7214c0cc9dcce65427ceac6120e805261b65431a3'}


def need(value,message):
    if not value: raise ValueError(message)


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_files(directory,pins):
    for path,expected in pins.items():
        need(digest(directory/path)==expected,'file identity: '+str(path))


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


def validate_graph(report):
    need(report.get('isolated_checks_passed') is True and report.get('passed') is False,'graph result')
    profiles={}
    for mode in ('c','cpp'):
        profile=report['profiles'][mode]
        row=profile['placed_observation']; candidate=row['cases']['candidate']; base=row['cases']['baseline']
        need(row['paired_sections_equal'] is True and row['direct_fragments']==85 and
             candidate['sections']==6364 and candidate['bytes']==76800 and
             candidate['bin_different_bytes']==0 and candidate['zero_pt_load'] is True and
             base['sections']==6364 and base['bytes']==76800 and
             base['bin_different_bytes']==0 and base['zero_pt_load'] is True and
             base['target_bytes']==['17150020034555378280','171500200355c5b18280','034535007115133515008280'] and
             candidate['target_bytes']==['17150020034555378280','171500200355c5b18280','034535007115133515008280'] and
             candidate['caller_jals']==['0x13af0 -> 0xab72','0x13a2e -> 0xb3da'] and
             base['third_callers']==candidate['third_callers']==['0x1094c -> 0x105c4','0x10be4 -> 0x105c4'] and
             candidate['placed_candidate_aliases_verified']==72 and
             candidate['undefined_without_witnesses']==['tsl9_ab72_data','tsl9_b3da_data','tsl9_boot_resident_40000'] and
             candidate['wrong_data_and_mutated_target_detected'] is True and
             candidate['placed_alias_mutation_detected'] is True and
             candidate['duplicate_placed_alias_detected'] is True and
             candidate['selected_nontarget_mutation_detected'] is True and
             candidate['third_target_mutation_detected'] is True and
             candidate['wrong_predicate_graph_detected'] is True and
             isinstance(candidate['wrong_predicate_different_bytes'],int) and
             not isinstance(candidate['wrong_predicate_different_bytes'],bool) and
             candidate['wrong_predicate_different_bytes']>0,'fresh triple graph mismatch '+mode)
        profiles[mode]={'sections':candidate['sections'],'bytes':candidate['bytes'],
                        'bin_different_bytes':candidate['bin_different_bytes'],
                        'zero_pt_load':candidate['zero_pt_load'],'targets':candidate['target_bytes'],
                        'callers':candidate['caller_jals'],'third_callers':candidate['third_callers'],
                        'wrong_predicate_different_bytes':candidate['wrong_predicate_different_bytes']}
    return profiles


def experiment():
    verify_files(Path('.'),PINS)
    for name,h in v.PINS.items(): need(digest(v.TOOL/name)==h,'compiler/linker identity '+name)
    need(graph.ab is ab and ab.d.owner is owner and graph.triple.d.owner is owner,'graph module binding')
    with tempfile.TemporaryDirectory(prefix='tsl9-triple-fresh-run-') as td:
        baseline=Path(td)/'stock'
        proc=subprocess.run([sys.executable,'-B',str(ROOT/'scripts/verify-source-aggregate.py'),
                             '--tool-dir',str(v.TOOL),'--out',str(baseline),'--compact-map'],
                            cwd=ROOT,capture_output=True,text=True,timeout=300)
        need(proc.returncode==0,'fresh stock gate: '+proc.stderr[-1000:])
        stock=json.loads(proc.stdout); validate_gate(stock); verify_files(baseline,BASELINE_HASHES)
        old=owner.BASELINE
        try:
            owner.BASELINE=baseline
            observed=graph.experiment()
        finally:
            owner.BASELINE=old
        profiles=validate_graph(observed)
        verify_files(Path('.'),PINS); verify_files(baseline,BASELINE_HASHES)
        for name,h in v.PINS.items(): need(digest(v.TOOL/name)==h,'compiler/linker changed '+name)
    return {'passed':False,'isolated_checks_passed':True,'stock_gate':stock,'profiles':profiles,
            'limitations':['fresh stock build does not integrate any of the three leaf candidates',
                           'graph uses assumed numeric witnesses and BIN-derived default bytes',
                           'source hashes do not prove previously imported module bytecode identity',
                           'compiler and transitive dependency closure and runtime ABI unverified',
                           'mutable BASELINE override is not safe for concurrent use in one process',
                           'unselected allocated sections are not semantically proved',
                           'no PT_LOAD: diagnostic is not firmware or flashable']}

def main():
    try:
        result=experiment(); print(json.dumps(result,indent=2))
        return 0 if result.get('isolated_checks_passed') is True and result.get('passed') is False else 1
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
        return 1

if __name__=='__main__':
    raise SystemExit(main())
