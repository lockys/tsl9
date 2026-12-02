# Two dispatcher fragments linked together

`dispatcher_pair_direct.py` freshly compiles the existing `0x141d6` and
`0x14230` dispatcher source fragments and directly links their two actual
relocatable objects together at those addresses. Under C and C++, the 90-byte
and 88-byte placed executable sections match both the separately linked
fragments and the corresponding original BIN ranges. Both output ELFs have no
`PT_LOAD`. The test uses numeric witnesses for three external providers at
`0x13ba6`, `0x81aa`, and `0x9124`; it does not establish their implementations.

For each profile the diagnostic checks that absent provider witnesses are
reported, that a missing fragment is rejected by the section inventory, and
that changing one provider address or a real object byte changes the linked
result. `test_dispatcher_pair_direct.py` passed in normal Python and `-O`.
The top-level diagnostic intentionally reports `passed: false` and exits 1.

This is evidence of direct **co-placement** of 178 bytes, not proof that all
branches bind symbolically across objects: some use a local label plus a
fixed address-relative addend. It does not establish whole-dispatcher
integration, runtime behavior, the original enclosing stack/register frame,
ROM identity, ABI, or flashability. The helper and compiler transitive
include/environment dependencies are not fully pinned.

Separately, a fresh run of `scripts/verify-conditional-full-payload-link.py`
compiled and independently linked all 3,124 dispatcher bytes for each profile,
then concatenated them into a byte carrier and built a conditional 76,800-byte
image with no loadable segment. That older path **does not directly link the
fragment objects together**, and its checks do not replace the paired test or
prove hardware equivalence.
