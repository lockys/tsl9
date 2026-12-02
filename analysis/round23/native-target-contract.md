# 原機 C/C++ 韌體目標與驗收條件

目標：產出可由原 TSL9 藍牙 OTA 寫入、能在相同硬體啟動的替代 Runtime BIN。本文件不授權刷寫；目前工作維持離線。

## 已確認

固定 Runtime 為 76,800 bytes、分析基址 0x8000；固定 BOOT 為 12,288 bytes、基址 0x1000。入口、gp／sp、vector、ROM handoff 及 OTA 頁格式已按原始 bytes 審查，見 [原機建置審查](hardware-build/README.md) 與 [133 項靜態核對](hardware-build/verification.json)。這兩份 server payload 不代表使用者硬體的完整 flash dump。

既有 NDK 可編譯通用 RV32；先前四個 object 僅為 ELF ET_REL，沒有原機 linked ELF／可啟動 BIN。host 的 known-mask／RAM 物件不能直接成為目標記憶體配置。

## 待定設計

已詢問使用者是否允許保留原廠 startup／BLE 等下層、只替換 C/C++ 功能的混合映像，或要求整個 Runtime 都重建。尚未收到選擇，因此兩條路都沒有被當成已核准的目標設計。

| 路線 | 所需工作 | 必須證明 |
| --- | --- | --- |
| 完整 Runtime C/C++ | 獨立 target runtime、startup／linker／vector／IRQ、ROM／radio／Flash／CAN／SPI／watchdog、所有必要功能 | 真實板身份、SDK／ROM ABI、記憶體使用、啟動鏈與映像接受規則 |
| 保留原下層的混合映像 | 固定原映像身份、可重用 ABI、函式替換範圍及離線差分檢查 | 使用者接受此範圍、可用空間／跳轉／重定位、狀態生命週期及相同啟動與更新契約 |

兩條路都需要確切 MCU／PCB 與恢復條件。版本字串前綴、候選 SDK 或通用 ISA 編譯成功，不能證明同顆晶片或 ROM 相容。

## 後續工作與停止條件

1. 繼續以固定證據把 A212 等必要下游移植到 C；維持 host oracle，未閉合依賴明示停止。
2. 建立目標結構契約與拒絕不完整映像的離線驗證器；未知欄位不得自動補值。
3. 在硬體與設計選擇確認後，另建 freestanding target runtime；每個 section、ROM slot、中斷與暫存區有證據。
4. 產出 linked ELF／map／raw BIN 及可重現 manifest，核對入口、sections、relocations、保留區與 OTA 頁界限。
5. 只有取得明確台架測試範圍、備份與恢復條件後，才另外安排原機驗證。離線通過不等於可刷寫或可啟動。

未取得原機身份、啟動／ROM／更新接受契約前，不宣稱 BIN 可安裝；本輪也不產生帶有此宣稱的檔案。
