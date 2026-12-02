import ast
import copy
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import proof

SCRIPT = Path(__file__).with_name('proof.py')

def ast_equal_statement(node, text):
    return proof.ast_equal(node, ast.parse(text).body[0])

class FailClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = ast.parse(proof.pinned(proof.SNAP, proof.SNAP_PIN))
        cls.raw = proof.pinned(proof.TREE / 'scripts/source-build-support.py',
                               proof.PINS['scripts/source-build-support.py'])
        cls.old, cls.new = proof.extract_support_pair(cls.snap)
        cls.candidate = proof.once(cls.raw, cls.old, cls.new, 'test')
        prep = ast.parse(proof.pinned(proof.PREP, proof.PREP_PIN))
        _, cls.neighbor, cls.source_old, cls.source_new, cls.between = proof.source_literals(prep)
        cls.source = proof.eight_source(prep)
        cls.source_candidate = proof.once(cls.source, cls.source_old, cls.source_new, 'test')
        cls.leaf = proof.literal_assign(prep, 'LEAF')
        cls.literals = proof.manifest_literals(proof.manifest_edit_ast(cls.snap), prep)
        cls.manifest_raw = proof.pinned(proof.TREE / 'src/source-build-manifest.json',
                                        proof.PINS['src/source-build-manifest.json'])
        cls.manifest = proof.strict(cls.manifest_raw)

    def test_real_pair_and_delta(self):
        self.assertIn(proof.EIGHT.encode(), self.old)
        self.assertIn(proof.LEAF.encode(), self.new)
        proof.validate_support(self.raw, self.candidate)

    def test_missing_and_duplicate_anchor(self):
        for raw in (self.raw.replace(self.old, b'missing'), self.raw + b'\n# ' + self.old):
            with self.subTest(count=raw.count(self.old)):
                with self.assertRaisesRegex(ValueError, 'replacement count'):
                    proof.once(raw, self.old, self.new, 'test')

    def test_non_tuple_injection(self):
        altered = self.raw + b'\ninjected = ' + repr(proof.LEAF).encode() + b'\n'
        with self.assertRaisesRegex(ValueError, 'support AST delta'):
            proof.validate_support(self.raw, altered)

    def test_extra_ast_change(self):
        altered = self.candidate.replace(b"variant != 'curated'", b"variant == 'curated'")
        self.assertNotEqual(altered, self.candidate)
        with self.assertRaisesRegex(ValueError, 'support AST delta'):
            proof.validate_support(self.raw, altered)

    def test_source_real_and_mutations(self):
        def validate(raw, candidate):
            proof.validate_source(raw, candidate, self.source_old, self.source_new,
                                  self.between, self.neighbor)
        validate(self.source, self.source_candidate)
        for raw in (self.source.replace(self.source_old, b'missing'),
                    self.source + self.source_old):
            with self.subTest(count=raw.count(self.source_old)):
                with self.assertRaisesRegex(ValueError, 'replacement count: nine source block'):
                    validate(raw, self.source_candidate)
        raw = self.source.replace(self.source_old + self.between + self.neighbor,
                                  self.source_old + b'\n' + self.between + self.neighbor)
        self.assertNotEqual(raw, self.source)
        with self.assertRaisesRegex(ValueError, '^source adjacency$'):
            validate(raw, proof.once(raw, self.source_old, self.source_new, 'test'))
        with self.assertRaisesRegex(ValueError, '^candidate extra source changes$'):
            validate(self.source, self.source_candidate + b'\n/* mutation */\n')
        with self.assertRaisesRegex(ValueError, '^candidate adjacency$'):
            validate(self.source, self.source_candidate.replace(self.source_new + self.between,
                                                                self.source_new + b'\n' + self.between))

    def test_manifest_model_and_mutations(self):
        proof.manifest_edit_ast(self.snap)
        def make(raw):
            return proof.manifest_candidate(raw, self.source, self.source_candidate, self.leaf)
        candidate = make(self.manifest_raw)
        interpreted = proof.interpret_manifest_block(self.manifest_raw, self.source, self.source_candidate, self.leaf, self.literals)
        self.assertEqual(candidate, interpreted)
        proof.validate_manifest(self.manifest_raw, interpreted, self.source, self.source_candidate, self.leaf)
        with self.assertRaisesRegex(ValueError, '^manifest source mismatch$'):
            proof.interpret_manifest_block(self.manifest_raw, b'wrong', self.source_candidate, self.leaf, self.literals)
        with self.assertRaisesRegex(ValueError, '^manifest semantic delta$'):
            proof.validate_manifest(self.manifest_raw, interpreted, self.source, self.source_candidate, b'wrong')
        parent = next(i for i, u in enumerate(self.manifest['native_units']) if u['curated_unit'] == proof.SOURCE)
        cases = []
        m = copy.deepcopy(self.manifest); m['native_units'].append(copy.deepcopy(m['native_units'][parent])); cases.append((m, 'unique parent unit'))
        m = copy.deepcopy(self.manifest); del m['native_units'][parent]; cases.append((m, 'unique parent unit'))
        m = copy.deepcopy(self.manifest); m['native_units'][0]['name'] = 'state-leaf-10402'; cases.append((m, 'leaf name collision'))
        m = copy.deepcopy(self.manifest); m['native_units'][parent]['profile'] = 'bad'; cases.append((m, 'parent profile'))
        m = copy.deepcopy(self.manifest); next(x for x in m['files'] if x['destination'] == proof.SOURCE)['sha256'] = 'bad'; cases.append((m, 'parent source hash'))
        m = copy.deepcopy(self.manifest); m['native_units'].append({'curated_unit': proof.LEAF}); cases.append((m, 'leaf unit collision'))
        m = copy.deepcopy(self.manifest); m['files'].append({'destination': proof.LEAF}); cases.append((m, 'leaf file collision'))
        for m, cause in cases:
            with self.subTest(cause=cause), self.assertRaisesRegex(ValueError, '^' + cause + '$'):
                make(json.dumps(m).encode())
        for mutate in ('unit', 'leaf', 'source', 'other'):
            altered = copy.deepcopy(candidate)
            if mutate == 'unit': altered['native_units'].append({'name': 'unexpected'})
            if mutate == 'leaf': altered['files'][-1]['sha256'] = proof.sha(b'unexpected')
            if mutate == 'source': next(x for x in altered['files'] if x['destination'] == proof.SOURCE)['sha256'] = 'bad'
            if mutate == 'other': altered['native_units'][0]['name'] = 'unexpected'
            with self.subTest(mutate=mutate), self.assertRaisesRegex(ValueError, '^manifest semantic delta$'):
                proof.validate_manifest(self.manifest_raw, altered, self.source, self.source_candidate, self.leaf)
        altered_snap = ast.parse(ast.unparse(self.snap).replace("'state-leaf-10402'", "'wrong'"))
        with self.assertRaisesRegex(ValueError, '^manifest AST edit:'):
            proof.manifest_edit_ast(altered_snap)

    def test_attempt_manifest_mutations_remain_unverified(self):
        # Exercise main with mutated copies of the real pinned AST; bypass only
        # the snapshot byte pin so the fragment check sees each mutation.
        for mutation in ('selector', 'duplicate', 'name', 'profile', 'extra', 'reorder', 'missing', 'write'):
            snap = copy.deepcopy(self.snap)
            block = next(n.body for n in ast.walk(snap) if hasattr(n, 'body') and
                         isinstance(n.body, list) and any(
                             isinstance(s, ast.Assign) and any(
                                 isinstance(t, ast.Name) and t.id == 'files' for t in s.targets)
                             for s in n.body))
            index = next(i for i, s in enumerate(block) if isinstance(s, ast.Assign) and
                         any(isinstance(t, ast.Name) and t.id == 'files' for t in s.targets))
            if mutation == 'selector':
                block[index].value.generators[0].ifs[0].comparators[0].attr = 'OTHER_SOURCE'
            elif mutation == 'duplicate':
                block.insert(0, copy.deepcopy(block[index]))
            else:
                append = next(i for i, s in enumerate(block) if ast_equal_statement(
                    s, "m['files'].append({'destination': prep.LEAF_PATH, 'sha256': sha(prep.LEAF)})"))
                if mutation == 'extra':
                    block.insert(append + 1, ast.parse("m['files'].clear()").body[0])
                elif mutation == 'reorder':
                    block[append], block[append + 1] = block[append + 1], block[append]
                elif mutation == 'profile':
                    block[append + 1].value.args[0].values[2] = ast.Constant(value='wrong')
                elif mutation == 'name':
                    block[append + 1].value.args[0].values[1] = ast.Constant(value='wrong')
                elif mutation == 'missing':
                    del block[append]
                else:
                    write = next(i for i, s in enumerate(block) if ast_equal_statement(s, 'mfpath.write_bytes(new_manifest)'))
                    block[write] = ast.parse('mfpath.write_bytes(old_manifest)').body[0]
            reason = ('manifest AST edit: extra direct manifest reference' if mutation == 'duplicate'
                      else 'manifest AST edit: block policy')
            with self.subTest(guard=mutation), self.assertRaisesRegex(ValueError, '^' + reason + '$'):
                proof.manifest_edit_ast(snap)
            original_pinned = proof.pinned
            def pinned(path, digest):
                return ast.unparse(snap).encode() if path == proof.SNAP else original_pinned(path, digest)
            output = io.StringIO()
            with self.subTest(mutation=mutation), mock.patch.object(proof, 'pinned', side_effect=pinned), contextlib.redirect_stdout(output):
                self.assertEqual(proof.main(), 1)
                result = json.loads(output.getvalue())
                self.assertFalse(result['attempt_manifest_ast_fully_verified'])
                self.assertFalse(result['passed'])
                self.assertEqual(result['reason'], reason)
                self.assertNotIn('manifest_edit_model_check_passed', result)

    def test_direct_reference_and_selector_outside_block(self):
        for code, reason in (("other = m['files']", 'extra direct manifest reference'),
                             ("units = [x for x in other]", 'extra direct selector')):
            snap = copy.deepcopy(self.snap)
            snap.body.append(ast.parse(code).body[0])
            with self.subTest(code=code), self.assertRaisesRegex(
                    ValueError, '^manifest AST edit: ' + reason + '$'):
                proof.manifest_edit_ast(snap)

    def test_extra_direct_selector_uses_after_block(self):
        for code in ("for x in files: x['sha256'] = 'bad'",
                     "for x in units: x['profile'] = 'bad'",
                     "files[0]['sha256'] = 'bad'",
                     "units[0]['profile'] = 'bad'",
                     'alias = files', 'alias = units',
                     'files = []', 'units = []'):
            snap = copy.deepcopy(self.snap)
            matched = proof.manifest_edit_ast(snap)
            body = next(n.body for n in ast.walk(snap) if hasattr(n, 'body') and
                        isinstance(n.body, list) and any(s is matched[-1] for s in n.body))
            index = next(i for i, s in enumerate(body) if s is matched[-1])
            body.insert(index + 1, ast.parse(code).body[0])
            with self.subTest(code=code), self.assertRaisesRegex(
                    ValueError, '^manifest AST edit: extra direct selector reference$'):
                proof.manifest_edit_ast(snap)

    def test_old_pin_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'support.py'
            path.write_bytes(self.raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                proof.pinned(path, proof.PINS['scripts/source-build-support.py'])

    def test_reject_dynamic_expression(self):
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            proof.static_string(ast.parse("danger()", mode='eval').body)

    def test_normal_and_optimized(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, '-B', str(SCRIPT)], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertFalse(result['passed'])
                self.assertFalse(result['model_checks_passed'])
                self.assertTrue(result['support_gp_ast_check_passed'])
                self.assertTrue(result['source_frame_check_passed'])
                self.assertTrue(result['manifest_model_self_consistency'])
                self.assertFalse(result['attempt_manifest_ast_fully_verified'])
                self.assertFalse(result['direct_selector_closure_verified'])
                self.assertTrue(result['manifest_block_semantic_check_passed'])
                self.assertNotIn('manifest_edit_model_check_passed', result)
                self.assertIn('Incomplete', result['reason'])

if __name__ == '__main__': unittest.main()
