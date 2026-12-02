# Residual audit：隔離重建與絕對路徑綁定

本次離線；未改任何 pin、歷史收據或工作樹既有檔案，未接觸裝置。以下不是原 residual gate 的完整通過聲明，也不是硬體、OTA 或可燒錄性證明。

## 成因及隔離輸入

`inputs-v1.json` 的 12 個固定輸入中，現有工作樹僅 `src/source-manifest.json` 不符：期望 `9a236345dc8618eac74f3d0ed884294d71e1b37b6dead078dafe1bc447d30689`，目前 `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479`。前者可由 `git show d84eadd:src/source-manifest.json` 原始 bytes 取得，與 pin 相同；不代表整個歷史環境已還原。

隔離副本 `%TEMP%/tsl9-residual-isolated-jmcwxtm0` 複製必要目錄，僅在副本換成該 manifest，並依 manifest 的完整 inventory 排除 14 個較新 C/H 檔；完整路徑及各 SHA-256 在副本的 `isolated-removed-src.json`。隔離 Git 物件庫以 alternates 唯讀參照原 Git objects，供原腳本查詢歷史 manifest；未改原 Git。LLVM 為本機 NDK 27.1.12297006，原 residual 腳本的工具及其他 `L['pins']` 檢查成功。

原 residual 腳本在隔離樹仍失敗：`Owned build and exact unchanged inputs`。`scripts/verify-curated-source.py` 的 `inputs()` 以 `str(絕對路徑)` 作 dictionary key，`audit()` 直接比較原始 receipt；`commands` 也保存絕對 argv，編譯器 `unit.d` 則保存絕對 source/include 路徑。因此內容相同但根目錄不同，原始收據不能直接移植。這是 receipt 的位置綁定，不是修改 pin 的理由。

## 新鮮 CODE 建置：明確不是歷史收據

在隔離樹以未修改的 `scripts/verify-curated-source.py --tool-dir <NDK LLVM bin> --build-root <隔離樹>/build/curated-source/NEW-ISOLATED-RECEIPT-NOT-HISTORICAL` 實際新編 500 個 origin/curated、C/C++ 物件，250 個比較通過；再以原腳本 `--replay` 新收據通過。這不是完整 firmware link 或原 residual gate。

- 歷史 CODE receipt SHA-256：`bcce26a727f65bf38f7620fb358bf86b702f7188f5bb1fc80d9fb9a94684b736`。
- 新生成 receipt SHA-256：`d3d3864555753f9c283552404e95b5146985e6a01b8fc41578e0ee028442bfa2`。
- `results` 完全相同，schema、工具記錄、resource 路徑及 resource log hash 相同；兩者各 320 個輸入 hash 的多重集合相同。新收據經原 replay 實際檢查各路徑和內容。
- 各有 1501 個 artifact；1001 個 hash 相同，差異恰好是 500 個 `unit.d`。逐檔將舊專案根路徑換成隔離根路徑後，500/500 bytes 完全相同。新舊每個差異檔案及兩個 hash 的完整清單保存在隔離樹 `EXACT-DIFFERENCES-NOT-HISTORICAL.json`。receipt 的 input keys、commands 和 dependencies 亦因絕對路徑不同而不同；不是 byte-identical 歷史收據。

## 其餘 residual 檢查：有界部分重播

隔離樹 `replay-excluding-source-proof.py` 使用原 residual 腳本，但明確以保留 measurement 中的 `source_proof` 代替會因歷史絕對路徑失敗的 `L['source_proof']`；其餘程式碼未改。此部分重播成功：原腳本本身的凍結輸入、`L['pins']`、實際 C/C++ diagnostic ELF 和原位址 link audit、coverage、data-access 分析等後續檢查通過。輸出 `PARTIAL-REPLAY-NOT-ORIGINAL-GATE.json` 有明確 bypass 標籤。新編 500 物件的原腳本 replay 是獨立證據，**不等於** residual 內整個 532 物件來源證明已重播：另外 32 個 DATA 物件的該來源證明尚未獨立完成，原始 residual gate 仍不能宣稱通過。

所有暫存輸出皆為離線診斷，沒有新 BIN、目標執行或網路操作；其餘既有工作樹修改未處理。
