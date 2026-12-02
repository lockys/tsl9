"""Execute pinned upstream tests and their dependencies from source bytes, no pyc."""
import hashlib
from pathlib import Path
import sys
import types
import unittest

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
integrity=types.ModuleType('b0b0_suite_integrity')
integrity.__file__=str(HERE/'test_real.py')
sys.modules[integrity.__name__]=integrity
exec(compile((HERE/'test_real.py').read_bytes(), integrity.__file__, 'exec'), integrity.__dict__)

EXPECTED={
    'pcrel': ['pinned_pcrel_tests.PairTests.'+name for name in (
        'test_original_evidence', 'test_all_immediates_and_preservation',
        'test_rounding_and_wrap', 'test_anchor_not_low_pc', 'test_invalid_opcodes_and_words')],
    'evidence': ['pinned_evidence_tests.Tests.'+name for name in (
        'test_synthetic_positive', 'test_negative_matrix', 'test_narrow_format_mutations',
        'test_duplicate_type51_at_each_selected_offset', 'test_hi_addend_is_preserved',
        'test_optional_local_evidence', 'test_pin_rejects_mismatch_and_missing')],
}

def load(path,digest,name):
    data=(ROOT/path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest: raise ValueError('hash mismatch: '+path)
    mod=types.ModuleType(name);mod.__file__=str(ROOT/path)
    sys.modules[name]=mod
    exec(compile(data,mod.__file__,'exec'),mod.__dict__)
    return mod

def main():
    entries=[('experiments/v4160-pcrel-lo12s-isolated/pcrel.py','b8e382e5a84e9cbc9e1cf4117b54c0105d4eb6fd8ba44775a414a010454a29c7','pcrel','experiments/v4160-pcrel-lo12s-isolated/test_pcrel.py','4a7ffba8e3ebcd802de37b5ad1196326b9f015d480c5966e7af515aa563afb1d',5),('experiments/v4160-lo12s-anchor-evidence/evidence.py','a100fdaa45cf33ba38bef3e72d5ff9ab1a342225affbd18099bd407c6989e21f','evidence','experiments/v4160-lo12s-anchor-evidence/test_evidence.py','8f9b0854370e457da77fc4dcfd0da59ec1ef3ab76307ae55044815150e2404f5',7)]
    ok=True
    for src,sha,name,test,thash,count in entries:
        load(src,sha,name)
        m=load(test,thash,'pinned_'+name+'_tests')
        result=unittest.TextTestRunner(verbosity=2, resultclass=integrity.IdentityResult).run(unittest.defaultTestLoader.loadTestsFromModule(m))
        print(name,'tests:',result.testsRun,'skipped:',len(result.skipped),flush=True)
        ok=ok and len(EXPECTED[name])==count and integrity.suite_ok(result, EXPECTED[name])
    return 0 if ok else 1
if __name__=='__main__':sys.exit(main())
