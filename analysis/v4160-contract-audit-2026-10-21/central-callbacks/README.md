# Conditional V1.31 central callback consumers

Original ID2966 calls nominal `401B0` at `12382`. Its actual AUIPC/ADDI pairs are `12372/12376 -> a2=1A674` and `1237A/1237E -> a1=1A668`. The preceding `LW +432` uses base `40000`. The local caller's `a0` meaning is not reconstructed here.

The original words are:

| Address | Observed words |
|---|---|
| `1A668..1A674` | `[10D30,10D2E,0]` |
| `1A674..1A680` | `[10C36,11544,10C34]` |

The saved historical reference has `401B0 -> 6AD8E`. With nonnull `a1`, it calls `6C0F0`, which saves that original pointer at `20002FE0`. With nonnull `a2`, it saves that original pointer at `20002FB4`. Null input skips replacement and retains the preceding RAM value. Neither record is copied by these local paths; later field loads require the saved pointer and record contents to remain readable and stable. The first save occurs before additional helper calls, so it is already an observable partial effect if later processing fails or mutates state.

Under the explicit saved LLVM Xwchc profile, the following actual word loads and indirect transfers occur. Standard r2 renderings and raw-prefix boundaries are retained separately in `report.json`.

| Saved pointer | Field and load | Transfer | Raw argument provenance |
|---|---|---|---|
| `20002FE0` (`a1`) | `+0`, `6C9C6` | `6C9CA JALR` | `a0=event+3`; `a1=LHU event+10`; `a2/a3=LBU event+12/+13`. |
| same | `+4`, `6B7A6` | `6B7B6 JR` | Restore its own stack, tail-transfer with enclosing entry `a0,a1,a2`. |
| same | `+8`, `6CA32` | `6CA36 JALR` | `a0=event+3`; `a1=LHU event+10`; `a2=event+12`; `a3=event+28`. |
| `20002FB4` (`a2`) | `+0`, `6AC3A` | `6AC4C JALR` | `payload=LW message+8`; `a0=LBU payload+1 OR (LBU payload+2 <<8)`; `a1=signextended LB payload+3`. |
| same | `+4`, `6ACB0` | `6ACB6 JALR` | `a0=saved received-message pointer`. |
| same | `+8`, `6AC7E` | `6AC94 JALR` | `a0=LHU message+4`; `a1=(LHU message+6-4)&FFFF`; `a2=(LHU message+10-4)&FFFF`. |

Each path guards both the saved record pointer and the loaded field against zero. The first group's paths select `20002FE0` when a mapped lookup succeeds and its returned record byte+12 equals8; otherwise shown paths select a different peripheral pointer at `20002FE4`. The passcode/OOB cases also depend on the actual guarded absolute jump table at `6E7D8`: `(LBU event+2-6)&255 <=20`. These are conditional local paths, not proof that a device invokes them.

The second group's first path requires message byte0=145, byte1=14 and halfword+4=`1405`. Its third requires message byte0=145, byte1=62, byte2=7 and the mapped-lookup role discriminator8. The event-pointer path is reached from message byte0=208 and the local opcode branches shown in the evidence. The shown central paths rejoin `6AC04`, restore `a0` to the saved message and call `431BA`; callback return values do not steer that join. The purpose, including possible freeing, of `431BA` is not established here. Do not retain the event pointer on a guessed lifetime contract.

The V1.31 header independently labels the first group's fields `passcodeCB/pairStateCB/oobCB`, and the second group's fields `rssiCB/eventCB/ChangCB`. Those names describe this saved candidate profile. The raw original bodies support only the following compatibility observations:

- `10D30` saves incoming `a1`, calls a word from nominal `40038`, derives `a2` by unsigned remainder1000000, then tails through nominal `40170` with `a0=original a1,a1=0`. The opaque callees remain obligations.
- `10D2E` and `10C34` are single RET instructions. They do not inspect arguments locally.
- `10C36` compares `a0` with three RAM halfword handles and stores low byte `a1` in the selected RAM entry. This fits the visible scalar arguments of the candidate RSSI path.
- `11544` starts with `LBU a0+2` and a guarded17-word dispatch. This fits an event-pointer argument; it does not establish the complete structure layout or callback ABI.

For each saved pointer, the union of demonstrated conditional field reads is `[base,base+12)`, consisting of three separate4-byte reads. The original third word at `1A668+8` is zero and is still read before its null guard suppresses the indirect transfer. This is a finite candidate read window, not an original C whole-object extent, an exclusive maximum read domain or proof of immutability. Original resident identity, physical ISA profile, callback ordering, arbitrary aliases and transitive helper effects remain unknown. No canonical symbol is closed or numerically aliased.

Replay from the workspace root:

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-contract-audit-2026-10-21/central-callbacks/check-central.py --check
```

The checker revalidates the preceding ROM/GATT seal, reuses its pinned raw-window and conditional operand decoder, checks original pointer-pair operands and records, rederives nine bounded source windows and21 absolute table words, and rejects eleven host byte-mutation fixtures. Its syntactic LUI/operand scan is expressly limited to that pattern; it is not a global no-alias proof. No target execution, CPU stepping, emulation, network, hardware, native/ROOT/D change or OTA claim occurs.
