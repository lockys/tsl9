# 八 leaf aggregate：僅來源準備，FAIL-CLOSED

**未完成 aggregate；不可將本實驗視為八 leaf 證明。** `probe.py` 核對七 leaf 保存 tree 的 440 檔 inventory pin，在此實驗內全新 direct-child 目錄建立副本；核對該 tree 的 `state_leaf_reads.c` 完整 SHA-256，恰有一個 10408 原 asm block，僅替換該 block 為 declaration。另寫入固定 SHA-256 的獨立純 C unsigned volatile leaf（C++ 使用 C linkage），以獨立 hidden witness 命名。再對原 tree 和副本全檔 inventory 核對，確認僅有指定修改及新增檔。原七 leaf 的其他來源和 flags 未修改。

執行成功準備後仍刻意 exit 1，並寫 `failure.json`，`passed` 永遠為 false；失敗可能留下部分輸出，不能覆寫。未修改舊 run 或正式 src，未執行韌體或硬體。inventory 及其走訪程式是本機信任依賴，非外部認證；不防並行替換。來源和 leaf hash 並不證明編譯結果。

## 重播與測試

```
python -B experiments/v4160-eight-leaf-aggregate/probe.py --out experiments/v4160-eight-leaf-aggregate/my-new-run
python -B experiments/v4160-eight-leaf-aggregate/test_probe.py
python -O -B experiments/v4160-eight-leaf-aggregate/test_probe.py
```

測試使用不帶 `-B`、移除 `PYTHONDONTWRITEBYTECODE` 的 fresh subprocess 與臨時副本，核對舊實驗 bytecode cache 未建立或變動；probe 載入舊 inventory module 時明確暫停 bytecode 寫入。測試 source hash、缺失/重複 exact block、輸出不可覆寫、完整副本變更與 fail-closed receipt。缺失/重複 block 負例先 mock `SOURCE_PIN` 為變造來源的 hash，才能越過先執行的 hash guard，單獨驗證 exact block guard；未 mock 時先以 source hash 拒絕。這些不是 aggregate mutation tests。

## 追加建置嘗試（仍未接受）

`build_attempt.py` 在新隔離 tree 修改 manifest 與 flags 後實際編譯；`run-work-01` 和 `run-work-opt-01` 的 C11/C++17 各生成 148 inputs、72 aliases 和 16 undefined，unplaced 與 aliases object 已生成。該建置程序自己的 `passed` 僅表示其原本的有限檢查通過，外層 `failure.json` 仍為 false、退出碼為 1；不是八 leaf 證明。未完成七 leaf audit 和 object expected guards，也未實作獨立八 leaf 靜態檢查、完整 flags/delta guards 或 aggregate 負例；固定 hash mismatch 不能視為通過。這兩次建置發生於 bytecode 防護修正之前，不可據此聲稱已驗證該防護。

## 尚缺（均未宣稱通過）

- 完整驗證只有該 leaf 新增採 `-fno-pic -Oz -mrelax`；其他四 PIC / 三 GP flags 精確不變。
- 獨立驗證 fresh C11/C++17 aggregate 的唯一新增 undefined witness。
- 真正執行七 leaf 全部 guards，禁止版本不符時跳過。
- caller 完整 symbol/relocation identity、HI20/LO12/RELAX symbols、sh_info/sh_link 與完整 section bytes；七 leaf 非 10408 alloc section metadata/bytes、relocations 和 symbols 的完整可靠差異比較。
- 建立基於實際結果的完整 diff 預期與精確錯因負例，normal 和 `-O` 執行。未釐清的差異必須 fail-closed 並完整列出。
