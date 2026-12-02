# Residual callbacks stage and delivery helper review

This independent scope reviews `scripts/stage-v4160-residual-callbacks.py` and `scripts/deliver-v4160-residual-callbacks.py`. The read-only checker imports definitions, independently reconstructs the new spec and calls only delivery `reviews()`/`verify_destination()`. It never invokes either main, compiles, executes a host test, runs RV32 or writes D.

The stage contract preserves the exact current GATT source baseline, sealed producer inputs and all old canonical obligations. Its four source/evidence files match their staged bytes; the staged spec must equal the independently reconstructed transformation, including318B code/0RO/two sections/two private NOTYPE0 symbols/24RELA. It adds no overlapping old storage, canonical definition, RAM/code/data view or table. The safe-resume rule allows an already copied file only when its hash equals the sealed source, while a different file or existing new spec is rejected. Parent's interrupted patch-output attempt is historical: it left four correct copies and no accepted spec; it is not a target failure or a passed earlier integration.

The latest D GATT destination receipt is pinned by its full99d000...44ca1 hash. Its4,253 protected/delivered union plus three metadata files gives4,256 preimages. Only the protected ROOT README is removed from postguards; its actual preimage backup and hash check precede updating it. All4,255 other guards remain exact. Source destinations are checked for containment, case-folded collisions, reserved metadata collisions and unrelated content changes.

The final delivery helper explicitly requires the adapted full-stage schema, actual adapter hash, current source pins, three640-section certificates bound to the reviewed object/witness, independent native/model seals and all six reset source pins/two actual host receipts. A frozen-entry failure or standalone pass cannot replace this stage. Fresh D native verification must retain strict31UND and reproduce the reviewed W artifact/witness hashes; the new D host model must independently pass C11/C++17 five groups/459,392 checks with exact source pins. Old build directories are not copied as new ROOT/model builds. Analysis artifacts remain evidence, not fresh D verification results.

Final `destination-verification.json` is created only after both fresh verification layers and repeated all-guard/file/backup readback. Earlier `delivery.json` records copied/preflight state. Neither is a physical reset/GATT/OTA assertion; ROM/ABI/IRQ/hardware and original31 canonical contracts remain open.

Recompute the final read-only review:

```powershell
python -B apk-analysis/tsl9-v4160-residual-image-2026-10-21/delivery-review/audit_helpers.py --check
```

When invoking the copied checker from D, select the original evidence workspace explicitly (no disk search or source copy):

```powershell
python -B C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-residual-image-2026-10-21/delivery-review/audit_helpers.py --workspace C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea --check
```

The checker runs helper `reviews()` from this authorized child directory rather than the W root. After the single intended README update, it verifies both the exact backup preimage and the live README's equality to the reviewed W source; the remaining guards are unchanged. `preparation.json` is the historical, explicitly non-integration preparation result. Its first delivery hash was sampled after the reported missing-certificate gates had already been fixed; it does not identify the earlier text preview. Final disposition is in `review.json`, and final sealing occurs only after the independent native receipt/doc pins are available.
