# System clock query 獨立審查

審查通過，沒有阻擋問題。原 ID2966 的 query18834、derive1973C 共 214B／69 指令。最終 portable verifier 的 C11／C++17 收據各通過 7 組／1,414 checks，包含完整 raw source proof。`review.json` 固定目前九份模型檔、依賴／工具輸入、編譯器、實際 x64 PE 及最終收據。這些是透過 portable 入口完成的 Windows 實際 build，不代表已在第二種 host 平台驗證。

獨立 MSVC C11／C++17 `/W4 /WX` synthetic harness 各通過 7 組／158 checks。三種突變來源各以兩語言成功編譯，六次執行皆在指定的獨立行為斷言失敗。反例分別重用第一個 RCC 讀值、漏掉乘法前 AND255，以及錯將暫存器 shift clamp 而非取 low5 bits。

測試涵蓋 fresh MMIO／global 讀取、17 改為18的乘數、40023800 替代路徑、effect 間改變 liveGP／liveA4、保守 partial 分支與算術、無號商值遮罩、byte／halfword 寫入、budget／HALT／TRANSFER 前綴，以及精確的 typed ML bridge。模型不把數值位址轉成 host pointer；request 先保存位址／register 快照，provider 正常接受後才更新 destination。

query 對 GP+108 寫入兩次，中間另讀 prescaler／MMIO／table／global。兩函式原碼沒有 stack frame、direct call 或 A0 result 指派；RETURN 只觀察 raw／normalized target，caller 仍須建立已知返回路徑。initializer 所導出的表值不能證明其生命週期、不變性或不存在 alias。

以上是靜態來源事實與 synthetic host 結果。晶片家族名稱及候選文件不能識別實體 SKU、已安裝 resident、振盪器、執行時 register 語義或真實時脈。本審查不證明原 ISA 執行／模擬、實體 I/O、韌體 BIN 或 OTA；未修改父來源、ROOT、D 或先前 seal。

若明確執行，`run-own.ps1` 會新增 Windows synthetic build（C++17 加 `-Cpp`）。此 runner 為 Windows 證據，不代表跨平台驗證；父 portable verifier 另由最終收據固定。`prepare.py --raw-only` 只做 r2 靜態擷取；fixture 建立刻意為 create-only，封存讀回不需重建。

於工作區根目錄執行唯讀封存重播：

```sh
python -B apk-analysis/tsl9-v4160-system-clock-query-2026-10-21/review/audit.py --check
```

此命令讀取目前來源／收據／PE／編譯器雜湊與封存成員，比對全部原始指令 bytes、核對六份已編譯反例紀錄，只重跑靜態 source proof（拒絕 50 個 raw 突變），不執行原韌體，也不自動重建模型。既有產物與依賴須能由收據記錄的位置存取。原始 source proof 已封存的歷史雙語 README 保持原 bytes；此新 review 使用分離語言文件。
