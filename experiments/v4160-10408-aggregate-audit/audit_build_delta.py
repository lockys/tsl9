#!/usr/bin/env python3
"""Check saved 10408 manifest and build-script deltas; does not execute a build.

Only compares two already-existing trees. Neither tree is authenticated, and
matching stored text does not prove which flags any past compiler used. This
is not fresh-build, linker, target-execution, or integration evidence.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

LEAF = 'src/native/receive/eight_leaf_10408.c'
OWNER = 'src/native/receive/state_leaf_reads.c'
OWNER_SHA256 = '9b70d1a6fa87b0ede6b6ffae14ba2a949d8c7bc70711a4a8cd6fbfa6dec0f4d9'
DERIVED_SHA256 = '77de179c174f9bc97ab28bacb93ebc6d31040c00e8140d8d37a5d50188b918f5'
LEAF_SHA256 = '5ab82f376fca7c16e1226b16c277f1780d291ca2fbe53bcba9d2735376c5ef92'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def one_replace(text, old, new):
    need(text.count(old) == 1, 'expected script patch is not unique: ' + old)
    return text.replace(old, new)


def audit(seven, eight):
    old_bytes = (seven / 'src/source-build-manifest.json').read_bytes()
    new_bytes = (eight / 'src/source-build-manifest.json').read_bytes()
    original, actual = json.loads(old_bytes), json.loads(new_bytes)
    expected = copy.deepcopy(original)
    owners = [x for x in expected['files'] if x['destination'] == OWNER]
    units = [x for x in expected['native_units'] if x['curated_unit'] == OWNER]
    need(len(owners) == len(units) == 1, 'owner inventory')
    need(not any(x['destination'] == LEAF for x in expected['files']) and
         not any(x['curated_unit'] == LEAF for x in expected['native_units']), 'existing leaf')
    old_owner = sha((seven / OWNER).read_bytes())
    new_owner = sha((eight / OWNER).read_bytes())
    leaf = sha((eight / LEAF).read_bytes())
    need(owners[0]['sha256'] == old_owner == OWNER_SHA256, 'original owner hash')
    need(new_owner == DERIVED_SHA256 and leaf == LEAF_SHA256, 'candidate source identity')
    owners[0]['sha256'] = new_owner
    expected['files'].append({'destination': LEAF, 'sha256': leaf})
    expected['native_units'].append({'curated_unit': LEAF, 'name': 'state-leaf-10408',
                                     'profile': units[0]['profile']})
    need(actual == expected, 'unexpected manifest delta')
    support = (seven / 'scripts/source-build-support.py').read_text(encoding='utf-8')
    for old, new in ((sha(old_bytes), sha(new_bytes)),
                     ('len(files) != 180', 'len(files) != 181'),
                     ("len(data['native_units']) != 132", "len(data['native_units']) != 133"),
                     ("'src/native/receive/state_leaf_d754_gp.c') else []",
                      "'src/native/receive/state_leaf_d754_gp.c', '" + LEAF + "') else []")):
        support = one_replace(support, old, new)
    need(support == (eight / 'scripts/source-build-support.py').read_text(encoding='utf-8'),
         'unexpected source build support delta')
    aggregate = (seven / 'scripts/verify-source-aggregate.py').read_text(encoding='utf-8')
    aggregate = one_replace(aggregate, 'if len(objects) != 147:', 'if len(objects) != 148:')
    aggregate = one_replace(aggregate, "'d754_witness'))", "'d754_witness', 'tsl9_witness_10408'))")
    need(aggregate == (eight / 'scripts/verify-source-aggregate.py').read_text(encoding='utf-8'),
         'unexpected aggregate script delta')
    return sha(old_bytes), sha(new_bytes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seven', type=Path, required=True, help='seven-leaf saved tree')
    parser.add_argument('--eight', type=Path, required=True, help='eight-leaf saved tree')
    args = parser.parse_args()
    old, new = audit(args.seven, args.eight)
    print('PASS: manifest, profiles and exact build-script deltas', old, new)
    print('LIMIT: saved text only; no input authentication or proof of past compiler invocation')


if __name__ == '__main__':
    main()
