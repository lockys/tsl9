# ID2966 direct successors：實作與證據入口

本輪從actual ELF的169個incoming direct引用捕獲66入口，再依E244必要nested domains續所有finite cases；新增8204B code、817B RO、77配置及1462筆RELA。code為C11／C++17與RV32 inline assembly，保原指令與引用，不宣稱原高階C/C++、完整ABI或硬體適用。

最新實驗入口與說明：`../../experiments/tsl9-v4160-startup/DIRECT-SUCCESSORS.md`、`../../experiments/tsl9-v4160-startup/evidence/direct-successors-integration.json`。CLI須明示新spec；原verifier預設及舊spec保留各原階段。

- `triage/README.md`：66入口raw／r2、5800B union、共享38B、holes／舊storage區分及sealed validation。
- `materialized-review/README.md`：49身份／65組HI–own LOW用途；四literal61B；五finite tables756B與必要cases2404B。
- `native/README.md`：四份sealed C／H／plan／CFG、final actual receipt、每語言23反例與mixed UND身份。
- `integration-review/`：current actual ELF及前層315配置、所有symbol與3174 semantic RELA保留核對，以及目前已知入邊檢查。
- `REPLAY-NOTES.md`、`NEXT-WORK.md`：fresh入口、歷史證據路徑界限及完整goal後續。

來源僅用ID2966 server V4.1.60，76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。ROOT fresh receipt `table-extension-7698075fa486487aae0a3d0803f3e3e5`通過：42350code、1620RO、392alloc、4636RELA、275relative expressions；C／C++ actual產物一致。Strict仍拒絕116個真UND，含兩個mixed用途身份。

交付後本scope位於D的`analysis/v4160-direct-successors-2026-10-20/`，最終fresh D結果見`destination-verification.json`；不能只憑本README宣稱交付成功。只明示更新並備份實驗README，其餘舊檔hash保護。

原W路徑是歷史取證身份；分析資料的部分host scripts依賴W其他封存，搬移界限見REPLAY-NOTES。本輪沒有目標執行／模擬、網路、硬體或OTA；完整原機／ROM／IRQ／memory與必要功能仍未證，沒有可燒錄重建BIN。
