# V4.1.60 exclusion：本地唯讀盤點

`python -B scripts/inventory-v4160-exclusions.py` 輸出 JSON；`python -B -m unittest discover -s tests -p test_v4160_exclusion_inventory.py` 在暫存副本執行負向測試。盤點不執行建置、目標程式、模擬器或硬體，不輸出 payload bytes。所有位址為半開區間。

| 排除區間 | bytes | 來源區段 SHA-256 | 建置中用途 |
|---|---:|---|---|
| `14056..14c8a` | 3124 | `7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983` | JSON 原始 bytes 是 85 個編譯片段逐段比較基準；實際 selected 為片段串接，之後再包成 byte array 編譯。不是語意重建。 |
| `1a69c..1a6a0` | 4 | `03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4` | JSON 原始 bytes 直接選作 defaults provider；名稱不證明內容含義。 |

兩段直接來源均為 `src/native/tx_candidate/full-image-payload.json`（檔案 SHA-256 `78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a`），其描述宣稱 opaque original candidate bytes；這不是獨立認證其歷史來源。輸出 JSON 列出每個片段區間、helper、`.inc` 路徑與檔案 SHA-256、相應參考區段 SHA-256；檢查連續無重疊覆蓋。這些區段 hash 來自 payload，並非獨立來源見證。`scripts/source-ota-epilogue.py` 定義編譯與定位；`scripts/build-v4160-source-candidate.py` 驗證每個片段、與 selected spans 交錯、比對 conditional link 及固定完整映像 digest。盤點依 builder 的比較式靜態提取，不代表重跑了這些編譯或最終組裝。

本地輸入 pin 以 `scripts/local-candidate-input-snapshot.json` 為準：工具／配置與 85 個 fragment 的路徑及 hash 可在該檔查閱；`src/source-build-manifest.json` 及其來源檔由 `python -B scripts/check-local-candidate-contract.py` 另行驗證。此清單不是對所有間接 include、工具鏈或環境輸入的完整依賴追蹤；LLVM 由呼叫者提供，版本和二進位未由此盤點固定。固定本地 hash 不是歷史來源認證。Builder 呼叫 `build-source-spans.py` 和 `verify-conditional-full-payload-link.py`，後者有自己的條件連結依賴；詳見它們及 `analysis/explicit-carrier-provenance.md`，不可把本靜態盤點當完整可重現建置證明。

尚未證明全域索引界限、RAM ownership、已安裝 resident ROM、語意、硬體或 flash 相容。原 APP 源碼覆蓋查核的另外 298 bytes 缺口不同於此 3128-byte exclusion；見 `experiments/tsl9-APP-residual-access-audit/readme.en.md`。負向測試在複本中測試刪除／變更 snapshot、payload、builder、helper、片段及重算 payload 內部 hash；不修改產品或原始輸入。
