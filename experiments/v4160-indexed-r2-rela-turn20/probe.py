"""Offline indexed-r2 relocation observation; never execute the object."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OBJECT = ROOT / 'experiments/tsl9-feature-state-records/build/native-v1/c/unit.o'
R2 = Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
OBJECT_HASH = 'f777d0ba792de8c8c20767a2940bd3d16ecf03bbe47da8b1c1cdc95841eb1f07'
R2_HASH = 'cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tool_check(data):
    if digest(data) != R2_HASH or data[:2] != b'MZ' or len(data) < 64:
        raise ValueError('r2 hash or PE header mismatch')
    pos = struct.unpack_from('<I', data, 60)[0]
    if pos + 6 > len(data) or data[pos:pos+4] != b'PE\0\0' or struct.unpack_from('<H', data, pos+4)[0] != 0x8664:
        raise ValueError('r2 architecture mismatch')


def parse_output(raw):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError('duplicate JSON key')
            obj[key] = value
        return obj
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, list) or not data:
        raise ValueError('expected nonempty relocation array')
    for row in data:
        if not isinstance(row, dict) or type(row.get('ntype')) is not int or not isinstance(row.get('type'), str) or type(row.get('paddr')) is not int or not isinstance(row.get('name'), str):
            raise ValueError('unexpected r2 relocation schema')
    return data


def check_snapshots(original, source_after, temporary_after):
    if original != source_after or original != temporary_after or digest(original) != OBJECT_HASH:
        raise ValueError('object snapshot mismatch')


class SnapshotGuard:
    def __init__(self, original, tool_before, temp):
        self.original = original
        self.tool_before = tool_before
        self.temp = temp
        self.failure = None

    def check(self):
        if self.failure is not None:
            raise ValueError(self.failure)
        for name, path, expected in (('object', OBJECT, self.original),
                                     ('temporary object', self.temp, self.original),
                                     ('r2', R2, self.tool_before)):
            try:
                actual = path.read_bytes()
            except OSError:
                self.failure = name + ' snapshot unavailable'
                raise ValueError(self.failure) from None
            if digest(actual) != digest(expected):
                self.failure = name + ' snapshot mismatch'
                raise ValueError(self.failure)


def run():
    original = OBJECT.read_bytes()
    if len(original) != 22616 or digest(original) != OBJECT_HASH:
        raise ValueError('pinned object mismatch')
    tool_before = R2.read_bytes()
    tool_check(tool_before)
    with tempfile.TemporaryDirectory(prefix='r2-rela-') as directory:
        temp = Path(directory) / 'unit.o'
        temp.write_bytes(original)
        guard = SnapshotGuard(original, tool_before, temp)
        guard.check()
        env = {k: v for k, v in os.environ.items() if k.upper() in ('SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE', 'PATH', 'PATHEXT', 'TEMP', 'TMP')}
        env.update(HOME=directory, USERPROFILE=directory, R2_NOPLUGINS='1')
        results = {}
        for command in ('irj', 'iRj'):
            guard.check()
            try:
                proc = subprocess.run([str(R2), '-NN', '-2', '-q', '-c', command, str(temp)], cwd=directory, env=env, capture_output=True, timeout=60, check=True)
            finally:
                guard.check()
            guard.check()
            try:
                results[command] = parse_output(proc.stdout)
            finally:
                guard.check()
    records = []
    for row in results['irj']:
        records.append({'tool_ntype': row['ntype'], 'tool_type': row['type'], 'tool_paddr': row['paddr'], 'tool_symbol_name': row['name'], 'raw_relocation_offset': None, 'explicit_addend': None, 'relocation_section': None, 'tool_record': row})
    return {'passed': False, 'ok': False, 'independent_full_rela': False, 'object_sha256': digest(original), 'r2_sha256': digest(tool_before), 'r2_pe_machine': '0x8664', 'commands': ['irj', 'iRj'], 'command_outputs_equal': results['irj'] == results['iRj'], 'irj_count': len(records), 'iRj_count': len(results['iRj']), 'records': records, 'iRj_records': results['iRj'], 'limitations': ['paddr is the tool-reported physical address, not asserted to be raw r_offset', 'no explicit addend or relocation-section identity is exposed in the observed records', 'ntype is tool-reported; no independent ELF field or completeness verification', 'local executable pin only; dependent DLLs are not pinned']}


def main():
    try:
        result = run()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print('observation aborted: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
