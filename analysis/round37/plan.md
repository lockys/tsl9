# R37 原生初始化缺口

前輪 R36 已由真正目的地唯讀稽核確認：214 產品檔、80 分析檔與 8 個 ET_REL 物件；前輪分類為 progress，目標仍 active。

1. 固定 V4.1.00 Runtime identity；從完整本體核對 9A20、19490、9E66 與四個 RCC helper，包含早期 RET 後的另一分支。
2. 用 C11／C++17 原生來源與必要 inline assembly 保留完整 register／CSR／MMIO 時序，以真正 RED 編譯失敗建立測試覆蓋，再移植完整本體。
3. 連入目前七物件 platform，保留 R36 的 86 個函式、向量及所有既有本體。只關閉實際已實作的 3 個 caller symbol；不配置猜測 SRAM、不補 dummy。
4. 獨立審查 clock／IRQ 與 delay／watchdog；核對原始 byte、relocation、目的地 C／C++ 與備份，保留分析與限制。

安全邊界：全程離線，不執行或模擬原 firmware，不做網路／BLE／CAN／UART／Flash，不解 secret constants 或 dispatch body。只更新已授權 re-tsl9 產品與本輪分析。實體 MCU、ROM、RAM 初始化及 OTA 均仍是必要未完成條件；未達條件不稱可燒錄。
