# R51 原機／可燒錄條件

目標仍是原藍牙OTA可寫入原硬體的C/C++ BIN。目前只有21物件ET_REL與離線證據。

| 條件 | 本輪確認 | 仍缺 |
| --- | --- | --- |
| 原reset memory | Runtime／BOOT各40指令，136/104B copy與35016/22840B BSS bounds | 實體RAM可用性、初始化data內容、正常執行效果 |
| RAM引用 | 原43layout/data origin可追溯，C790改用既有symbol | 現42layout/data的allocation、alias型別／生命週期與最終section配置 |
| callback／stack | GP384在BSS，RAM4/8在reset初始化區外；SPgap數值可算 | ROM安裝來源、指標有效性、總stack／巢狀IRQ |
| Native建置 | 229physical/244names、75992/76112B／54UND／615reloc | 3directcallee＋9callback refs、final ET_EXEC與短分支位置 |
| Hardware／version | 固定server V4.1.00 Runtime／BOOT身份 | MCU／PCB／residentROM、原機V4.1.60 dump與差異 |
| OTA／boot | 原vector／MEPC／JALx0值的靜態契約 | image metadata／checksum／BOOT接受、實體BLE OTA與啟動實證 |

未讀初始化data／opaque／callback table內容，沒有target執行／模擬、網路或硬體操作。未自動綁定final linker、未決定完整替代／混合原下層；仍無可燒錄BIN。
