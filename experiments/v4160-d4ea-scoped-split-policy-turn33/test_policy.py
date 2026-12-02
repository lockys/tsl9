import copy
import itertools
import unittest

import policy


class ProposalTests(unittest.TestCase):
    def test_fixed_facts_only(self):
        facts = copy.deepcopy(policy.FACTS)
        self.assertTrue(policy.evaluate(facts)["bounded"])
        for key in facts:
            changed = copy.deepcopy(facts)
            del changed[key]
            self.assertFalse(policy.evaluate(changed)["bounded"], key)
        for path, replacement in [
            (("inputs", "origin"), "src/native/receive/state_leaf_reads.c"),
            (("inputs", "curated_sha256"), "0" * 64),
            (("inputs", "replacements"), ["split"]),
            (("target", "symbol"), "tsl9_state_leaf_entry_d4e0"),
            (("target", "section"), ".text.other"),
            (("diagnostic_witness", "provenance"), "proven"),
        ]:
            changed = copy.deepcopy(facts)
            changed[path[0]][path[1]] = replacement
            self.assertFalse(policy.evaluate(changed)["bounded"], path)
        changed = copy.deepcopy(facts)
        changed["target"]["extra"] = True
        self.assertFalse(policy.evaluate(changed)["bounded"])
        changed = copy.deepcopy(facts)
        changed["prerequisites_before_any_policy_change"].reverse()
        self.assertFalse(policy.evaluate(changed)["bounded"])
        self.assertFalse(policy.evaluate(None)["bounded"])

    def test_fabricated_evidence_never_authorizes(self):
        # Each component is absent, reports failure, or claims success. These
        # are fabricated dictionaries, not fresh receipts or proof.
        names = ("tool_provenance", "full_relocations", "complete_callers", "complete_bytes")
        for states in itertools.product((None, False, True), repeat=len(names)):
            evidence = {name: {"passed": state, "receipt": "fabricated"}
                        for name, state in zip(names, states) if state is not None}
            result = policy.evaluate(copy.deepcopy(policy.FACTS), evidence)
            self.assertTrue(result["bounded"], states)
            self.assertIs(result["allowed"], False, states)
            self.assertIs(result["passed"], False, states)
            self.assertIs(result["inferred_equivalence"], False, states)
            self.assertEqual(result["policy_effect"], "none")
        self.assertIs(policy.evaluate({}, {"passed": True})["allowed"], False)


if __name__ == "__main__":
    unittest.main()
