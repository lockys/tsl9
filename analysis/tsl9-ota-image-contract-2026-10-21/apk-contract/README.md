# APK1.2.7 OTA image contract — inert source review

This review is bound to `安卓-TSL电子模块-1.2.7-1.apk`, SHA256
`10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee`.
It reads the APK ZIP in memory, verifies its existing embedded wxapkg, parses
the observed76-entry index, and confirms the existing app-service/appservice
and two UI/router chunks are byte-identical to their package ranges. Four OTA
modules are then matched exactly to the existing extraction and REA evidence.
No re-extraction, installation, JavaScript evaluation, network or device occurs.

Two sender details materially change compatibility interpretation:

1. **Wire-empty ACK is not necessarily an empty callback buffer.** BLE RX starts
   with `buf=new Uint8Array([0])`. A declared payload length0 goes directly to
   checksum without allocating or clearing buf. Successful checksum calls the
   OTA callback with that retained buf, then replaces buf with `[0]`, then resets
   parser state. A clean wire-empty ACK is therefore delivered as1B `[0]`, which
   satisfies W's one-zero-byte success branch. Prior incomplete/checksum-failed
   reception may leave a different stale buffer; timeout and failure only reset
   state, so empty delivery is conditional on that history. A2B page-index ACK
   remains2B and does not satisfy W when PageSize1026.
2. **R verification accepts a nonempty matching prefix.** `Verify` compares only
   `received.length` bytes and returns whether that length was nonzero. W adds a
   full-PageSize length check for its echo branch; R calls Verify without that
   check. A matching1B prefix is sufficient for R. Clean empty-wire delivery `[0]`
   can match the page-index high byte for pages below256. This is not complete
   page/image readback verification. These statements require a valid current
   page; a missing `hexbuf[index]` can throw on nonempty input.

The success handler uses a comma sequence: callback first, `buf=[0]` second,
`state=0` third. There is no local try/catch/finally. If the callback throws, the
two later resets do not execute. The outer SDK's exception behavior is unknown.
Earlier sealed BOOT/protocol reports are unchanged; comparisons must distinguish
wire payload from the APK callback's retained buffer before interpreting ACKs.

Server transfer is a form-urlencoded POST through app.getjson, expecting JSON.
The updater selects `isapp` plus pagination fields and parses `hex[]` strings
directly with app.Hex2Dec. It checks each page's first two bytes as a big-endian
zero-based index, sums every page byte modulo65536 against CheckCode, and checks
the nonzero total against BytesCount and the page count against PageCount. The
HEX helper matches pairs; it is not strict whole-string HEX validation. No
legacy `OK` header or XOR-B7 decoding occurs in this APK path. Legacy server
transport and APK page bytes must remain distinct.

The actual page-size guard is `r.PageSize != e.PackSize`. No PackSize definition
is found in packaged JS: only the two references in this function, duplicated
in the combined bundle. Actual PageSize is computed as total bytes/page count,
and W later requires each page length to equal it. With pristine properties,
absent r.PageSize and absent e.PackSize compare equal; a present non-null PageSize
differs from undefined e.PackSize. Server PackSize is not read by this guard.
External/prototype mutation remains outside this static observation. There is
no hardcoded1026 page size, flash base, vector/header, native-entry, image hash,
signature, resident-ABI or hardware compatibility check in the updater module.

BLE envelope is `55 7F | command | payload-length-BE16 | payload | sum8`.
The checksum includes command, both length bytes and payload, excluding the two
header bytes. One envelope is fragmented into BLE writes: initial payload budget
20, MTU callback subtracts3, cap244. RX reconstructs across notifications,
rejects declared payload lengths above4096, and resets state after an observed
inter-notification gap of at least500ms. These are APK-side rules, not proof of
the firmware receiver's limits.

| Command | APK request payload | Updater response decision |
|---|---|---|
|U(85)|target byte + UID14 =15B|For target1, response[0]==0 starts; otherwise mark pending mode switch. Target0 starts only on response[0]==1.|
|S(83)|target byte + UID14 =15B|response[0] must equal target; optional2B response second==1 enables readback, except hw20/admin force it off.|
|W(87)|whole server page, including BE16 index|Logical `[0]` or full PageSize matching echo advances. Invalid response still enters Write retry.|
|R(82)|page BE16 + UID14 =16B|Any nonempty matching prefix can advance.|
|E(69)|target byte + UID14 =15B|While updating, any E invokes server updateok reporting; no E payload status check here.|

Target1 means runtime/APP and target0 BOOT in normal UI/server usage. The UI passes
Number(dataset.isapp); this is not a source whitelist. Device-info byte3 bit0
indicates APP mode. Pending APP update is resumed by Check after later BOOT-mode
info; actual reset/reconnection remains unobserved. BOOT updates from BOOT mode
are rejected by U response logic. Manual target0 also has hardware-dependent UI
preconditions, and app.onHide stops the updater. None proves physical safety.

Server id is12 info bytes `[4:16]` represented as24 HEX characters; request UID
is14 bytes `[4:18]`. No actual identifier was read, emitted or placed into a
frame. APK sends page index, not an explicit flash address. A server page of
1026B yields a1032B envelope and1024B image data after its index, but that form
is a server/receiver agreement, not a hardcoded APK image-format validator.

`sources.json` contains six exact source sections for Verify, Read, updater
rxCallback, Write, ready and BLE receive registration. Every section has module
and original appservice ranges, SHA256 and literal inert source. `report.json`
also contains33 smaller source anchors, APK/module identity chain, six static
mutation checks, protocol fields, state conditions and limitations. Those checks
reject altered critical source facts; they do not execute or emulate the APK.

Replay from any directory:

```powershell
python -B path/to/apk-contract/check-apk.py --check
```

No original app, firmware, rebuilt target, sender, backend or hardware is run.
Native/D and prior sealed reports remain unchanged. No real UID/frame, candidate
image package, BIN or OTA-ready conclusion is produced.
