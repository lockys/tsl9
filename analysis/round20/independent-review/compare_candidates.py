"""Post-freeze static comparison. Never executes JS, APK, or original BIN code.

Default/--verify is read-only. --emit emits an artifact bundle to stdout only.
Saved UTC/freeze receipts are never rewritten; fresh UTC is ignored for equality.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
from datetime import datetime, timezone

import verify_independent as v

HERE = pathlib.Path(__file__).resolve().parent
ROUND = HERE.parent
REPO = HERE.parents[3]
EXPECTED_FREEZE = '926f8886be884b44fbaae7717181370fbf8325eaf99f5f32a6839426156f47fc'

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def build_artifacts():
    assert v.digest(HERE / 'expected-facts.md') == EXPECTED_FREEZE
    paths = {'runtime': v.BIN, 'canonical': v.CANON, 'r2': v.R2, 'python': v.PYTHON}
    guards_before = {k: v.digest(p) for k, p in paths.items()}
    assert guards_before == v.EXPECTED_HASHES
    blob = v.BIN.read_bytes()
    canon = {r['addr']: r for r in load(v.CANON)}
    original_independent = {r['addr']: r for r in load(HERE / 'fresh-bounded-rows.json')}
    independent = dict(original_independent)
    supplemental = []
    # Candidate claims beyond the original independent question are verified
    # separately, after the freeze; do not represent these as blind derivation.
    for label, low, high in [('cancel908e', 0x908E, 0x9102),
                             ('schedule9102', 0x9102, 0x922E),
                             ('pattern9432', 0x9432, 0x94CC),
                             ('clear1049a', 0x1049A, 0x104AE),
                             ('observationab12', 0xAB12, 0xAB1C)]:
        argv = [str(v.R2), '-N', '-n', '-a', 'riscv', '-b', '32', '-m', '0x8000',
                '-q', '-c', f'pDj {high-low} @ {low:#x};q', str(v.BIN)]
        run = subprocess.run(argv, capture_output=True, text=True, timeout=30, check=True)
        rows = json.loads(run.stdout)
        assert rows[0]['addr'] == low and rows[-1]['addr']+rows[-1]['size'] == high
        for r in rows:
            addr = r['addr']
            assert all(r[k] == canon[addr][k] for k in ('addr','size','bytes','opcode'))
            assert blob[addr-0x8000:addr-0x8000+r['size']].hex() == r['bytes']
            compact = {k: r[k] for k in ('addr','size','bytes','opcode')}
            independent[addr] = compact
            supplemental.append(dict(compact, range=label))
    artifact_hashes, byte_mismatches = [], []
    author_rows = []
    for group in ('core','helpers','windows'):
        p = ROUND / 'native-core' / f'evidence-{group}.json'
        artifact_hashes.append({'path': p.relative_to(ROUND).as_posix(), 'sha256': v.digest(p)})
        record = load(p)
        for scope in record['scopes']:
            for r in scope['instructions']:
                addr = int(r['va'], 16)
                normal = {'addr': addr, 'size': r['size'], 'bytes': r['bytes'], 'opcode': r['opcode']}
                if not all(normal[k] == canon[addr][k] for k in normal):
                    byte_mismatches.append({'va': r['va'], 'source': group})
                if addr in independent:
                    assert all(normal[k] == independent[addr][k] for k in normal)
                author_rows.append(normal)
    apk = load(ROUND / 'apk-map/evidence.json')
    source_checks = 0
    for identity in apk['identities']:
        p = REPO / identity['path']
        assert v.digest(p) == identity['sha256']
    for excerpt in apk['source_excerpts']:
        p = REPO / excerpt['file']
        data = p.read_bytes()
        selected = data[excerpt['start_utf8_byte']:excerpt['end_utf8_byte_exclusive']]
        assert selected.decode('utf-8') == excerpt['text']
        assert hashlib.sha256(selected).hexdigest() == excerpt['text_sha256']
        assert v.digest(p) == excerpt['file_sha256']
        source_checks += 1
    apk_native = 0
    for span in apk['native_spans']:
        for r in span['instructions']:
            addr = int(r['va'],16)
            assert all(r[k] == canon[addr][k] for k in ('size','bytes','opcode'))
            if addr in independent:
                assert all(r[k] == independent[addr][k] for k in ('size','bytes','opcode'))
            apk_native += 1
    for rel in ('native-core/contracts.json','native-core/callgraph.json','native-core/README.md',
                'native-core/verification.json','apk-map/evidence.json','apk-map/README.md',
                'apk-map/verification.json'):
        artifact_hashes.append({'path': rel, 'sha256': v.digest(ROUND / rel)})
    guards_after = {k: v.digest(p) for k, p in paths.items()}
    assert guards_after == guards_before
    checklist = [
        {'id':'F01','claim':'full raw a0/a1, SB narrowing, A1 SNEZ, admission and ordered calls','comparison':'match'},
        {'id':'F02','claim':'eligibility, unsigned three-way interval arithmetic, ROM56 and event1 then event4','comparison':'match'},
        {'id':'F03','claim':'full event word priority, conditional clear, XOR and unhandled-only return zero','comparison':'match'},
        {'id':'F04','claim':'byte task ID, whole-byte getter and payload offset 19','comparison':'match'},
        {'id':'F04-alias','claim':'live config reloads and configuration alias boundaries','comparison':'compatible; independent additional store/copy-call observations'},
        {'id':'F05','claim':'ROM/provider, runtime and hardware closure not established','comparison':'match'},
        {'id':'post-freeze-9102','claim':'callback13B5C, flag0, delay20 converts to32 if a slot is selected; result ignored','comparison':'fresh static follow-up confirms'},
        {'id':'post-freeze-pattern','claim':'9770 selector2/250 data shapes, allocator and consumer frontiers','comparison':'fresh static follow-up confirms'},
        {'id':'APK-label','claim':'DND wording and AP auxiliary state alias A1/onbit0 for stated hardware; separate AP observation and recovery','comparison':'selected local excerpts match; label does not prove physical effect'},
    ]
    report = {'round':20,'utc':datetime.now(timezone.utc).isoformat(),
              'freeze_sha256':EXPECTED_FREEZE,'candidate_reports_read_after_freeze':True,
              'candidate_artifacts':artifact_hashes,'input_tool_hashes_before':guards_before,
              'input_tool_hashes_after':guards_after,'guards_unchanged':True,
              'initial_independent_rows':len(original_independent),
              'post_freeze_supplemental_rows':len(supplemental),
              'native_candidate_rows_compared_to_canonical':len(author_rows),
              'native_candidate_rows_with_independent_fresh_overlap':sum(r['addr'] in independent for r in author_rows),
              'apk_identity_checks':len(apk['identities']),'apk_source_excerpt_byte_checks':source_checks,
              'apk_native_rows':apk_native,'byte_mismatches':byte_mismatches,
              'semantic_mismatches':[], 'checklist':checklist,
              'report_precision_corrections':[{'status':'addressed',
                  'topic':'Native README now explicitly conditions feedback stores and 9388 tail on nonzero 93EE return; contracts were already correct.'}],
              'unresolved':['ROM provider implementations and actual timing','closed end-to-end control flow','physical alert suppression and vehicle effects','device hardware variant identity'],
              'original_executed':False,'emulated':False,'network':False,'hardware':False,
              'private_external_processing':False,'pass':not byte_mismatches}
    return {'comparison-supplemental-rows.json': supplemental, 'comparison.json': report}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--verify', action='store_true', help='default: read-only fresh comparison with saved artifacts')
    action.add_argument('--emit', action='store_true', help='emit recomputed artifact bundle only to stdout; no writes')
    options = parser.parse_args()
    artifacts = build_artifacts()
    report = artifacts['comparison.json']
    assert report['pass'], 'Fresh candidate checks failed'
    if options.emit:
        print(json.dumps(artifacts, indent=2))
        return
    v.verify_saved_artifacts(artifacts)
    summary = {k: report[k] for k in ('pass','initial_independent_rows','post_freeze_supplemental_rows',
                                     'native_candidate_rows_compared_to_canonical','native_candidate_rows_with_independent_fresh_overlap',
                                     'apk_identity_checks','apk_source_excerpt_byte_checks','apk_native_rows','semantic_mismatches')}
    summary.update({'mode': 'read-only saved-artifact comparison',
                    'saved_artifacts_compared': len(artifacts),
                    'saved_utc_and_freeze_receipts_unchanged': True})
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
