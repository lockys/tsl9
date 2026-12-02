# Source candidate：resident 直接連結缺口與入口定位（離線）

## 範圍與盤點

本盤點以目前 `scripts/build-v4160-source-candidate.py` 的條件式映像建置為準，而非舊版 readiness 快照。以選擇策略計，OTA `[0x14056,0x14c8a)` 的 3,124 bytes 現已由編譯片段重組，但片段並非直接物件連到最終 ELF；builder 的 3,128-byte opaque payload 仍是逐位元組比較依據。剩餘直接選取的 payload 是 `[0x1a69c,0x1a6a0)` 4-byte defaults，不應稱作可執行 code。其他來源仍可能包含原始指令或資料載體，不能以此宣稱整個 APP 已還原。見 `experiments/tsl9-ota-dispatch-inventory/README.md`。

較大的具體未直接連結部分是 resident 依賴：條件式 strict link 缺 `tsl9_boot_resident_40000`；其他三個資料 provider 為條件式別名，並未證明索引邊界或 RAM 所有權。WCH V1.31 參考含 17 個分離 segment、191,244 個資料 bytes，這是參考資料規模，不是證明 TSL9 所需或已安裝的程式大小。將參考稀疏連結只能消除被引用入口的連結錯誤，甚至僅四個入口 bytes 也能通過連結；不能證明 provider 完整。參考啟動第二段 copy 需 `[0x6eaa4,0x6eb30)`，參考只涵蓋至 `0x6eb2c`，最後 4 bytes 缺失；它不屬 APP 的上述 4-byte defaults。詳見 `experiments/tsl9-sparse-resident-link/README.md` 與 `experiments/tsl9-resident-initial-data-prefix/README.md`。

## 新的可重現定位

`scripts/check-resident-entry-site.py` 對完整候選與原廠解碼映像固定各自 SHA-256，再從兩者的 APP 基址 `0x8000` 定位並解碼 `[0x18724,0x18734)` 的四個 RV32 指令：

- `0x18724`: AUIPC t0；`0x18728`: ADDI t0,t0，兩者計得 `0x9008`。
- `0x1872c`: CSRRW x0,mepc,t0，將上述值寫入 mepc。
- `0x18730`: JAL x0，目標 `0x40000`；此為無 link register 的直接跳轉，不是函式返回證據。

兩個本機映像該處同為 `9712ffff9382428e739012346f70120d`。這直接定位了缺失連結的 APP 端指令，與 `src/native/startup/boot_original.c` 的 relocation 相對照；不是 resident 內容或實際執行的證明。雜湊固定的是本機標示的參考檔，不是原廠簽章驗證。靜態指令不證明此路徑實際到達、mepc 被後續採用、ROM 身分或 ABI。

```sh
python scripts/check-resident-entry-site.py --candidate artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
python -m unittest discover -s tests -p test_resident_entry_site.py
```

測試含合成正例、四條指令／跳轉目標變異、截斷及雜湊拒絕；本機兩項測試及實檔定位通過。參考檔若未隨 checkout 散布，須自行提供相同 SHA 的檔案。此工作不執行目標、不連接裝置、不刷機；無法證明可啟動或可燒錄。
