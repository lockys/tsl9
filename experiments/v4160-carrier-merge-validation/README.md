# Carrier checkpoint validation (not merge approval)

Candidate `c8144ccadef67190c69d149399d72b9b016aac33`, parent `b68672237cd1fd58ff6509b3b0f34506a55ce38d`. The parent has no `experiments/tsl9-carrier-1abe0-index-flow` tree; the candidate adds exactly README.md, verify.py and test_verify.py there. They were read from exact Git blobs, not the dirty checkout. Their Git blob IDs are respectively `9664f8d600e4e848d9ce1dc1957993d056c85b98`, `28c0e53bf40756dc1ab89bbbae9eeb5780858f0e`, `222c40a5f1842ab0dc1075be540c0996cf43a172`. Copies in `snapshot/experiments/tsl9-carrier-1abe0-index-flow/` have SHA-256 respectively `c4ea908621e4bb2ab1abd9415c7277d162da909c342a43474020238a52643ca8`, `5a0c1fae421018d5f643db6f810b58c26c5a15d0c4d7d10463af99474822e3ff`, `e80e03b8175db63268d4e047d5e755aaa07f417b8af927543899995b022945e2`.

The sole project runtime data dependency is the reference BIN at the path under snapshot expected by verify.py. Extracted from candidate Git blob `e6cd0db8bd7d460a16967a5df9eadb42b04fa00d` (same blob in parent); SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`, 76800 bytes. No other project modules, configuration, subprocesses, network, or writes are referenced by the two inspected scripts. The README's external evidence links are not executable test dependencies and their claims were not independently validated. `verify.py` reads the image, checks hash and instruction witnesses, performs arithmetic, and prints; tests import that module and use unittest. This is not target execution or an ISA emulator.

Interpreter trust: local CPython 3.11.15, `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`, executable SHA-256 `adccb8817dc234c555a7cd465fd0f99b05e0238a395c3778a89c3e55e8a45e2f`. The interpreter, its base installation, native DLLs and standard library (including `hashlib`, `pathlib`, `unittest` and their transitive imports) and Windows runtime are trusted, not independently audited or pinned. `-I` alone still included venv site-packages and an editable finder on this machine; `-S` was added to exclude site initialization, alongside `-B` to suppress bytecode and `-O` in the second run. This is not an OS sandbox; the read-only conclusion rests on inspected scripts and trusted runtime, not an OS-enforced filesystem boundary.

From `snapshot/`, each command exited 0:

```
python -I -B -S experiments/tsl9-carrier-1abe0-index-flow/verify.py
fixed APP 0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667; ordinary-entry conditional carrier pairs: 32; modes 182, 183, 184
python -I -B -S -m unittest discover -s experiments/tsl9-carrier-1abe0-index-flow -p 'test*.py'
...
----------------------------------------------------------------------
Ran 3 tests in 0.003s

OK
python -I -OB -S experiments/tsl9-carrier-1abe0-index-flow/verify.py
fixed APP 0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667; ordinary-entry conditional carrier pairs: 32; modes 182, 183, 184
python -I -OB -S -m unittest discover -s experiments/tsl9-carrier-1abe0-index-flow -p 'test*.py'
...
----------------------------------------------------------------------
Ran 3 tests in 0.006s

OK
```

The four extracted files had the same hashes after the runs; no bytecode or other test-generated files were observed in snapshot. Only the new validation directory was intentionally created; no complete filesystem-wide mutation monitor was used.

## Integration gate: fail closed

At inspection, main was `0dcc6986b7510080d0b18a1a9e1d6d8a1f9c0681`, HEAD was `7aacaf9a808dcea68778dcd677020accb2cf3965`, and their relation to candidate was not assumed. The merge base of HEAD and candidate was `1872b06f0a276fd4b574f8ca80b1fff3c75522ee`; candidate is not an ancestor of HEAD, and candidate's parent is not an ancestor of main. `main..candidate` counts 498 commits, `candidate..main` counts 2. A direct tree diff main to candidate reports 3414 files changed. Thus testing this single commit does not validate its entire history or any merge result. The candidate's destination directory already exists untracked in the dirty checkout, in addition to extensive staged and unstaged work; overwriting it is prohibited. No merge, checkout, reset, branch creation, commit or push was attempted. Integration requires separate review of the full ancestry and a user-approved way to protect or reconcile the existing untracked files and dirty state.
