# v4160 opaque payload 原始資料盤點

唯讀檢查 formal `src/native/tx_candidate/full-image-payload.json` 的第一個 range，對照現有 `experiments/v4160-six-leaf-aggregate/run-01/reference.bin`。JSON 完整位元組 SHA-256 固定為 `78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a`；reference 完整 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，長度 76800 bytes，映像基址 0x8000。此 reference 為既有實驗的參考檔，不表示獨立原廠 provenance。

`[0x14056,0x14c8a)` 對應 BIN offsets `[0xc056,0xcc8a)`；3124 個 opaque payload bytes 全部與 reference 相同，slice SHA-256 `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983`。這是 JSON 中的原始載體盤點，不是目前 builder 一定直接選用這些 bytes 的主張。第二個 JSON range 不在本次盤點範圍。

```sh
python -B experiments/v4160-opaque-gap-audit-turn20/audit.py
python -B -O experiments/v4160-opaque-gap-audit-turn20/audit.py
```

測試在記憶體內實際更動 payload bit（並同步改其宣告 hash）、起止 offset、截斷、path 和 BIN bytes，分別驗證預期拒絕原因；也測 BIN 截斷。可用 `--json-path`、`--bin-path` 測輸入錯誤。正常和 `-O` 模式只有讀取及驗證真實檔案後才報 `local_checks_passed: true`；無論局部結果如何，全域 `passed` 固定 false、exit 1，因為這不是完整證明。無輸出檔或 BIN 複製。

僅為原始 bytes 比較；不是完整 preprocessing、CFG、純 C、目標執行、clang、硬體或可刷寫性驗證。
