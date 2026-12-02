# OTA dispatcher continuation at 0x1489a

`0x1489a..0x148b4`（結尾不含）為 26 bytes，沿用既有 dispatcher stack frame，不可獨立呼叫。依原始 payload 與 LLVM 靜態反組譯，三次呼叫 `0x12abe`：首次沿用前段準備的參數，接著分別以 `(a0,a1,a2)=(1,sp+24,12)` 和 `(2,sp+36,12)` 呼叫；最後跳至 `0x14824`。呼叫的業務意義與執行時效果尚未確認。下一段從 `0x148b4` 開始。

C 與 C++ 使用 Android NDK 27.1 LLVM，檢查 section、symbol、四個 relocation，於 `0x1489a` 原址連結後逐 byte 對照 `src/native/tx_candidate/full-image-payload.json` 的原始載體，再替換候選中的該片段。隔離建置複製 229 個來源檔，兩個 76,800-byte 候選 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。隔離建置既有條件連結失敗負向控制通過；另在隔離副本把 `c.li a0, 2` 改為 `c.li a0, 3`，建置因位元組不符失敗且未產生候選 BIN，之後還原副本。

條件完整 payload 連結檢查目前仍使用此片段的原始載體；上述新片段的編譯、原址連結與比對由候選建置執行。隔離來源仍含不透明原始載體；嚴格連結仍缺 resident ROM。靜態結果不證明完整來源重建、實際執行、硬體安全或可燒錄性。
