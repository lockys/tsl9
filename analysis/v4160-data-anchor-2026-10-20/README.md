# ID2966：七個已觀察 bytes 與 1AB58 資料錨點

這是離線靜態分析／C11／C++17 重建增量，未產生可燒錄 BIN。本輪只增加 RO7；code 仍是 53,250 B，整合 RO 3,015 B、550 個非空配置、6,302 筆 semantic RELA。C/C++ merged object 與診斷 witness 各自逐 byte 相同，strict 仍拒絕 60 個真 UND。

## 證據索引

- `consumer-proof/`：原始 LBU／AND7／零值退出、HI／own-LOW、全部表示出的基址引用、目前已知入邊、534 相對表項／兩個 self-PC 域，以及已知活指標的最後使用。已獨立封存；不能由 bounded proof 推論任意 caller、alias 或 IRQ 已閉合。
- `native/`：只有七個原始 bytes 的實際 OBJECT7 模組、plan、完整 proof copy、C/C++ 編譯及實際 ELF／proof 反例。canonical standalone receipt `build/ed5c9ae777274367a21290f257f8085e/verification.json`，47 是總反例數。
- `engine/`：完整凍結父 verifier、AST／source diff、新獨立入口、原 92 個 guards 的保留審計與封存。部署入口 inline 新 gates，沒有分析 scope runtime sidecar。
- `integration-review/`：獨立 raw／ELF／relocation／symbol／source 審查與唯讀重播；`review.json` 與 `final-audit.json` 才是最後整合審查及 seal。baseline／consumer 預檢本身不能當成整合完成。
- `REPLAY-NOTES.md`：新入口及歷史證據重播界限。
- `NEXT-WORK.md`：完整目標、剩餘靜態義務與硬體／OTA 缺口。

## 主專案整合

`experiments/tsl9-v4160-startup/verify-data-anchor-extension.py` 使用 `evidence/data-anchor-integration.json`，先完整 fresh 重播上一階段的凍結 generic／callback spec，再加入唯一新模組。模組提供者分為繼承 539 與本輪新增 1，合計 540；繼承 code views2、relative32 expressions534。資料錨點1獨立記錄，不算 module provider、code view 或 allocated bytes。

完整 ROOT fresh receipt 位於 `experiments/tsl9-v4160-startup/build/data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6/verification.json`，SHA256 `7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc`。merged SHA 為 `409b69ab4d09c6a2a8d91c73305b60a72215ae4a99d85fe600dd4359c57f8e9c`，witness SHA 為 `64efce9f3e0643acae2b23f5f2e612adcd423c379f3340180cfd28917283709c`。

canonical 原 NOTYPE0 符號 `1AB58` 綁在真舊 RO8B carrier 的 section-end，partial ELF value8／原位址 witness value1AB58，size0、GLOBAL、default visibility。新 storage 僅 `[1AB59,1AB60)`；本模型不配置 byte0 section。LOAD／file padding 仍可能包含間隙，不宣稱實體 unmapped，也不宣稱原 C 物件相同。

目的目錄交付需先保護前階段檔案雜湊、備份唯一更新的 startup README、核對封存及原始來源，再在 `C:/Users/locky/Documents/projects/re-tsl9` fresh 重建。`destination-verification.json` 才證明目的目錄的結果，不將 ROOT 或 standalone 測試冒充 D 交付。沒有網路、硬體連線、RV32 執行／模擬或刷寫。
