# Publication redaction audit (disabled)

**Disabled:** the implementation was revised after the observations below, and its full replay was interrupted before completion. Its current entry point fails immediately in all modes. The revised implementation, controls, redaction coverage and counts have not been independently reviewed or verified; do not use this file as replay evidence or re-enable it without review. The original observations below are historical and do not describe the current code's exact preflight policy.

Pinned inputs: main `d6e2391030eee86cc73426c206c47c7750e00c57`, redaction commit `f23f6bd2b943da416e3e595cefe407fe52554505`, its parent `e3406c69dc76db553eec685f4b9fa2fafa344646`. The redaction manifest is read from that commit, not from the working tree. The publication manifest is read from the pinned main tree. Only Git blobs are inspected; parent blob bytes are hashed in memory and never printed or saved. No project modules, target, ISA, compiler, network operation, manifest edits, ref operations, or Git write commands are used.

## Replay

```
python -I -S -B experiments/v4160-publication-redaction-354-audit/audit.py --self-test
python -I -S -OB experiments/v4160-publication-redaction-354-audit/audit.py --self-test
python -I -S -B experiments/v4160-publication-redaction-354-audit/audit.py
python -I -S -OB experiments/v4160-publication-redaction-354-audit/audit.py
```

For a complete, locally populated, ordinary non-shallow clone with no promisor/partial configuration, included config, grafts, alternates, replacement refs or linked worktree, the audit classifies all 3,080 publication rows and requires exactly 2,630 exact, 354 same-length/different-hash, and 96 different-length rows. It counts actual redaction coverage of the 354 and independently compares publication old length and digest, redaction original length and digest, parent blob, redaction-commit blob, and baseline blob. Missing coverage and mismatches are reported, not repaired. A local audit pass means the bounded comparison completed, not that all relations match or publication is approved. `global_publication_pass` is always false. Seven in-memory mutation controls exercise individual original/public size/hash, parent, current and publication metadata checks; they do not substitute for a real replay.

## Observed blocker

On this checkout both self-tests passed, normal and optimized. Both real runs failed closed: local Git configuration declares `remote.origin.promisor=true` and `remote.origin.partialclonefilter=blob:none`; Git reports non-shallow. An incomplete/promisor object database cannot establish completeness and the audit intentionally does not fetch or bypass the check. The tracked redaction manifest contains 816 records (an independently observed record count), but **coverage of the 354, and all relation counts, are not established here**. The 2,630/354/96 split above is a required expected count from an earlier, explicitly disabled/unsafe investigation, not newly verified evidence. Thus no claim that the 816 records cover all 354 is justified. Replay requires a complete clone or independently provisioned complete object database, with the disqualifying configuration removed by its owner, outside this workspace.

## Boundaries

The script disables system/global Git config, ignores inherited Git environment overrides, disables replacement-object interpretation, hooks are never invoked, sets `GIT_NO_LAZY_FETCH=1`, fixes cwd to the repository root, bounds each subprocess time and output, and rejects incomplete or redirected repository configurations. It does not establish an OS sandbox or protect against a hostile Git executable, concurrent repository/config changes, OS compromise, or malicious local object store. Git and Python are trusted locally; commit IDs and manifests are local evidence, not independent external source authentication. No conclusion about absent external history or original receipt authenticity follows.
