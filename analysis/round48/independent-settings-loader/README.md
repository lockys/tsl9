# R48 independent settings loader

The complete loader12FDC..13124 contains93instructions/328B, including13116/1311E internal branches and the lastRET13122. No instruction at or beyond13124 is decoded. Twelve peer default/writer functions receive raw/boundary/binding metadata checks only. The full cohort contains13functions395instructions/1222B,18four-byte edges(11rd1/7rd0) and26I-type PC pairs.

Confirmed loader contract:

- A16B frame saves onlyra. Six separate fresh loads of ROM4004C supply copy-like operations. The passed destination/source/a2 sequence isC298←08077A00/112,C490←08077900/256,C308←08077800/256,C590←08077700/256,C690←08077600/256,C408←08077500/133. RAM addresses are relative to20000000. These are actual operands, not proof of copy units, actual contents or success.
- After the first operation, a4startsC298 and a3=C298+4. The loop testsLBU(a4+12), checking unsigned((byte-32)&255)<=94, then incrementsa4 untila3. Thus exactly offsets12..15 are required to be ASCII32..126. The first failure calls12F8A, then proceeds to the next copy without revalidation. The valid-loop tail at13116 and jumpback at1311C are included.
- The following marker checks are all single-byteLBU: C490/C308/C590/C690+255 andC408+132. Equality to90 skips only the associated default branch. Failures call12C90,12D38,12D9A,12EA4 and finally12F28. The last is a true tail after restoringra/SP. The normalRET path preserves the last ROM result ina0; it does not manufacture a success flag. Earlier default results are not checked before continuing.
- All references to a given RAM base share one symbol with exact addends0,4,132 or255. The six original bases remain distinct unknown-layout identities. No allocation or completed RAM initialization follows merely from these references.

The separate constant at1A334 is address-only: the code at12FC2 passes a2=4 and12FC4/12FC8 form that address. Its contents are not read, printed, retained or individually hashed. It remains an undefined reference, without an invented literal. The existing64B page helper9B6C is shared rather than duplicated. Partial112/133/256byte source and downstream read behavior must remain original; no padding, zero extension or flash-success claim is added here. The peer handles the twelve writer/default semantics.

The [native report](verification.md) records actual C/C++ RED/GREEN and the19-object platform, preserving187prior functions and13prior aliases while proving the64B page alias shares its complete old body. The [static receipt](static-evidence.json) provides exact PCs/opcodes/bytes and provenance, with no protected-constant contents.

All work is offline. No original/reconstructed target is executed or emulated, no hardware/network operation occurs, and no Flash contents are read. Physical ROM ABI/effects, actual stored bytes, final RAM/GP/IRQ/stack/placement, bootability and BLE OTA remain unproved. No final executable image is produced here.
