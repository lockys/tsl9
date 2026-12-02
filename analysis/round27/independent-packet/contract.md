# R27 independent A0 packet contract

This is a local, read-only instruction review of the fixed Runtime payload. The original payload was never executed or emulated. `evidence.json` records a fresh r2 comparison of 439 instructions across the body and its 24 direct targets; every selected instruction matches the canonical disassembly and original BIN bytes. The original ROM bodies and physical hardware remain unverified.

## Body, stack and actual C pointers

The function is `[0x13160, 0x133fa)` (221 instructions); `0x133fa` starts the next function. The original stack allocation is 144 bytes. Original `sp+12..19` hold the two words returned by `0x9d9e`; `sp+20..95` hold the 76-byte payload. Saved registers at `sp+108..143` are not payload. A portable C implementation may choose a different object layout. Use actual C pointers and typed output/known buffers, with original stack offsets as evidence metadata only. Do not manufacture a numeric native SP for a host pointer.

`0x9d9e` requests ROM-slot-76 OUT of eight bytes from source `0x08077b00`, then loads a0/a1. The caller stores each low/high halfword into `sp+12,14,16,18` in that order. Only the returned a0 low 16 bits become the payload prefix. Neither a1 nor a0's high 16 bits are consumed by the subsequent payload. An unknown unused returned bit must not become invented prefix data or a false full-width requirement.

## Payload fields and write sequence

Offsets below are relative to original `sp+20` and the portable 76-byte payload object.

| Offset | Original instruction/call | Width and meaning |
| --- | --- | --- |
| 0..75 | `0x1319a`, ROM72 | OUT contract requests zero fill of 76 bytes, once before either slot. |
| 0 | `0x131a2` | byte 0 |
| 1..2 | `0x131a6`, `0x131b8` | bytes copied from a0's low 16 bits returned by 9D9E, little endian |
| 4..11 | `0x92b4`, ROM76 | eight OUT bytes from `0x1ffff7ec`, once |
| 12..17 | `0x92ce`, ROM76 tail call | six OUT bytes from `0x1ffff7e8`, once |
| 40..58 | `0x131cc`, ROM76 | nineteen OUT bytes from D006's pointer `0x2000bf44`, once |
| 3 | `0x131fe` then `0x13216/26/3e` | set byte 1 per accepted slot, then OR shifted getter bits in authenticated branch |
| 18 | `0x13246..132ba` | byte, written after every getter in source order |
| 19 | `0x132c2..13348` | byte, written after every getter in source order |
| 20..21 | `0x13350` | halfword from 16F26, low 16 only |
| 22 | `0x13358/5c` | byte from 8294 AND 63 |
| 23 | `0x13366/78/8e` | byte assembled from three calls to 8214, channels 0, 1, 2 |
| 24..39 | `0x13398`, ROM76 | sixteen OUT bytes from the CFG pointer freshly loaded at 13388 |
| 59..74 | `0x133aa`, ROM76 | sixteen OUT bytes from a separately freshly loaded CFG pointer plus 96 at 1339A/A2 |
| 75 | initial ROM72 only | remains the supplied zero-fill baseline unless a backend violates its bounded output contract |

The 9298 copy's second operation is a tail jump to ROM76, not an independent native-call success with a fabricated register result. D006 returns a fixed logical RAM pointer. The 19-byte D006 copy and both source-identity copies occur before any slot filtering and are not repeated after the first reply.

## Consumed getter bits

These masks describe which source bits can affect the stored byte after shift/truncation, not an assertion that the source getter returns a Boolean.

| Destination | Getter/source in exact call order | Consumed source mask |
| --- | --- | --- |
| byte 3 | F8E0 `<<1`; AFC0 `<<2`; F8EC `<<3`; GP+356 `<<4` | `0x7f`; `0x3f`; `0x1f`; `0x0f` |
| byte 18 | A886; D16E `<<1`; D24C `<<2` | A886 compares a full byte with zero; D16E compares a full halfword with zero; D24C compares a full byte with zero |
| byte 18 | 17F68 `<<3 &8`; **second** 17F68 `<<3 &16` | `0x01`; `0x02`, from two separate calls/loads |
| byte 18 | B3DE `<<5`; C1F6 `<<6`; CBAE `<<7` | B3DE compares a full byte with 2; C1F6 `0x03`; CBAE `0x01` |
| byte 19 | 843A; F564 `<<1`; F5C8 `<<2`; F596 `<<3`; F5FA `<<4`; AB12 `<<5`; F848 `<<6` | `0xff`; `0x7f`; `0x3f`; `0x1f`; `0x0f`; `0x07`; `0x03` |
| byte 19 bit 7 | 8214(0), then conditional fresh CFG read | 8214 checks CFG byte4 bit3; if clear checks the complete channel-status byte `<3`. If returned zero, caller reloads CFG pointer then tests byte4 bit3 again. |
| halfword 20 | 16F26 ROM96 result | low 19 bits (`0x7ffff`) suffice for `low16((low32(raw*10)>>4)+50)`; task byte is fully consumed as ROM96 argument 0 |
| byte 22 | 8294 | `0x3f` |
| byte 23 | 8214(0), 8214(1), 8214(2) | each is a derived 0/1 result; every call separately loads CFG pointer/bit3 and conditionally a full channel-status byte |

