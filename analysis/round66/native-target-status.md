# R66 原機映像狀態

C/C++已拆開無法同放原VA的兩個dispatch函式，並以linker組成連續148B reset區段。全278個已編入實體函式及1441B RO、43 aliases、221UND與1818relocations均保留。

| 驗證 | 結果 | 邊界 |
|---|---|---|
| C11/C++17平台 | 相同SHA、139232B ET_REL | 目前編入片段 |
| 相對配置 | 相同SHA、134120B ET_REL；reset148B無填充 | section內相對offset |
| 絕對配置 | ADDR assertion可通過但sh_addr仍0 | 最終VMA/LMA未證明 |
| 嚴格最終link | 221個UND全數致命拒絕 | 沒有executable／BIN |
| 主機模型 | 各2540/0，fixture不變 | 未證明硬體／OTA |

[完整證據](README.md)、[實際目的目錄驗證](destination-verification.json)。目標active，尚無可供原機藍牙燒錄的BIN。

