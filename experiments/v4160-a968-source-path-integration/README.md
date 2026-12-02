# A968 source-path integration — 未完成

此目錄僅建立隔離基線，**尚未整合 schema**，不可把下列基線或舊原型測試當成整合驗證，不可刷寫。未執行韌體或硬體。

`tree/` 從 `experiments/v4160-a968-provenance-integration/tree/` 複製 `src/`、`scripts/`、`experiments/`、`analysis/`，未複製其 build 輸出。建立後比對目前原始 `src/` 所有 275 個檔案的相對路徑和 SHA-256，完全相同；manifest 與正式 verifier 的 SHA-256 亦分別一致，為 `30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479` 和 `1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832`。這些比較是建立時的基線，不是外部認證。

在副本執行原 `metadata()` 通過：173 個來源 record、125 個 native units。另從原專案執行既有 `v4160-a968-derived-schema/verify.py`，其限定範圍的 C/C++ fresh facts 通過；這不是副本整合測試。

仍需實作：受限衍生來源 schema 與獨立固定差異證據，維持一般 record guard 和原始 evidence；PIC leaf/profile；由副本 generator 重新生成 manifest 並更新 pin、inventory、unresolved；乾淨副本完整 C/C++ object comparisons、aggregate 與各項獨立 mutation 負例。不得以 receipt 或自更新 hash 自行授權。目前沒有這些結果，也沒有聲稱上述整合完成。
