# R35 原機與OTA條件

| 條件 | 本輪軟體證據 | 尚未確認 |
| --- | --- | --- |
| 觀察向量非零handlers | 所有實際target已有函式，兩剩餘CAN／TIM已接入 | 真實硬體槽數、routing、priority／nesting／context |
| CAN完整IRQ＋helpers | 3函式308B，FIFO release／slot／ROM ABI契約明列 | raw DLC／extended StdID／ID0條件、硬體filter、ROMcopy與共享queue實際安全 |
| Timer完整IRQ＋clock／stop | 3函式502B，18PCpairs及6calls保留 | 原signedDIV條件、callbacks、ROM104／124與硬體frame |
| PC相對共享RAM | 兩明確layout symbols，19HI/LO配對 | 固定RAM所有其他consumer／initializers、最終binding與範圍 |
| 壓縮C.JAL | 保持2B及RVC_JUMP兩筆 | 最終±2KiB距離及目的地配置 |
| 其他啟動／Runtime配置 | 原7layout UND仍保留 | 完整Runtime entry、data／bss／ROM與整機初始化 |
| 最終BIN／OTA | 未完成 | MCU／ROM身分、功能與stack、真實更新封裝及安全刷寫驗證 |

目前9個UND皆是配置符號，不代表ROM指標／動態callback或原機ABI已獲證明。僅離線native source／ET_REL與byte proof，不能當作可啟動或可藍牙燒錄BIN。固定來源server V4.1.00仍不同於原機V4.1.60。