Partial known masks must remain partial until all actually consumed bits are established. Do not normalize raw byte getters to 0/1. Do not merge the two 17F68 calls or the four 8214 calls into one snapshot. No internal callback is authorized to read or print actual identifier contents for these tests; synthetic bytes are sufficient.

## Two-slot filtering and shared-buffer counterexample

The fixed slot base is `0x2000c790`, stride four, with handle `slot+2` halfword, filter byte `slot+5`, and auth byte `slot+4`. For each slot, the function first reads the handle and skips `0xfffe`; then reads the filter and skips nonzero; then reads auth and writes payload byte3 to 1. Zero auth is a separate branch; nonzero auth runs the detailed assembly above. Before each reply, `0x133ae` reloads the handle. Preserve that reload even when a ROM/callback can change RAM between the first handle check and reply.

Unauthenticated branch `0x133de..133f8` writes only:

- payload bytes 18..19 via one halfword zero store;
- payload bytes 24..39 via ROM72(16);
- payload bytes 59..74 via ROM72(16).

It does **not** clear bytes 20..23. Counterexample: accepted authenticated slot0 writes nonzero timer/mask/gates; accepted unauthenticated slot1 must retain those four bytes, while zeroing only the ranges above and resetting byte3 to 1. Conversely, an unauthenticated first slot inherits the initial zero baseline in bytes20..23. A new per-slot buffer, broad `memset`, or unconditional refresh of initial identity/19-byte data would not match the original instructions.

After a returned reply for slot0, slot1's handle/filter/auth/getter/config reads are live. A reply backend can modify RAM; the model must observe the later values. On HALT/TRANSFER at any dependency or reply, no subsequent slot or later field write may run. Reply uses wrapper 8CFA, command `0xa0`, payload pointer and length76. The frame object's lifetime need only cover synchronous invocation; a retaining backend requires a separate ownership contract.

## ROM/output boundaries and return value

The selected instructions establish calls through ROM-table slot offsets72,76,96; they do not identify or prove their physical ROM implementations. For the reconstructed contract, ROM72 must supply bounded zero OUT, ROM76 must supply bounded copy OUT with per-bit known masks, and ROM96 supplies a scalar result. A returned OUT call without supplied data/knownness is not permission to mark bytes known. In RP API v2, the provider must explicitly return `memory_effects=1` after fulfilling that bounded output contract; its absence must HALT at the original callsite even if old buffer contents happen to look valid. The marker is an analysis-provider declaration, not proof of actual physical ROM behavior. HALT/TRANSFER must preserve preceding and any provider-declared partial output without pre-clearing the whole output range or rollback. A zero-fill backend returning nonzero or unknown bytes contradicts that declared zero contract and must fail closed. Copy OUT may carry unknown bits to a typed reply boundary; it must not be relabeled fully known. The physical ROM ABI and interrupt/ownership behavior remain separate native gates.

The original body never establishes a stable semantic a0 return. Depending on filtering it can retain prior incidental values; 8CFA can return through several filtering exits or tail jump to ROM80. A public implementation can expose flow/outcome separately, but must leave its modeled incidental scalar undefined/unknown instead of claiming fixed zero or success Boolean.

## Independent test priorities

1. Two accepted slots with auth then unauth: preserve bytes20..23, clear the three exact ranges, reset byte3, and keep shared payload identity.
2. Reply0 mutates slot1's handle/filter/auth and CFG pointer: slot1 must use fresh RAM and current handle reload before its reply.
3. Separate 17F68 calls observe different bits. First 8214(0) result zero plus changed CFG pointer exercises caller's fresh bit3 read.
4. Prefix copy has only low16 known; unused high48 bits unknown must not block prefix assembly or become reported known.
5. ROM96 low19 known passes; missing a consumed low bit halts at16F36. Non-Boolean raw getters exercise full width shifts, not normalized flags.
6. ROM72 invalid OUT, ROM76 partial known OUT, and HALT/TRANSFER at each boundary preserve exact ordering and stop immediately.

These are contract/host tests, not physical-device, ROM ABI, linked-image or OTA acceptance evidence.
