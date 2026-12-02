# 下一步與完成門檻

1. 將已知 slot / record 消費契約接到具體功能路徑。197BE 支持 BLE storage-hook 推論；實際 OTA receiver 的命令解析、目的區域、錯誤與版本檢查仍需獨立證據。不得因含 Flash 程式就命名成 OTA 入口。
2. 原 resident 內容、slot word 初始化及低 RAM 執行片段尚缺。V1.40 宣告與已保存 candidate snapshot 可作交叉參考，不能替換原 V1.3 resident 或用同數值 ABS/stub 閉合依賴。
3. 追 literal 消費狀態的生命週期與寫入者。1A638 的 u8 初值、未知呼叫的 mutable alias 及保存暫存器條件尚未成立；不得補一段猜測的 6-byte carrier。
4. 既有原始指令整合仍為 614 allocations / 7,238 RELA / 31 UND，這輪的可讀 host 模型不改其連結契約。下一步若轉成原機執行層，須另證原暫存器 ABI、RAM/stack、GP、IRQ、MMIO/Flash geometry 與時序，並保持普通返回值與物理成功的區別。
5. 實體型號、原機 ROM 與實際 OTA 接受/復原條件仍未證明，不能宣稱重建 BIN 可刷。使用者目前無法讀晶片印字；不重複索取。繼續可從已提供資料完成的離線工作；不擴大網路或硬體操作範圍。
