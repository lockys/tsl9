"""Execute the unmodified frozen entry's actual code-view input gate in isolation.

This is not a full extension replay. The parent performs that after deployment.
No firmware execution or original project writes occur.
"""
from pathlib import Path
import ast, copy, hashlib, json, sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
PROJECT = W / 'experiments/tsl9-v4160-startup'
SHA = lambda b: hashlib.sha256(b).hexdigest()

def check(plan, cfg):
    entry = PROJECT / 'verify-data-anchor-extension.py'
    source = entry.read_bytes()
    assert SHA(source) == '53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe'
    tree = ast.parse(source)
    blocks = [n for n in ast.walk(tree) if isinstance(n, ast.For)
              and isinstance(n.iter, ast.Call) and isinstance(n.iter.func, ast.Attribute)
              and isinstance(n.iter.func.value, ast.Name) and n.iter.func.value.id == 'plan'
              and n.iter.func.attr == 'get' and n.iter.args
              and isinstance(n.iter.args[0], ast.Constant)
              and n.iter.args[0].value == 'existing_code_views']
    assert len(blocks) == 1
    block = blocks[0]
    executable = compile(ast.fix_missing_locations(ast.Module(body=[block], type_ignores=[])), str(entry), 'exec')
    old_cfg_path = PROJECT / 'evidence/conditional-runtime-cfg.json'
    old_cfg_raw = old_cfg_path.read_bytes()
    assert SHA(old_cfg_raw) == 'ab1fd505f1e6de0e76d1cc27a5ee2e09c4492bd2cf8573c4941400bd42f42c08'
    base = json.loads(Path(cfg['baseline_receipt']).read_text())
    raw = Path(cfg['source']['path']).read_bytes()
    def need(condition, reason):
        assert condition, reason
    def evaluate(candidate):
        namespace = dict(plan=candidate, old_storage=base['allocations'], code_views={},
                         cfg_docs={'conditional-runtime': ({'cfg_sha256': SHA(old_cfg_raw)}, json.loads(old_cfg_raw))},
                         raw=raw, need=need)
        exec(executable, namespace)
        return namespace['code_views']
    result = evaluate(plan)
    assert set(result) == {'__tsl9v4160_existing_code_13b4c'}
    negatives = []
    for tag, field, value in [('missing_elf_type_v1_schema', 'elf_type', None),
                              ('FUNC_promotion', 'elf_type', 2),
                              ('false_boundary_owner', 'boundary_root_originalVA', 0x13cdc)]:
        bad = copy.deepcopy(plan)
        if value is None:
            del bad['existing_code_views'][0][field]
        else:
            bad['existing_code_views'][0][field] = value
        try:
            evaluate(bad)
        except (AssertionError, KeyError, StopIteration) as exc:
            negatives.append(dict(case=tag, rejected=True, exception=type(exc).__name__, reason=str(exc)))
        else:
            raise AssertionError('Frozen schema negative accepted: ' + tag)
    return dict(schema='ID2966-OTA-native-v2-frozen-code-view-input-contract-v1', passed=True,
                frozen_entry_sha256=SHA(source), extracted_gate_first_line=block.lineno,
                extracted_gate_last_line=block.end_lineno, actual_gate_AST_executed=True,
                exact_views=result, schema_negatives=negatives,
                full_extension_replay_performed=False, ROOT_written=False, D_written=False,
                network=False, target_execution=False, emulation=False)

if __name__ == '__main__':
    result = check(json.loads((HERE/'plan.json').read_text()), json.loads((HERE/'cfg-proof.json').read_text()))
    (HERE/'frozen-schema-check.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(passed=True, actual_frozen_gate=True, schema_negatives=len(result['schema_negatives']))))
