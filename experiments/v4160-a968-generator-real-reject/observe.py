#!/usr/bin/env python3
"""Disabled observation: the generator's executable import closure is untrusted."""
import json
import sys


REASON = ('observation disabled: executable import closure is not pinned and '
          'safely isolated; no generator was run')


def run():
    # Do not load the input driver/model or start any child interpreter until
    # the entire executable import closure can be verified and isolated.
    raise RuntimeError(REASON)


def main():
    try:
        run()
    except Exception as exc:
        print(json.dumps({'passed': False, 'approved': False,
                          'reason': 'observation incomplete: ' + str(exc)}))
        return 1
    # Even an eventual successful observation is not approval.
    print(json.dumps({'passed': False, 'approved': False,
                      'reason': 'observation is not candidate approval'}))
    return 1


if __name__ == '__main__':
    sys.exit(main())
