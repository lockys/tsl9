#!/usr/bin/env python3
"""Joint dependency/actual-object narrow check; not an integration approval."""
import json
import sys

sys.dont_write_bytecode = True
import closure

REFERENCE = bytes.fromhex('034535007115133515008280')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_triple(actual, helper, raw):
    require(set(raw) == {'original', 'split', 'leaf'}, 'object inventory')
    obj = {k: helper.inspect(v) for k, v in raw.items()}
    for kind, item in obj.items():
        helper.check_target(item, kind, REFERENCE)
        require(item['addrsig']['link'] == item['symtab_index'], 'addrsig sh_link')
    a, b, leaf = (obj[k] for k in ('original', 'split', 'leaf'))
    require(actual.semantic_sections(a) == actual.semantic_sections(b), 'sections')
    require(actual.checked_section_header_inventory(a) == actual.checked_section_header_inventory(b), 'section headers')
    require(actual.relocation_header_inventory(a) == actual.relocation_header_inventory(b), 'relocation headers')
    rows = actual.relocation_rows(a)
    require(rows == actual.relocation_rows(b), 'relocations')
    incoming = [r[:4] for r in rows if r[4] == (actual.NAME,)]
    require(sorted(incoming) == sorted([
        ('.text.tsl9_feature_external_10944', 8, 23, 0),
        ('.text.tsl9_feature_state_records_block_10bde', 6, 23, 0),
    ]), 'incoming relocations')
    require(actual.non_target_symbols(a, True) == actual.non_target_symbols(b, True), 'symbols')
    require(not actual.unexpected_target_section_symbols(a) and not actual.unexpected_target_section_symbols(b), 'target section symbols')
    sa, sb, sl = (actual.sig_identities(x) for x in (a, b, leaf))
    require(sa.count((actual.NAME,)) == 1 and [x for x in sa if x != (actual.NAME,)] == sb, 'owner addrsig')
    require(sl == [(actual.NAME,)], 'leaf addrsig')
    return {'object_sha256': {k: v['sha256'] for k, v in obj.items()},
            'addrsig_links': {k: {'link': v['addrsig']['link'], 'symtab': v['symtab_index'], 'count': len(v['addrsig']['entries'])} for k, v in obj.items()},
            'incoming': incoming}


def run():
    actual = closure.load(closure.ACTUAL)
    helper = actual.load_helper()
    objects = {}
    original_compile = closure.compile_object
    def capture(argv, cwd, out):
        result = original_compile(argv, cwd, out)
        key = (out.parent.parent.name, out.parent.name)
        require(key not in objects, 'duplicate object')
        objects[key] = out.read_bytes()
        return result
    closure.compile_object = capture
    try:
        dependencies = closure.survey()
    finally:
        closure.compile_object = original_compile
    require(set(objects) == {(lang, kind) for lang in ('c', 'cpp') for kind in ('original', 'split', 'leaf')}, 'six object inventory')
    results = {}
    for lang in ('c', 'cpp'):
        triple = {kind: objects[(lang, kind)] for kind in ('original', 'split', 'leaf')}
        results[lang] = check_triple(actual, helper, triple)
        for case in dependencies['cases']:
            if case['language'] == lang:
                require(results[lang]['object_sha256'][case['case']] == case['object_sha256'], 'captured object hash')
    return {'status': 'NARROW_CHECK_PASS', 'cases': results, 'dependency_survey': dependencies,
            'limitations': ['Not ABI, final link, image or integration approval.', 'Compiler, parser, Python, environment and local pin provenance are not established.', 'See dependency survey limitations and REAL-CONTRACT-GAP.md.']}


def main():
    try:
        report = run()
        code = 0
    except Exception as exc:
        report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'error_type': type(exc).__name__, 'error': str(exc)}
        code = 1
    print(json.dumps(report, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
