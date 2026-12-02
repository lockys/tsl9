# 145a0 bounded asm source inventory

唯讀兩個 formal 相鄰 fragment：`src/native/receive/ota_dispatch_145a0.inc`（SHA-256 `fcb305974375114c1a45a3ac1264427e342ef061080e5f6e2266856934b8984c`），及後繼原始 fragment `src/native/receive/ota_dispatch_145e6.inc`（`73b633043299fc857568eb17e770fdf022a59de11214ea6c70aee7699cc9f0fd`）。此處的相鄰指地址／fragment 命名，**不是**宣稱兩者互相 `#include`，也不推斷 builder 一定選用了它們。完整 bytes hash 是本地身份固定，不是獨立 provenance。

依 regular C phase 2 先刪除反斜線緊接 LF 或 CRLF，再分離 comment、字串／字元 literal、identifier、directive；保留 token 第一個字元及 statement 結尾的原始實體行號。兩個檔案各有一個非 directive 的 `__asm__` statement：target 原始第 8–38 行，adjacent 第 8–42 行；兩者 directive 中均無 `asm`／`__asm__` identifier。字串內組語不會被誤計為 C asm token。計數器辨識兩種拼法及常見 qualifier、平衡括號和分號，並非 C 語法或編譯器診斷的完整實作；不支援 trigraph、UCN、非 ASCII 程式碼 token 等。邏輯行開頭（允許空白與 comment）辨識 `#` 和 digraph `%:` 為 directive introducer，並在辨識前完成 splice；`##` 和 `%:%:` 是不同的 preprocessing token，不視為 introducer。directive 不展開、不評估條件、不追蹤 include 或 macro；例如被 `#if 0` 包住的非 directive token 仍會被盤點。不聲稱完整 preprocessing 或全樹覆蓋。

固定 target 的組語字串序列，確認 source listing 先組合 stack bytes 39–42、43–46，分別列出 store 至 sp+52、sp+56，然後列出 call 82a8。既有 `experiments/v4160-opaque-145a0-dataflow/README.md` 的獨立有限解碼將此視為 `[0x145a0,0x145e2)`，call 在 `0x145e2`、不在該半開範圍內；此實驗不讀 BIN、並未自行證實地址、編碼或 call 行為。以普通 little-endian 記憶體、無 fault／interrupt 且 frame 假設成立時，兩個組合 word 對應上述兩組 byte；不證明入口、ABI、CFG、可達性或實機行為。

```sh
python -B experiments/v4160-opaque-asm-scope-turn21/audit.py
python -B -O experiments/v4160-opaque-asm-scope-turn21/audit.py
python -B experiments/v4160-opaque-asm-scope-turn21/test_audit.py
python -B -O experiments/v4160-opaque-asm-scope-turn21/test_audit.py
```

驗證器正常與 `-O` 均固定 `passed: false`、exit 1，即使 `local_checks_passed` 為 true；局部盤點不等於全域證明。不使用 assert；出錯訊息固定且不印來源內容。每次 finally 對兩個檔案皆重新讀取並 posthash（包含早期失敗），不輸出副本。測試在記憶體中突變實際來源 bytes：LF／CRLF splice、comment、literal、`#`／`%:` directive（含空白、comment 與 splice）、UTF-8、截斷及 listing，核對精確錯誤；模擬兩檔同時遭變更，確認均 posthash 且無內容洩漏。沒有目標執行、clang、硬體、src 或舊實驗寫入。
