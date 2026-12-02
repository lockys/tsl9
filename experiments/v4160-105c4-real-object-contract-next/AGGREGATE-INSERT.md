# 0x105c4 unplaced aggregate insertion diagnostic

`aggregate_insert_probe.py --baseline <baseline-directory>` rebuilds the stock
140-input aggregate exactly from the saved objects, then replaces the owner
with a freshly compiled split owner and `experiments/v4160-new-leaf-turn/leaf.c`
(141 inputs). Both C and C++ were exercised, normally and under Python `-O`.
The script intentionally exits 1 and reports `INCOMPLETE_FAIL_CLOSED`.

For both languages, target bytes were `034535007115133515008280`, the other
allocated section projection matched, the two target incoming relocations and
global/weak undefined symbol names matched, and missing-leaf and wrong-predicate
negative controls were detected. The full RELA row multiset projection matched:
5,296 rows for C and 5,319 for C++. The projection resolves symbol section,
value, size, binding/type and visibility, maps the two target section names,
and normalizes local mapping-label ordinals. Real aggregate ELF mutations of
relocation offset, type, addend and referenced symbol value were detected.
A separate RELA header projection also matched: 4,629 C and 4,630 C++ headers.
It resolves link and owner indices, requires one relocation section per owner
and one shared symbol table, and omits file and string-table offsets that can
move after relinking. Actual header flag, alignment and owner mutations were
detected; malformed link, size and entry-size mutations were rejected. Baseline relinking was byte-identical to the
saved unplaced aggregate. The target section changes name from
`.text.tsl9_feature_state_records_provider_105c4` to `.leaf`.

The symbol multiset projection did **not** match: baseline C has 19,561 rows
and C++ has 19,583. In each candidate, the only extra projected entries are
one local `$d` mapping symbol in `.comment` and one local `$d` with ABS section
index. This difference is recorded, not silently normalized away; its effect on
later links is not fully established. Under the same unplaced 72-alias second
link used by the stock verifier, both differences remain; target bytes, other
allocated-section projections, relocation row/header projections, and global/
weak undefined names still match, with seven undefined names on each side.
The baseline alias relink reproduces the saved baseline byte-for-byte; all 72
aliases are checked by unique global symbol and section/value on both sides.
Actual missing-alias and wrong-target controls are rejected. This does not
prove the extra symbols caused, or cannot cause, any downstream difference.
The projection omits local STT_FILE
symbols and compilation-unit ordering and normalizes local mapping ordinals.
Real target symbol metadata mutations and synthetic mapping-label multiplicity
controls were detected, but this is not a complete symbol-table comparison.

## Aggregate addrsig observation

For both languages, before and after the alias link, the baseline `.llvm_addrsig`
is 10,595 bytes with SHA-256
`8990152410323351e54f52ea1032492c7eaf1c0ffd893aed4e8446712e2d0610`;
the candidate is 10,594 bytes with SHA-256
`595231db86407d7f28c4ac2fa790e43897652949c57e67114e4faa5679cc84d8`.
All four outputs have `sh_link=0`: these bytes are not interpreted as aggregate
symbol identities. A real byte mutation changes the digest, a link mutation
is recorded, and out-of-range link is rejected; setting a valid-looking symbol
link alone does not verify any entries. For these exact input lists, both first-link output byte streams equal the
concatenation of input addrsig bytes in order. Every unchanged input's stream
is identical between lists: the original owner contributes 224 bytes, whereas
split owner and leaf contribute 222 and 1. Thus the observed one-byte size
difference is accounted for by the replaced input streams, without assigning
meaning to the output entries. In each mode two input addrsig sections also
lack a symtab link (138 linked of 140 baseline inputs; 139 of 141 candidate
inputs). The three replaced inputs have linked symbol tables. Their bounded
ULEB32 decoding gives 112, 111, and 1 entries respectively. In both profiles,
the original target entry is symbol index 145 encoded `91 01`, while the
leaf's target is index 5 encoded `05`; the split has no target entry. The
remaining entries compare equal as a multiset of name, section, value, size,
info and other fields. This projection cannot distinguish distinct symbols
with identical fields. The two unrelated unlinked inputs are the `adc` and
`resident-memory` `localized.o` files; both have empty addrsig data in both
profiles. Their corresponding `unit.o` addrsig sections are also empty but
link to a symbol table. `objcopy_addrsig_probe.py` reruns the aggregate
verifier's three `--localize-symbol` arguments on each saved `unit.o` using the
local objcopy (SHA-256 `e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469`):
the four resulting files are byte-identical to their saved `localized.o` and
have link 0. No-option and nonexistent-symbol localization controls preserve the symtab
link in all four cases (although the no-option file is not byte-identical to
its source). Localizing any one of the three existing helper symbols on its
own changes that symbol from global to local, leaves the other two global, and
changes the empty addrsig link to zero in all four cases. This reproduces the
field change under these specific inputs and options; it does
not establish the tool's internal cause, general behavior, or artifact trust.
An empty unlinked section is not repaired here.

A separate `objcopy_nonempty_addrsig.py` control localizes the actual 105c4
address-significant symbol in each *original owner* object. In both profiles
its 224-byte addrsig remains byte-identical, but its link becomes zero. A
naive lookup of its old 112 indices in the newly reordered symbol table would
produce 14 different names; old target index 145 now points numerically to
`tsl9_feature_state_records_block_105b4`. That lookup is deliberately **not**
a claim of addrsig identity, because the output link is zero. Plain and
nonexistent-symbol controls retain linked sections and have zero such name
changes. This directly demonstrates why unchanged raw addrsig bytes cannot be
assumed to preserve symbol identity after this specific transformation; it is
not a repair or a proof about actual final linking.
All original and split entries are two bytes (224/112 and 222/111), so the
shorter target encoding accounts for the one-byte difference in total input
stream length. This is not evidence that all raw encodings are otherwise equal
or that output addrsig indices have valid identity. Raw differences do not by
themselves establish a semantic difference. Real owner ELF negative controls
cover an out-of-range symbol index, truncated ULEB, and cleared addrsig link,
in addition to synthetic ULEB32 overflow and noncanonical encodings. See the independent
`experiments/v4160-105c4-addrsig-next-step/README.md` for observed LLD `-r`
and safe-ICF limitations; no repair is claimed here.

The experiment trusts the local saved baseline input objects and does not pin
the complete compiler include/environment closure. Its projection does not
compare every raw relocation-header byte, all symbols, addrsig, or original
address placement. It compares relocation rows only through
a multiset projection and cannot distinguish symbols with identical projected
metadata; it rejects ambiguous section names but is not a general ELF verifier. It does not establish ABI, runtime behavior,
complete firmware equivalence, or a flashable image. It leaves the formal source
and existing verifier unchanged; the output objects are temporary.
