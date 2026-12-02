# R50 原機／可燒錄條件

最終目標仍為原藍牙OTA可寫入原硬體的C／C++ BIN；目前只有21物件ET_REL與靜態證據。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | 固定server V4.1.00 Runtime／BOOT | MCU／PCB、原機V4.1.60 dump與差異 |
| 資料路徑 | 12AC0→82C8與8CFA真body | 3directcallee＋9callback refs及全生命週期 |
| 記憶體 | C790新UND、B18C重用既有BLE state | 43layout/data原機綁定、有效指標／alias／配置來源 |
| ROM契約 | fresh reads、raw a0、寬度與寫入順序保存 | ROM／table／version、copy／register／event效果與callee-saved ABI |
| 建置 | 229physical／244names、76032／76152B／615reloc | final ET_EXEC、memory placement、short-branch範圍、完整BIN |
| IRQ／OTA | 舊20raw與353B RO、82/62vector保持 | GP／stack／IRQ／callback ABI、image metadata／checksum／BOOT相容性、實體BLE OTA與啟動實證 |

未執行原或重建target／模擬、未連網或操作硬體。完整替代／混合原下層仍未決；本輪ET_REL不可刷入原機，尚無可燒錄BIN。
