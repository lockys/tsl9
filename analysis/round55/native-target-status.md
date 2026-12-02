# R55 原機與可燒錄條件

最終目標仍是原硬體可啟動且由原藍牙OTA載入的C/C++ BIN；目前25物件ET_REL。

| 條件 | 本輪已確認 | 尚缺 |
| --- | --- | --- |
| 服務事件入口 | 112BE/196B0、7函式352指令992B，原事件優先與raw回傳 | 120個UND，包括15378及13156/13CC8下游 |
| 共享本體 | 1950C6B強hidden alias，舊247實體/272名稱/25aliases/441RO保持 | deferred程式/資料與所有真實綁定 |
| 記憶體/ROM | 原PC-relative、GP與ROM數值引用；C790舊符號共用 | initialized payload、最終layout、ROMslot內容/語義/ABI、GP/stack/IRQ |
| 建置 | C/C++25物件、254實體/280名稱、53public26hidden120UND878reloc | 完整閉合、最終短分支/位址、ET_EXEC與BIN |
| 原硬體 | 固定serverV4.1.00 Runtime/BOOT | MCU/PCB/residentROM、原機V4.1.60 dump及相容性 |
| 原OTA | 既有離線更新通路證據 | BOOT接受layout/metadata/checksum、實體BLE寫入、重啟/功能驗證 |

C prototype承載原register-level入口；靜態指令一致與ET_REL不是原機啟動或OTA證據。完整替代/混合下層方案仍未決定。未執行target、模擬或操作硬體，尚無可燒錄BIN。

