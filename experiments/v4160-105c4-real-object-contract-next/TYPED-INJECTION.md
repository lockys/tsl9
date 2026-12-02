# Typed aggregate input injection

`experiment(baseline, placed_observer=None, *, object_supplier=None)` retains
its original no-declaration compilation when no supplier is provided. To opt
in, pass a callable `supplier(mode, original, typed, leaf)` returning
`{'mode': mode, 'typed': typed, 'leaf': leaf}`. For example:

```python
def supplier(mode, original, typed, leaf):
    return {'mode': mode, 'typed': typed, 'leaf': leaf}
```

The arguments are immutable bytes from the current typed probe observer, after
both profiles, their controls and input rechecks pass. The supplier must return
both exact objects for the requested mode. The aggregate compares them with
that observer's bytes and hashes, writes them into its private temporary
workspace, and rechecks the files immediately before the candidate `ld -r`.
Each case records the mode, all three handoff SHA-256 hashes, typed receipt
profile and aggregate manifest flags. Typed include paths in the report describe
an ephemeral directory, not reusable artifacts. Other aggregate inputs remain
saved baseline objects; aggregate flags do not describe the injected compile.
The report compares the typed observer's original bytes with the selected
baseline owner bytes and records the baseline owner's SHA-256. The
`original_owner_binding_verified` field is true only for byte equality; when
false, identity is unverified, not established by baseline relinking or the
handoff hashes. This observation does not certify provenance.

Tests intercept the actual candidate linker invocation in both modes, checking
input paths, order and bytes. They also exercise cross-mode observed objects and
failed or incomplete typed observers; rejected inputs do not reach their candidate
link. Cross-mode objects that are byte-identical are indistinguishable by this
byte-based contract and are accepted; a rejection in the second mode may follow
a completed first-mode link.

This is a local integrity check, not protection against concurrent modification
between the last read and the linker's open. The experiment remains unplaced,
fail-closed and non-flashable; this seam does not run or certify downstream
placement or hardware behavior.
