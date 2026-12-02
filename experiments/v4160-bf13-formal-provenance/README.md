# BF13 formal provenance — offline, incomplete and fail-closed

`probe.py` **always exits 1**. A completed local diagnostic prints `INCOMPLETE_FAIL_CLOSED`; an error prints `FAIL CLOSED` to stderr. Neither is acceptance. No Git, network, target execution, installation, HEAD/index, partial fetch or uncommitted tree inventory is used. This experiment does not change the carrier-link experiment. Its temporary snapshots and compiler/linker products are created only under this directory and deleted.

## What is checked locally

- Every required file below is checked against both exact SHA-256 and Git SHA-1 blob framing (`blob <size>\0<bytes>`). These are **local snapshot pins, not independent remote fingerprints**. The manifest pin itself is not established as published.
- Exact curated/origin bytes, unique source-manifest and build-manifest file/unit mappings, no replacements, hash fields, and the entire ordered `runtime-reset` C11/C++17 flag arrays are checked. The profile arrays in `probe.py` are independent literal expectations, not simply echoed from the manifest.
- The prior probe and its schema harness are verified and executed directly from the same bytes, never imported from pyc. The prior probe independently rereads its inputs with SHA-256 pins, snapshots the reset source and both leaves, actually compiles both profile variants, checks the header trace and builds/inspects the full, GC and final artifacts. The existing harness checks both languages, exact artifacts, leaf bytes, the complete *existing* negative-case names and reasons, and mutates its report schema. See `../v4160-bf13-formal-carrier-link/README.md` for the precise artifact checks and their limitations. The two leaf profiles differ from the reset profile; no ABI claim follows.
- Tests make isolated copies of **all 11 pinned inputs**, removing and corrupting each; they separately mutate the relevant manifest fields, omit/duplicate each mapping, mutate every argument in both profile lists, and check exact rejection categories. A hash-valid hostile reader pyc in the copied tree is proven executable by ordinary import, then the real pinned prior diagnostic runs successfully with that same copied tree and still fails closed. The new entry point is executed from its already hash-checked bytes. Both normal and `-O` are exercised. A fake evidence argument is rejected; no missing remote evidence can become PASS.

## Essential files for independent remote checking

The last three files identify the prior diagnostic and test suite as well as its runtime inputs. The stale-pyc test is pinned as part of the prior test-set identity but is not executed here (the isolated test above does not touch the prior experiment). New `probe.py` and `test_probe.py` in this directory are also needed to replay this experiment. The table is **not** a claim these files belong to any remote commit. SHA-1 is Git's blob ID, not plain file SHA-1.

| Path | SHA-256 | Git blob SHA-1 |
|---|---|---|
| `src/source-manifest.json` | `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479` | `66de11cd6310fb3e08cd1710a5a0f2aac84dc6e6` |
| `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` | `a4f5b767f84bcbc3a77297d18276b806c0085285` |
| `src/native/startup/reset_data.c` | `02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec` | `74cbbaaf5b02c729a1acd82ccad58c56d95c25c5` |
| `experiments/tsl9-runtime-reset-clock/src/reset_data.c` | `02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec` | `74cbbaaf5b02c729a1acd82ccad58c56d95c25c5` |
| `experiments/v4160-bd5a-symbolic-c/candidate.c` | `bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7` | `0d5507f9a660ffb04ef23ea778224010ff6528b2` |
| `experiments/v4160-bd64-symbolic-c/candidate.c` | `9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd` | `f21a73487d6b7a60f11e3d5c2599cd22e8c14854` |
| `experiments/v4160-bf13-formal-carrier-link/elf.py` | `64eab54b9a1bc9adc9c9bfc5c47685c61947cd5c5e76401ec58064ccf319d1eb` | `c191ab22d5cd9e405670aed10c96d254ff29c601` |
| `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` | `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` | `e6cd0db8bd7d460a16967a5df9eadb42b04fa00d` |
| `experiments/v4160-bf13-formal-carrier-link/probe.py` | `c2103ea669c88827bb08476feff5b07c75a6f2ee7c0bb66763b3d9efea07705d` | `7c8e0ea30b714dc259b4bc1a81ee44b987b4ef2c` |
| `experiments/v4160-bf13-formal-carrier-link/test_probe.py` | `a9c70811d9c7732490c8e1692869ce820be9e30a005958f5e86ae1774eb18c76` | `fac3c2bad4fedf3c02306f7c1304f6086b5f90b4` |
| `experiments/v4160-bf13-formal-carrier-link/test_stale_pyc.py` | `6a24cba13206ba7b0fa729435408972a389625a017f1f4ec9613407f8ecee96d` | `cc362da430817ef2c0ef018aab2c2c2ce40b97a8` |

Other runtime identities: Clang `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`; LLD `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`; resource `stdint.h` `7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`. Paths and full prior diagnostic are in the prior probe. Pinning these is not a toolchain or operating-system trust proof.

## Evidence still needed

**Remote membership: UNKNOWN. Clean replay: UNKNOWN.** No independently pinned GitHub repository/commit/tree receipt was supplied; local blob IDs and previous local notes cannot establish remote tree membership. The foreground agent must independently identify the intended repository and immutable commit, obtain an authenticated tree response with exact paths, modes and blob IDs (including truncation handling), and compare the table; independently fetched raw blob bytes can corroborate IDs and SHA-256. This implementation deliberately has **no receipt ingestion or trust mechanism**: adding such a verifier requires an independently supplied trust anchor, and a caller-provided self-consistent JSON alone would not prove publication. Even a verified tree membership does not prove clean replay or trusted compiler provenance. The prior ELF/negative matrix remains incomplete as documented there; this experiment does not claim exhaustive input, ELF, include-injection, or adversarial OS coverage.

TOCTOU remains: the outer identity check and prior probe reread files; the prior probe verifies the bytes it consumes but tool/header/source paths may be replaced while a process is running. Python, system libraries and the OS are not pinned. No sandbox is claimed.

## Run

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -I -B experiments/v4160-bf13-formal-provenance/test_probe.py 0
& $py -I -B -O experiments/v4160-bf13-formal-provenance/test_probe.py 1
```

Both tests passed locally; they check the actual new probe exit 1 and diagnostic report, as well as the isolated poisoned-pyc replay. The test checks the new probe source hash but is not independently authenticated itself. No target binary is executed.
