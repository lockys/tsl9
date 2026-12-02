# APK 1.2.7 updater outer-flow source contract

This is an inert source audit of the **original APK**, not a run of its JavaScript, BLE, server or firmware. The APK SHA is `10d7d92f16d7806d841fcfd152b318601f6c234a2445e99e0729709aacc9c3ee`. The checker independently parses the embedded ZIP/wxapkg chain, binds all76 original package members, rechecks the six prior exact source sections and captures42 bounded literal sections. No UID value/frame is generated, read from a device, or included in this report.

`literal-sources.json` contains the complete updater, BLE and device modules plus complete selected function bodies and receive-routing context. Every row has its original package member, Unicode-codepoint/UTF16-codeunit/UTF8-byte boundaries, line, exact UTF8 bytes and SHA256. `original-updater-module.js.txt` and `original-BLE-module.js.txt` are byte-exact full original module text with inert `.txt` extensions. They are not reformatted executable reconstructions. `package-inventory.json` lists all76 source members and their hashes.

## Main effects and gaps for a software handoff FSM

| Method/event | Original ordering and consequences |
|---|---|
| `ready` | Reads `update.deviceinfo.id.length` before any stop; requires24 characters. Calls stop, sets `is_app=Number(t)`, downloads/validates pages, assigns average PageSize, performs the separate PackSize comparison, then assigns hexbuf and calls prepare. It has no request-generation/cancellation token; delayed callbacks retain the live exported updater object. |
| `prepare` / U85 | Shows loading, evaluates the UID/helper/spread arguments, sendsU. No own U retry/deadline timer. U replies are admitted even while inactive. Truthy `is_app` starts on payload[0]==0, otherwise sets `is_start`; falsy `is_app` starts only on payload[0]==1, otherwise modal. `Check` can subsequently start when its input flag is false and `is_start` is set. |
| `start` | Sets index−1, retry0, active=true, then calls Write. |
| `Write` | Clears the old interval; checks empty hexbuf/active; preincrements retry and stops at `>=10`; **then installs a1200ms repeating Write timer**. Index−1 sendsS; page indices validate BE16 page number and each page's length beforeW. At end it calls Read or UpgradeEnd. There are at most9 entries past the retry gate without a reset, not a guaranteed9 actual sends. |
| S83 | Sets `isRead` from exact length2 and payload[1]==1, then forces false for hw_ver==20 or truthy isAdmin. Resets retry/index **before** comparing payload[0] with is_app. Match calls Write; mismatch only ErrInfo. |
| W87 | A one-byte zero ACK is accepted, or exact PageSize plus Verify. Success increments index/reset retry; Write is called either way. No separate expected-command/phase check is present. |
| `Read` | Clears the old interval; preincrements retry and stops at `>=5`; **then installs a1000ms repeating SendRead timer**. Index−1 becomes0 and resets retry. A successful Verify increments index/reset retry; SendRead is still called after the increment. The last successful page therefore sends one extraR at index==page count; a later Read invocation enters the completion branch. |
| R82 / Verify | Verify accepts any **nonempty matching prefix**; Read adds no exact PageSize guard. The timer calls SendRead, not Read, so a missing R response does not increment Read's retry and can cause indefinite retransmission until another stop. |
| `UpgradeEnd` | Only sendsE69. It does not clear/replace the installed timer or mark inactive. From Write, the1200ms Write interval can resendE subject to the Write guard. From Read, the1000ms SendRead interval can continue sendingR without increasing retry. |
| E69 | While active, invokes UpdateVerNumber0x45 without checking payload or completion phase. That method **stops first**, then shows loading and requests updateok with fw_ver/bt_ver (not the `_new` fields), timeout10s. An inactive E is ignored by the outer receive guard. |
| `stop` | Sets active=false, PageSize0, hexbuf empty, isRead=false, then clears the stored interval. It does not reset index, retryCount, is_start, is_app, update or the stored timeout handle value; it does not cancel BLE in-flight callbacks/buffers or downloads. App.onHide explicitly calls this stop. |

The receive guard is only `updataIng || type==85`. A new FSM must not silently invent a stronger expected-phase guard, merge Read/Write retry behavior, or normalize the original exception/effect ordering and still call that source-equivalent behavior.

