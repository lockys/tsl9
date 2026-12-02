# Five original data contracts: current641 review

One finite payload can be proposed for data-identity closure; four canonical
contracts remain open. No native/D file, provider, target, or old seal is changed.
Both actual C/C++ artifacts match the pinned version-literal receipt and have
641 nonempty allocations, 8,107 RELA and 30 UND. All five reviewed canonicals
are currently GLOBAL NOTYPE, size0, truly undefined.

| Canonical VA | Original consumer evidence | Result |
|---|---|---|
|19DE0|887A/887E puts pointer in a2; a1=0; 8884 calls nominal401A4. Raw words `[8B90,0,85C8]`.|Keep open: no original local record dereference or bound proves12B. Candidate callback layout is not target ABI.|
|19DEC|8DB4/8DB8 and8EE8/8EEC put pointer in a2; both set a0=0x306(774), a1=13 before calls8DC2/8EF6.|Propose exact new13B RO payload identity; no ROM read/retention/ABI claim.|
|19DFC|8FBC/8FC0 puts pointer in a3; a0=GP,a1=4,a2=16; call8FCC nominal40130. Raw words `[0,888C,0]`.|Keep open: neither4 nor16 proves the candidate12B callback record extent.|
|1A078|CF4E/CF52 materializes base; CF5A LBU uses shifted fresh-U8 row plus masked low nibble.|Keep open: full conservative4096B domain, source2952B, missing1144B.|
|1A0D8|D2CC/D2D0 puts base in a1; a0=saved incoming pointer+3,a2=3; D2D4 calls nominal4004C.|Keep open: a2=3 alone is not proven length. No local read or self-delimiting3B format.|

19DEC original bytes are `02 01 06 03 02 F0 FF 05 09 54 53 4C 39`.
They independently parse as three length-prefixed records of3,4,6 total bytes:
type1 payload06; type2 payloadF0FF; type9 payload `TSL9`. The end is exactly13,
also matching both original caller constants. This is enough to propose an
explicit reconstructed byte-array payload with GLOBAL STT_OBJECT,size13,
section-relative offset0, new ALLOC-only PROGBITS, alignment1 and originalVA19DEC.
The three following zeros are not included. No candidate SDK is required for
the byte-format observation, and it does not prove the original ROM interprets
the records as BLE advertising data. Original whole-C-object extent, callee
maximum read length, pointer retention and BLE effects remain unknown.

The difference from1A0D8 is explicit: that address has observed bytes `BF 50 BE 00`,
but no local consumer read/domain or independently established3B format. Treating
the a2 constant as a byte count would add an original ROM signature assumption.
The NUL at+3 does not establish a C string, and the separately addressed96B
relative table at1A0DC does not establish a four-byte header at1A0D8. A private
observed fragment could be recorded separately, but does not justify marking
the canonical consumer contract closed here.

1A078 actually lies at offset416 in
`.rodata.tsl9v4160.observed_union_19ed8`, a432B PROGBITS carrier with flags2 and
real OBJECT storage. Its last16B are not the full domain of this third reader.
The original address is `base+16*fresh_U8_a4+((packet4+1)&15)`. CF7C's AND7 writes
a3, while address row a4 is shifted atCF3E and not reduced by that instruction.
The checker independently rechecks these original and current witness bytes,
pins the prior complete local proof, and enumerates all4096 conservative row/
column offsets. No writer/lifetime invariant, arbitrary entry closure, or absent
tail bytes are fabricated.

The checker accounts for all six actual canonical HI references and their own
LOW_I relocations in both modes, computes each original AUIPC/ADDI target from
opcode/register/immediate bits, verifies call opcodes, and rechecks26 critical
instructions in their unique current witness storage. Nominal slots based on
saved registers retain prior opaque-call register-preservation assumptions;
they are not proof of an installed resident provider. Prior registration and
read-domain evidence is hash-bound rather than modified or re-run for output.

Seven static negative fixtures reject malformed/truncated/padded13B parsing
and mutated caller length or CF mask/register evidence. They are source/predicate
checks, not claims of actual target or mutant-ELF execution. `review.json` holds
the exact current artifact/source hashes, six HI/LOW records, storage metadata,
raw fields, proposal, limitations and stage conditions.

Replay from any directory:

```powershell
python -B path/to/ble-local-data/check-data.py --check
```

A separate native stage must independently verify any admitted13B provider,
preserve every old byte/RELA/provider, and resolve only the admitted data identity.
This review itself leaves current641/8,107/30 unchanged. No network, firmware or
RV32 execution, emulator, hardware, flash, BIN or OTA result is involved.
