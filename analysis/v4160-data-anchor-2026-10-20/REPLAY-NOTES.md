# 重播與收據範圍

## 新主專案入口

從 `re-tsl9/experiments/tsl9-v4160-startup`：

```powershell
python -X utf8 -B verify-data-anchor-extension.py --spec evidence/data-anchor-integration.json
```

預設使用專案中已保存的 ID2966 decoded BIN。W 分析快照可用 `--firmware` 指定 `exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` 的絕對路徑。來源長度及 SHA 固定，不接受其他版本替代。

新入口先呼叫未修改的 `verify-table-extension.py --spec evidence/callback-bodies-integration.json`，建立當次完整前階段收據；繼而檢查本輪 RO7、獨立 data anchor、當次 raw consumer／CFG／引用／入邊、繼承相對 operands、原符號與完整 semantic RELA。新入口自身與原父 verifier 都在 source pins。歷史 proof path 僅保留出處，runtime 不開啟 W 歷史 object 或 scope sidecar。

此命令只執行本機 compiler／linker／ELF parser，寫新的唯一 build 目錄，不執行或模擬 RV32、不產可燒錄 BIN、不連硬體或服務。`ADDRESS-WITNESS-ONLY.elf` 使用尚未實作依賴的原數字，僅驗數值配置。strict final link 必須仍失敗。

## 獨立審查與歷史 replay

從保留的 W 分析工作區執行：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-data-anchor-2026-10-20/integration-review/audit_current.py --check
```

這是最終審查的唯讀 byte-exact 重算入口。只有 `review.json`／`final-audit.json` 存在且內容、seal、來源與實際 artifacts 全部吻合時，才能視為最後審查重播通過。前期的 `baseline-contract.json`／`consumer-precheck.json` 不取代最後審查。

consumer 與 standalone producer 的歷史命令會寫報告，且需要原 W 快照；封存後不靠重跑會覆寫證據的 producer 來宣稱唯讀驗證。目的目錄保留歷史證據的絕對 path 是出處記錄，未宣稱該分析 bundle 在刪除原快照後仍可獨立 replay；主專案 fresh 入口則從目的目錄來源與當次 build 工作。

目的目錄 `destination-verification.json` 另核舊檔保護、README 備份、複製 readback、fresh D build、C/C++ 一致、W/D object 與 witness 一致，以及實際 typed anchor。靜態成功與硬體／OTA 成功仍分開；所有 readiness 保持 false。
