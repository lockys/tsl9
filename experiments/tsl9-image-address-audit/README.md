# Resident 入口與映像地址稽核

離線執行 `python -B experiments/tsl9-image-address-audit/check.py`；測試 `python -B -m unittest discover -s experiments/tsl9-image-address-audit -p 'test_*.py'`。固定大小及 SHA-256 失配即拒絕。檢查的是明確宣告的連續平面映射，不解析任意 HEX／ELF，不搜尋整個 repo；正例為合成資料的地址計算，不是原機證明。

| 證據 | 名目半開地址範圍 | 0x40000 四 bytes |
|---|---|---|
| 留存 runtime（關聯 V4.1.00）| [0x8000,0x1ac00) | 不涵蓋 |
| 留存 BOOT（候選映射）| [0x1000,0x4000) | 不涵蓋 |
| ID2966 V4.1.60 TX 整合 APP | [0x8000,0x1ac00) | 不涵蓋 |

APP reset 跳到 0x40000 的指令證據與 BOOT/APP 的條件式銜接見 [bounded boot shape](../tsl9-bounded-boot-shape/README.md)：跳轉目標不是目標處的 bytes。上述範圍只根據各自已分析的名目基址及檔案大小；V4.1.00 不是 V4.1.60 實機 dump。兩個留存檔含 V1.3 前綴也不代表含完整 resident，見 [本地來源記錄](../../analysis/public-hardware-2026-10-20/local-evidence.json)。

另一份 [WCH V1.31 參考稽核](../../analysis/resident-copy-reference-2026-10-21/version-audit/README.md) 記錄 0x40000 入口及初始化映射；[分段連結](../tsl9-sparse-resident-link/README.md) 記錄候選參考缺 [0x6eb2c,0x6eb30) 四 bytes，且單純四 bytes 即可讓診斷連結通過。因此即使參考入口有 bytes，也不等於同版本原機 resident、完整啟動鏈或 ABI。既有證據不能提供已確認安裝於 V4.1.60 原機的 0x40000 provider；不能以 APP 填充、將不同版本拼接或將無 PT_LOAD 診斷 ELF 當 ROM。要推進需可溯源、版本與設備對應的 resident／完整 Flash 及獨立 ABI、啟動與實機驗證；本工具不輸出或刷寫映像，也不判定可燒錄。
