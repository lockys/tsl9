# BOOT2580 identity-builder / APK device-info link

The original BOOT's normal A0 information response uses the same 14-byte builder as its S/U identity comparison. This is stronger than deriving a control identifier from the displayed 24 hexadecimal characters. It is still a conditional source-byte link, not a real device identifier, a resident ROM ABI proof or an observed packet.

BOOT2580 (`650cbb62…8162bb`, 12,288 bytes, model base1000) routes A0 at2B04 through2B1C→2A28. The latter requests an18-byte allocation through nominal40070, requests zero18 through40048, places the builder output at allocation+4 via2A58/2A70→1C4A, then calls1848 at2A7E with commandA0, that pointer and length18. After response return it tail-delegates the allocation to nominal40068 at2A92. Allocation/zero/copy/free semantics, buffer stability and actual delivery remain provider conditions.

The APK1.2.7 (`10d7d92f…9c3ee`) source link is explicit: BLE assembles only the payload into `rxvar.buf` and supplies `(type,buf)` to the callback. `index.onLoad` installs `rxCallback`, and its A0/A1/A3 route calls `device.getinfo(i)`. `getinfo` keeps `deviceinfo.buf=s` and displays `Dec2Hex(s.slice(4,16))`; Dec2Hex emits two uppercase hexadecimal characters per byte. The updater's helper uses `getUidUint8Array(deviceinfo.buf)`, which returns `slice(4,18)` when length>=18. Thus, for the ordinary stable BOOT18-byte payload, the display is the first12 bytes of the14-byte builder output, while the control helper retains all14. Cache restoration, mutable aliasing and live callback delivery are not globally closed.

At1C4A the original builder requests eight bytes from1FFFF7EC, then six from1FFFF7E8 to output+8. Both targets come from fresh loads of nominal4004C. Symbolically, with origin1FFFF7E8, output maps to source offsets `[4,5,6,7,8,9,10,11,0,1,2,3,4,5]`. Only under explicit pure-copy and stable-source assumptions do output12/13 equal output0/1. The original code does not validate the nominal copy ABI or guarantee stable physical reads. No real UID values are read, stored or emitted by this analysis.

The complete helper bridge must preserve control flow and stack effects:

- Let B be the command bodySP at its22DA/22AC identity call, after the command's48-byte prologue. A length other than14 returns raw1 at1CC0 without allocating a helper frame.
- Valid1C82 allocates32 bytes: expected buffer starts at B-32; saved s0/RA are offsets24/28. The1C92 call reaches1C4A with that SP and RA1C94.
- The builder allocates another16 bytes at B-48, saving s2/s1/s0/RA at0/4/8/12. The first copy is a linked indirect call at1C66 with continuation1C68. Before the second copy it restores its saved registers, RA and SP. Its1C80 `JR t1` is a tail call to the second freshly loaded slot target; that provider must actually return to1C94 before comparison proceeds.
- The comparator reads each input byte at1C9C before the expected byte at1CA4. Mismatch returns raw1; all14 equal returns raw0. It restores RA/s0, adds32 to SP and RETs at1CBA. The nominal copy's scalar return is not the comparison result. HALT/TRANSFER must retain partial copy/frame effects and must not be treated as ordinary return.

`source-map.json` retains five focused raw/native spans and eight inert original APK fragments with exact offsets, lines and hashes. `check-link.py` independently checks instruction operands, stack fields, branch destinations, original package bounds and literal source, with eight raw/source mutations rejected. It never evaluates JavaScript or executes firmware. Focused r2 disassembly was used only to prepare the saved raw source map; replay does not need r2.

Read-only replay from the workspace:

```powershell
python -X utf8 -B apk-analysis/tsl9-boot2580-uid-helper-2026-10-21/identity-link/check-link.py --check
```

Portable inputs may be supplied with `--firmware <BOOT2580.bin> --apk <APK1.2.7> --source-root <boot-command-src>`. Those inputs are hash/source checked; they do not authorize any network/device use. This scope produces no helper implementation, identity packet or native provider and does not modify the command model, D, prior seals or physical hardware.
