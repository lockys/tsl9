# Independent APK OTA source reference review

The unmodified `ready()` path **can pass its size guard with the saved response schema**, assuming ordinary unmodified object prototypes and successful preceding page validations. The saved responses omit `PageSize`; the OTA singleton omits `PackSize`. Consequently the actual comparison evaluates as `undefined != undefined`, which is false. This is a language-semantics inference from static source, not observed app execution.

Adding a numeric response `PageSize=1026` while retaining the unmodified singleton would instead make `1026 != undefined` true and return `ErrInfo`. This hypothetical schema differs from every retained response. Therefore the apparent spelling mismatch does not establish that the existing saved API response necessarily blocks the app, and it does not justify a blind app change.

## New source evidence

`audit-apk-static.py` inventories and hashes **all 76 original extracted files**: 34 JS, 22 HTML, 10 JSON and 10 images. It scans every textual file, including both app-service bundles and page chunks, for all literal `PackSize`/`PageSize` references, then repeats the property-name search after Unicode escape normalization. No additional escaped property references occur.

Per bundle (`app-service.js` and `appservice.app.js`) there are exactly two `PackSize` occurrences, both reads in the size comparison/error message; there is no literal definition, assignment or import of a `PackSize` value. Each has eight `PageSize` occurrences: one singleton initializer, two assignments (`ready()` computed size and `stop()` reset) and five reads. All other 74 extracted files have no occurrence of either property. The exported OTA singleton is initialized directly; `var e=this` in `ready()` aliases that singleton. No source writes `e.PackSize`.

Direct consumers were traced independently: the update module calls `Check` and `ready`, the My page calls `ready`, the Index page calls `rxCallback`, and App `onHide` calls `stop`. These consumers do not define or assign either size property. App `getjson()` passes the `wx.request` response's `t.data` directly to its callback; it does not rename `PackSize` to `PageSize`. The response's numeric **`PackSize` is not read by this guard**: its right side is the local singleton's `e.PackSize`.

The original `miniapp/appservice.app.js` SHA256 is `98d0959f26747f9ec867dab56efe32cb3dfaa2769dd6aa32fd48679c3870a188`. These are original UTF-8 byte offsets, zero-based, end exclusive:

| Evidence | Original byte range |
|---|---:|
| OTA singleton `PageSize:0`, no `PackSize` | 66766..66900 |
| `ready()` `var e=this` alias | 67272..67327 |
| Assignment, comparison, error return, then `hexbuf`/`prepare` | 68448..68605 |
| `stop()` resets `PageSize` | 68809..68902 |
| `getjson()` response passthrough | 133725..133781 |
| BLE frame header and length | 122341..122470 |
| BLE checksum | 122470..122523 |
| BLE chunking | 122536..122613 |

`apk-static-audit.json` retains the exact source expressions, every property-reference offset/use, all module imports/calls, all 76 file hashes, original module slice hashes and current candidate manifest hash. Existing readable-module provenance was corroborated by independently slicing the original bundle and matching its recorded module SHA256. The old report's conclusion is not treated as new proof.

The dynamic-mechanism search found no `Object.assign`, `Object.setPrototypeOf`, `Reflect.set`, `Proxy`, `eval(` or `new Function` literal. Generic Babel `Object.defineProperty`/`__proto__` helpers exist; their existence alone does not supply a `PackSize`. This review does **not** prove absence of arbitrary computed-name mutation or an externally modified `Object.prototype`; neither was observed at runtime. The bounded result is a complete literal/reference search plus the named direct consumer trace, not a whole-program runtime alias proof.

## Saved response and page contract

All four retained `runtime-response-{0000,0020,0040,0060}.json` objects have `PageCount=75`, `BytesCount=76950`, `PackSize=1026`, and **no `PageSize` key**. Only their schema, non-identifying numeric metadata and file hashes are retained in the audit. No captured identifier, UID, VIN, response hex or credentials are printed.

Statically, `ready()` appends returned `hex` and `CheckCode` pages, requires final page count equality, decodes each page, requires its first two bytes to encode its zero-based page number big-endian, sums every decoded byte modulo 65536 and checks `CheckCode`, and requires the total decoded byte count to equal `BytesCount`. It then sets local `PageSize=total/page_count`, which is 1026 for the retained response metadata. Thus 75 pages contain 75 two-byte indexes plus 76800 payload bytes. Parent's separate transport audit establishes actual candidate/page-byte equality; this review establishes the source contract.

The source's BLE `tx()` formula agrees with that audit: `[0x55,0x7F,command,length_hi,length_lo,payload...,checksum8]`, with `checksum8=sum(command + length bytes + payload)&255`. A 1026-byte W payload gives **1032 frame bytes**. `txvar.mtu` is a BLE characteristic-value chunk limit, despite its name: callbacks assign ATT MTU minus three and `tx()` caps it at 244. ATT MTU 23 implies value limit 20, 52 chunks, last 12 bytes; ATT MTU 247 implies value limit 244, 5 chunks, last 56 bytes. No U/S/E or UID-bearing control frame was generated by this review.

## Limits

The recorded size guard alone can progress to `prepare()` with the saved schema. A complete app session still depends on the 24-character device identifier precondition, prior page checks, BLE connection state, actual peer responses, command/state transitions and the host environment. Static source/page compatibility does not demonstrate physical flash programming, BOOT/ROOT/resident ROM compatibility, target hardware identity, post-update boot or OTA success. `target_ready=false`, `ota_verified=false`, `goal_complete=false` remain unchanged. No JavaScript, synthetic JavaScript, target code, network or device operation was executed; the Python checker parses local text/JSON only.
