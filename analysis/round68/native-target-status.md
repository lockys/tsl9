# R68 原機映像狀態

已以C11／C++17原生來源補上935C初始化檢查與三個必要callee，共216B／87指令。包含RV32 inline assembly；保持真假結果與未知ROM呼叫，沒有啟用生成器或成功stub。

| 項目 | 已驗證 | 尚未證明 |
|---|---|---|
| 新unit | 四本體／六reloc，C/C++同SHA | ROM4004C provider／參數單位／硬體ABI |
| platform | 283physical／327名稱，219UND | 完整原機功能／MCU與resident環境 |
| layout | reset148B，無padding，135424B ET_REL | 最終VMA／LMA／IRQ／stack |
| strict link | 219UND全數致命拒絕 | executable或可燒錄BIN |
| host | 各2540/0，fixture不變 | 原始韌體執行／硬體或OTA |

[完整證據](README.md)、[目的目錄驗證](destination-verification.json)。目前無可安全透過原藍牙OTA燒錄的BIN。
