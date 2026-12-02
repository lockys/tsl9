"""Offline snapshot handoff; not an updater and not flash authorization.

Use the returned bytes directly, never reopen the replacement path. The four
reads are not an atomic filesystem snapshot and pins do not establish origin.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    'ota_offline_contract', Path(__file__).with_name('check-ota-byte-identical-offline.py'))
_contract = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_contract)


def verify_and_read(boot, reference, replacement, resident):
    """Return immutable verified replacement bytes, or raise without returning bytes.

    Paths are read once into private snapshots; validation and the returned value
    use those exact snapshots. Filesystem errors and contract errors propagate.
    """
    snapshots = tuple(Path(path).read_bytes() for path in
                      (boot, reference, replacement, resident))
    _contract.check(*snapshots)
    return snapshots[2]
