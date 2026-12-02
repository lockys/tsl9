# R47 原機／可燒錄條件

目標仍為可由原藍牙OTA寫入原硬體的C／C++ BIN；目前為18物件ET_REL與靜態證據，沒有可燒錄BIN。

| 條件 | 已確認 | 尚缺 |
| --- | --- | --- |
| 來源與硬體 | 固定server V4.1.00 Runtime／BOOT身份不變 | MCU／PCB、原機V4.1.60 dump與差異 |
| 原生功能鏈 | 1290A兩條caller及五函式730B相依鏈接到真定義 | 6directcallee＋8callback refs、完整功能與生命週期 |
| 硬體介面 | ROM／MMIO原參數、fresh讀與rawchannel／截位保存 | resident ROM/table/version、MMIO及GP363／clock效果 |
| 資料與IRQ | 沒有新增配置；原353B RO與82/62向量保存 | 21layout/data、pointer有效性、stack、IRQ／callback ABI |
| 建置 | 187physical／200names；60524／60644B，481reloc | final ET_EXEC、memory placement、short-branch範圍、完整BIN |
| OTA與啟動 | 固定BOOT及歷史OTA模型保留 | image metadata／checksum／BOOT相容性、授權原機BLE OTA與啟動實證 |

rawchannel gate只比較低8但後續用完整值、partial stack／ROM live a2與原返回皆保留，不宣稱physical time／hardware success。沒有原或重建target執行／模擬、網路或硬體動作。完整替代／混合保留原下層仍未選定，不擅自決定；不可刷入本輪ET_REL。
