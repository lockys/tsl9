# Candidate selected section 逐段歸屬（離線、有限）

`scripts/audit-candidate-section-owners.py` 接續明示 carrier 盤點，針對 `build-source-spans.py` 產生的 `selected/build`，逐一讀取 linker script 的 6,266 個選定輸入 section、輸入物件、aggregate 與最終 ELF。檢查輸入 section 名稱唯一、物件 bytes 等於 aggregate 的 prelink bytes、最終 section 位址與長度，以及最終 bytes 等於固定 SHA-256 的候選映像對應位址。另核對 73,672 bytes 的既有 prelink / linked digest；輸出每段半開區間、來源單元、兩個 digest 及輸入 relocation 數。TX 是明確例外：歸屬到 TX postpass composite，而非已被替換的 transport-frame 單元。這不解析 TX composite 內部來源。排除的 3,128 bytes 依先前明示 carrier 文件處理，不在本清單。

可重現命令（先以專案既有 `scripts/build-source-spans.py --tool-dir <LLVM-bin> --out <新建的專案外目錄>` 建立，過程不讀硬體）：

```sh
python scripts/audit-candidate-section-owners.py <out>/build artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin > section-owners.json
python scripts/audit-candidate-section-owners.py <out>/build artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin --mode cpp > section-owners-cpp.json
# 設 TSL9_SELECTED_BUILD=<out>/build 後執行完整測試
python -m unittest discover -s tests -p test_candidate_section_owners.py
```

已對現存離線 build 的 C 和 C++ 結果測試：最大**按選定 linked bytes 計的來源單元**是 `src/native/receive/remaining_record_dispatch.c`，568 sections / 6,022 bytes；其輸入有 500 條 relocation，467 sections 的 prelink 與 linked digest 不同。後續四名依序是 `action_dispatch.c` 4,916、`record_field_transitions.c` 3,733、`registered_callbacks.c` 3,220、`selector_notifications.c` 3,200 bytes。這是排定深入調查的優先順序，不代表這些 bytes 都以 raw 機器碼輸入，也不是原始機器碼的最大來源排名。

例如 `[0xb584,0xb594)` 對應 `.text.tsl9_record_dispatch_provider_b584`，來自上述最大單元，16 bytes，零 relocation，prelink 與 linked SHA-256 均為 `659db4af3417248f08313742cd44538098daf1a4d9e4a30842e41a4f906fc44c`。該函式混用 register-bound C 與固定 `auipc a0, 0x20001` / `ret` 指令文字：這是原始指令形狀被引入的一個確切位置，**不是**十六進位 raw-byte initializer，也不能據此判定整段語意已重建。沒有安全依據在本次替換其 PC 相依指令。

限制：歸屬由輸入 object section 名稱與 bytes 確認，不是逐 instruction 的來源分類，不能區分編譯器產生與人手轉錄的所有原始指令；不能從結果宣稱完整原始 bytes coverage。提供的 build 目錄必須由上述 build 自行新建，物件本身不證明編譯來源或編譯過程；既有 manifest 的雜湊檢查也不是可重現建置的替代品。未分析其他 APP 區域、ROM、RAM 語意及硬體行為，未刷機。
