# R67 原機映像狀態

已補上啟動鏈18CAA的原生C/C++50B／14指令本體，保持兩次LW32、六次SB與完整register效果，沒有讀取實際識別值或改動caller檢查。直接UND由221減為220。

| 項目 | 證據 | 未證明 |
|---|---|---|
| identity unit | C/C++同SHA、1072B ET_REL、原50B相同 | 實體UID地址與MCU |
| 平台 | 279physical，舊32component SHA不變 | 其他220依賴／完整功能 |
| 相對layout | 同SHA、134352B ET_REL，reset148B無填充 | 最終VMA/LMA／硬體啟動 |
| 嚴格最終link | 220UND全數致命拒絕 | 可執行映像或BIN |
| host模型 | 各2540/0，原fixture不變 | 真實identity／ROM／OTA |

[完整證據](README.md)、[目的目錄驗證](destination-verification.json)。目前無可供原機藍牙燒錄的BIN。

