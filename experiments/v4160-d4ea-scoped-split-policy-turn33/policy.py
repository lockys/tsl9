"""Offline declarative proposal; this is not a guard or an evidence verifier."""
import copy
import json
import sys

FACTS = {
    "unit": "state-leaf-reads",
    "profile": "queue-consumer-a0-a5",
    "inputs": {
        "origin": "experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c",
        "curated": "src/native/receive/state_leaf_reads.c",
        "origin_sha256": "28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487",
        "curated_sha256": "28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487",
        "replacements": [],
    },
    "target": {
        "symbol": "tsl9_state_leaf_entry_d4ea",
        "section": ".text.tsl9_state_leaf_entry_d4ea",
        "reference_window": "17f5ff1f0355c5a78280",
        "address": "0xd4ea",
    },
    "diagnostic_witness": {
        "source": "experiments/v4160-d4ea-pic-pure-c-turn30/leaf.c",
        "provenance": "unresolved",
        "status": "diagnostic-only",
    },
    "baseline": "preserve ordinary per-unit origin/curated source and object checks in C and C++",
    "prerequisites_before_any_policy_change": [
        "fresh indexed tool and input provenance",
        "complete allocated sections and bytes",
        "full relocation comparison and resolution",
        "complete caller inventory and resolution",
        "preserve ordinary per-unit baseline for all unaffected units",
    ],
}


def exact(actual, expected):
    """Type-strict, closed-world comparison, including nested keys and order."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            exact(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            exact(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def evaluate(facts, evidence=None):
    # Untrusted evidence is deliberately not interpreted as proof or approval.
    return {
        "bounded": exact(facts, FACTS),
        "allowed": False,
        "passed": False,
        "inferred_equivalence": False,
        "policy_effect": "none",
        "evidence_status": "not evaluated; prerequisites remain unproven",
    }


def main():
    report = evaluate(copy.deepcopy(FACTS))
    report["proposal"] = copy.deepcopy(FACTS)
    print(json.dumps(report, indent=2))
    return 1


if __name__ == "__main__":
    sys.exit(main())
