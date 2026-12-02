# V4.1.60 0xd4ea 純 C 局部 witness（turn30）

**停用：`llvm-readelf` 未列入核准索引，即使本機路徑及雜湊固定也不可使用。所有先前 match 均屬探索性結果、不可信；目前沒有核准的重播。** `verify.py` 的 CLI 不會執行工具，固定回報 `passed: false`、原因 `unindexed llvm-readelf` 並以 exit 1 結束。保留的歷史 verifier 程式碼不是核准的執行程序。

`leaf.c` 以 ISO C 宣告 `extern volatile const uint16_t witness` 並讀取；不使用 asm、attribute 或 builtin。C++17 使用條件式 `extern "C"`。先前探索性報告聲稱 C11/C++17 的完整 section 均為 `17f5ff1f0355c5a78280`；這些結果不可信，不構成驗證。`0x2000bf66` 僅為 linker 診斷 witness，不宣稱 RAM 物件存在、可讀或有已確認的語義。

不執行外部工具的停用測試：

```
python -B experiments/v4160-d4ea-pic-pure-c-turn30/test_disabled.py
python -OB experiments/v4160-d4ea-pic-pure-c-turn30/test_disabled.py
```
