# R58 原機／BIN條件

**尚無可藍牙OTA寫入原硬體的重建BIN。** 本輪完整重建HAL19736與AHB helper，補上RAM8→GP384的原code寫入鏈；不能據此宣稱ROM指標有效或原機已能啟動。

| 條件 | 本輪已確認 | 仍缺 |
|---|---|---|
| LLE cache | 1973A讀RAM8、19740寫GP+384，338B原生碼核對 | RAM8值／建立者、入口GP保持、可呼叫性與IRQ ABI |
| RAM0／4 | 原main／BB IRQ讀取；公開RAMJT0／1對照 | 原機population、有效指標、時序與語義 |
| HAL流程 | 原checks／failure loops、cfg raw operands、ROM400A4與CRC/AHB→IRQ次序保持 | 真ROM內容、版本字串內容、18CAA／三callbacks、真執行結果 |
| 依賴 | 27物件、260函式、123真UND明列 | 全部功能閉合；消除UND不能靠dummy或任意地址 |
| 版圖／layout | 原GP／SP／copy／zero／vector與公開16K library RAM參考 | 實體MCU／PCB／ROM／容量、新VMA/LMA/GP/SP/stack/vector配置 |
| 來源版本 | server V4.1.00 Runtime／BOOT固定hash | 原機V4.1.60 dump與版本差異 |
| 更新／啟動 | 舊離線OTA格式／流程研究保持 | 連結映像、BOOT接受、擦寫界線、重啟與功能／實體OTA證據 |

後續優先核新HAL依賴與可合法取得的硬體身分／ROM證據，釐清RAM0/4/8建立時序，再做有證據的memory/linker配置。完整替代或保留resident ROM/BOOT的混合方案仍未擅自決定；本輪僅ET_REL，不產ET_EXEC/BIN或原地址綁定。

原19736必須保留ROM結果分流：失敗時原self-loop仍在。公開WCH V1.30/V1.40來源是對照，不能替代實體TSL9 ABI；global的RHS uint32_t cast也不能證明其C宣告型別。新原碼證明4B存取寬度，實際資料與指標值仍未讀。

新fixture binding只證明當前來源完整性，host2540檢查、native逐byte／reloc、82vector紀錄都不是物理IRQ數／ABI、stack最壞深度或原機啟動證據。RML_OK亦不是allocation／provider成功。

所有網路、韌體執行／模擬、BLE/CAN/UART/SPI/Flash與硬體操作均未進行。目標維持active。
