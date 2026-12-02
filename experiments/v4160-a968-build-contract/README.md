# A968 build contract — 單一 unit 的離線實驗

只檢查 `state-leaf-reads`，不是所有 unit，也未正式接入建置、manifest generator 或原 verifier。原 origin、curated 各自新鮮編譯 C11/C++17，先直接比較雙方，再分別對照 derived-schema 已獨立固定 SHA-256 的 provenance `run-01/receipt.json` 原始 facts；derived、split 也逐項對照該 receipt 及其 delta。flags 和來源 pin 不放寬。

receipt 的 `facts()` 僅有 allocation bytes 的 hash 和部分 symbol/relocation facts。為補足此限制，本目錄固定 `baseline.json` 的 SHA-256：original/derived/split facts 取自 provenance `run-01` 對應保留物件，其 SHA-256 先與上述已 pin receipt 的 object_sha256 驗證；再擷取所有 allocated sections 的實際 bytes（NOBITS 無 bytes）、所有 symbol（包含 binding/type/value/size/visibility/section）和 relocations。此本地 baseline 不是獨立的原始韌體證據；其保障依賴已 pin 的 receipt、保留物件及可信擷取，更新它必須另行審核，不能用當次被測輸出重建期望。STT_FILE 檔名因暫存檔路徑標準化，其餘不省略。PIC leaf 的 C/C++ 精確 section bytes、所有 symbols 和 relocations 另以 `check.py` 硬編碼固定，函數 bounds 由 parser 檢查；不是將本次 leaf 當期望。此檢查不代表 PIC 已連結正確或可用於韌體。

在 repo 根目錄執行：

```
python -B experiments/v4160-a968-build-contract/check.py
python -B -O experiments/v4160-a968-build-contract/check.py
python -B experiments/v4160-a968-build-contract/test_check.py
python -B -O experiments/v4160-a968-build-contract/test_check.py
```

負例透過實際 `check_inputs()`、`run()`、`check_facts()` 入口注入 pin、manifest、derived、flags、delta 與 PIC relocation 變更，逐項核對完整錯誤訊息；`run()` 的負例 mock 編譯及 facts，使用既有 receipt/baseline 當 fixture，並非 fresh build 證據。另行執行上面的 `check.py` 才是 fresh build。測試不修改既有實驗或原始檔；暫存檔自動清理，不執行物件。

尚未定點負測：`exact_facts()` 的 ELF kind 與 parser 的 function bounds、`run()` 結尾第二次 `check_inputs()` 的執行期間變更，以及 input pin 表中除 parser、manifest、curated source 以外的個別項目；這些不因上述負例通過而視為已覆蓋。

信任邊界：clang executable、parser 和 verifier 為固定 hash，但編譯器 DLL、resource headers、Python、OS、此腳本及 baseline pin 仍受本機信任，hash 並非簽章，且假設執行期間無並行竄改。parser 是既有有限 ELF reader，不是惡意 ELF 安全驗證器；不證明超出所擷取 facts 的 ELF metadata。未執行完整 `metadata()`/`audit()`、所有 unit、aggregate 或 unresolved inventory；未執行韌體、模擬器或硬體，不可刷寫。
