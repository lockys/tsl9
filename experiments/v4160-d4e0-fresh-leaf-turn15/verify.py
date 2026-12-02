#!/usr/bin/env python3
"""Disabled placeholder: no local or global verification is claimed."""
import json
import sys


def main():
    print(json.dumps({
        'passed': False,
        'local_checks_passed': False,
        'disabled': True,
        'reason': 'Same-session original/split/independent-leaf compilation, strict ELF relocation and linker witness checks are not implemented.',
    }, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
