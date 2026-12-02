# Synthetic symbol projection

Run here: `python -B -m unittest` and `python -B -O -m unittest`.

`project` produces a multiset, using unique section names rather than section indexes and preserving UND, ABS and COMMON. It validates ELF32 field widths and rejects reserved section indexes other than ABS and COMMON, extended section counts, and ambiguous names. Distinct unnamed STT_SECTION symbols and mapping symbols at distinct sites are allowed; duplicates remain counted. Only local STT_NOTYPE `$x`/`$d` names with optional decimal suffix are normalized; other spellings or bindings/types are literal. Multiple normalized symbols at one kind/section/value site are rejected.

`adapt_decoder` accepts the dictionary returned by `experiments/v4160-105c4-owner-symbol-reloc-next/check.py`'s `decode`: `section_names` and `symbols` including `table` and `index`. It requires one nonempty table with sequential indexes and a valid null symbol, then validates the projection. The decoder schema does not expose section types or empty table metadata separately; this adapter is not an independent ELF validator and must only receive unmodified decoder results. Relocations are ignored. The integration test feeds a synthetic ELF fixture through the actual decoder and adapter.

`compare` permits a single exact identity pair only with the explicitly named **synthetic** policy `synthetic-global-default-func-to-undef-notype`: named section-defined global/default FUNC to global/default undefined NOTYPE with zero value and size. Each record must occur once. This is an illustrative policy, not a policy inferred for real objects; no such transition has been witnessed here. No exception is applied without the pair and policy.

Remaining blockers include real-object policy and mapping-convention evidence, section identity beyond unique names, relocations, address-significance data, and broader ELF semantics. This is not a real-object gate and makes no ABI or equivalence claim. No target was installed, executed, emulated, or flashed.