## S mismatch and exceptions

The transitive error chain is **updater.ErrInfo → App.modal → App.msgClose**, then possibly wx.showModal. `msgClose` affects only toast/loading flags and hide APIs; modal completion only clears its modal flag. None of those source functions stops the updater or clears its interval. Thus S mismatch leaves active/index0 and the existing S-wait Write timer; a later timer entry can proceed to page0. This is a literal source consequence, not an observed device event.

The selected outer/helper/callback code has no local try/catch cleanup. Write installs its timer before UID/Plan/TxSend and page-validation error effects. For page validation, ErrInfo happens before the final `i && stop()`; if the modal/helper throws, that final stop is skipped. Read installs its timer before Verify/Plan/SendRead, so an exception there can leave the timer active. Prepare evaluates the UID helper before TxSend's connection check, so a helper exception does not reach TxSend's disconnected-stop branch. Conversely UpdateVerNumber0x45 has already stopped before later field/API errors. BLE's receive buffer normalization to `[0]` and state reset occur after its supplied receive callback and can be skipped if that callback throws. Platform exception handling, scheduling and aliases remain external unknowns.

## PageSize / PackSize and saved page shape

The complete76-body scan finds **four literal PackSize reads**, two in each of the original `/appservice.app.js` and `/app-service.js` copies. Their full updater and BLE module literals are byte-identical. No named PackSize definition/simple assignment occurs; PageSize has initial0, stop0, and ready's `g/n.length` assignment. GetUid/TxSend definitions and all literal references/assignment sites are enumerated; dynamic keys, external writes, getters and prototype changes are not ruled out.

The four saved response files contain75 sequential pages, each1026B; total76,950B with all source sum16 CheckCodes matching. They carry PackSize1026 and **no PageSize field**. The code assigns updater.PageSize1026 but compares **response.PageSize != updater.PackSize**, different fields. With an ordinary unmodified exported object, `undefined != undefined` is false, so this specific check does not block the saved schema. Adding numeric response.PageSize1026 while updater.PackSize remains absent makes that comparison true. No blind property fix is proposed, and this does not prove the entire ready path succeeds under arbitrary runtime aliases/values. The algorithm itself is not hard-coded to1026; each page length is checked later by Write against the average.

## UID helper and transport boundary

The updater helper delegates to `App.getUidUint8Array(buf)`, whose complete source is `buf.length>=18 ? buf.slice(4,18) : new Uint8Array(14)`. Under ordinary buffer semantics this supplies14 bytes, not just the12 bytes used by getinfo's24-character ID (`slice(4,16)`). Positions16 and17 are additionally included; their meaning is not guessed. A short buffer gives14 zeros; undefined/null/malformed inputs can throw. S/U/E payload construction is mode plus this14-byte result; R uses BE16 index plus the result. This report constructs none of those UID-bearing frames.

The BLE tx source frames `55 7F type lenBE16 payload sum8(type+len bytes+payload)`, chunks at initial20 payload bytes, uses MTU-event `ATT_MTU−3`, and upper-clamps244 without a positive lower gate. A1026B page gives a1032B frame under the saved schema. The original literal `txData` state object is overwritten by a defineProperty function; tx dynamically hangs index/buf on that function object. Success callbacks advance the shared index, reset chunk retry, and send the next chunk; failures resend while preincremented retry<10 (at most10 attempts for a single uninterrupted failing chunk). Reaching that transport limit does not call updater.stop. New tx calls replace shared index/buffers; neither TxSend's return nor queue submission proves delivery/ACK. `connIsOK` uses an && chain and can return a truthy identifier string, not necessarily Boolean true.

Ten inert literal counterfixtures reject changed retry limits/callbacks, property comparison, UID slice, error-stop behavior, E timer cleanup, transport retry, Verify semantics and E-stop order. These are source-fact gate checks, not executed-JS behavioral tests.

Read-only replay from the workspace root:

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-ota-handoff-2026-10-21/updater-flow/check-updater.py --check
```

The replay only reads the original local APK and saved response metadata/bytes. No API request, BLE/flash operation, JavaScript evaluation, target execution/emulation, real UID packet, ROOT/D modification or OTA-readiness claim occurs. This scope stops writing after seal/readback.
