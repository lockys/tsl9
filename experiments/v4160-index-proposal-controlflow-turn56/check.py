"""Read-only pinned textual control-flow template audit; not a PowerShell parser."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'v4160-tool-index-crlf-proposal-turn55'
spec = importlib.util.spec_from_file_location('prior_check', PRIOR / 'check.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)

PINS = {
    'checker.py': 'a383b5905c2cc3961da7feff472bd22e6057897e1f87d67f88283ae17f0ce5e2',
    'proposal.patch': 'bd8165c4cd22c09318f5ccaff030278c24736d26a2e16d292ed6575c4827596a',
    prior.NAMES[0]: '90b23fd17680349f6d14053835b6936bbb81e32b103725953e8ceb4654324eda',
    prior.NAMES[1]: '2439a5f12a5bfc1d7daf24e3371bd46773c70518d97359377ef0796379c1d236',
}
PROJECTED = {
    prior.NAMES[0]: '1416d5aa2a712e9f62cf274b77e0b9ed18cd29437ef2c7fed0ac35153444fb72',
    prior.NAMES[1]: 'd77514954ffe63209a058e46d6badfe481e582178b9f6bdf517ed06763b9cd40',
}


def templates(projection):
    lib, refresh = (projection[n] for n in prior.NAMES)
    required = (
        (lib, b'Version = if ($NoVersion) { $null } else { Get-ReverseToolVersion -Spec $spec }'),
        (lib, b'$capabilityState = if ($NoCapabilityProbes) { $null } else { Get-ReverseCapabilityState -Name $name }'),
        (refresh, b'foreach ($capName in $(if ($NoCapabilityProbes) { @() } else { $capabilityNames })) {\r\n    $state = Get-ReverseCapabilityState -Name $capName'),
        (lib, b"if ($definition.Name -notin @('clang', 'ld.lld')) {\r\n                        Add-ReverseProcessPath -Path (Split-Path -Path $candidate.Value -Parent)\r\n                    }"),
        (refresh, b'$reports = @(Get-ReverseToolReport -NoVersion:$NoVersion -NoCapabilityProbes:$NoCapabilityProbes)'),
    )
    return all(data.count(text) == 1 for data, text in required)


def check(paths, args=()):
    result = {'passed': False, 'global_passed': False, 'local_audit': False, 'errors': []}
    if args or set(paths) != set(PINS):
        result['errors'].append('invalid inputs')
        return result
    snapshots, projection = {}, None
    try:
        for name, path in paths.items():
            snapshots[name] = prior.read(path)
        if any(prior.sha(snapshots[n]) != PINS[n] for n in PINS):
            raise ValueError('input pin mismatch')
        projection = prior.apply(snapshots['proposal.patch'], {n: snapshots[n] for n in prior.NAMES})
        if not templates(projection) or any(prior.sha(projection[n]) != PROJECTED[n] for n in prior.NAMES):
            raise ValueError('projection mismatch')
    except (OSError, ValueError, KeyError):
        result['errors'].append('audit failed')
    finally:
        for name, path in paths.items():
            try:
                after = prior.read(path)
                if name not in snapshots or after != snapshots[name] or prior.sha(after) != PINS[name]:
                    raise ValueError('input drift')
            except (OSError, ValueError):
                result['errors'].append('input changed or unreadable')
    if not result['errors']:
        result['local_audit'] = True
        result['before_sha256'] = {n: prior.sha(snapshots[n]) for n in PINS}
        result['after_sha256'] = dict(result['before_sha256'])
        result['projected_sha256'] = {n: prior.sha(projection[n]) for n in prior.NAMES}
    return result


def main():
    paths = {'checker.py': PRIOR / 'check.py', 'proposal.patch': PRIOR / 'proposal.patch', **{n: prior.ROOT / n for n in prior.NAMES}}
    print(json.dumps(check(paths, sys.argv[1:]), indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
