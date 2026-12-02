# event 2 的 9124：固定 APP 靜態追蹤

對象是 ID-2966 V4.1.60 decoded APP，base `8000`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。本次只讀原始 APP；未接硬體、執行目標或推論 TX／中斷。`scripts/verify-app-event2-9124.py` 釘選整檔與 `[9124,9250)` 300 bytes；逐區原址反組譯及控制流可核對 [scheduler 原指令重建](../experiments/tsl9-scheduler/src/scheduler.v1.c)，歷史原位址 bytes 比對範圍見 [scheduler 證據](../experiments/tsl9-scheduler/README.md)。此 verifier 是 byte pin，不是反組譯器、執行器或語義證明；slot 所指 resident 和 ABI 未確定。

## 9124 原始指令的資料流

`9124..9138` 建 32-byte frame、保存 ra/s0–s4，PC-relative 得 s2=`2000be08`。每槽 12 bytes，名義 15 槽，偏移 0 byte、4 word、8 word。`913a` 按 a2 是否為零分支；event2 已知的三次呼叫 a2 均非零，因此進入 `9188`：保存 a3→s4、a2→s3、a1→s0，逐槽比較 `word[slot+4]` 與輸入 a0。

* `919c..91ac` 首個相等槽：讀 `word[slot+8]`，非零時 `91ae..91b4` 間接呼叫 `[40068]`，a0 為該 word；返回後使用 s1、s2 等暫存器，結果依賴未知 callee ABI。接著 `91b6..91ce` 寫 slot byte 0=`low8(s0)`、word 8=s4，設定 a1 為 `low16(1 << (s1 & 31))`，a0 讀 `[gp+166]`。
* 若全部 15 個 callback word 不相等，`9206..922a` 從頭找第一個 word 4 為零的槽，寫入 word 4=輸入 a0、byte 0=`low8(s0)`、word 8=s4，形成同樣的 bit mask 與 task byte。15 槽皆非零則 `924c` 設 a0=1，經 `9234` 還原返回，不寫新槽。比較順序意味輸入 a0 為零時空槽也可能先命中；event2 傳入的 callback 非零。
* `91d0..91e8` 算 a2=`((s3 * 1000) mod 2^32) / 625`（unsigned）、a1 限低 16 bits。s0 非零時 `91ea..91fc` tail jump `[4022c]`；s0 為零時 `922c` call `[40058]`，`9230` 把返回 a0 設為 `a0 == 0`，再還原返回。event2 的 a1=0，若搜尋完成且 callee 保持所需暫存器，走後者；300、100、35 分別算出 480、160、56。這些數字與單位、實際延遲均未確定。slot stores 在 indirect call 前完成，不能因 resident 失敗推定回滾。
* 一般 a2=0 另有 `913c..9186` 的空槽掃描；找到時寫 callback、零 byte、argument，並 tail jump `[40050]`；掃滿後落入 `9188` 的一般搜尋。此分支不是上述 event2 的三個直接呼叫，但仍包含在 pinned window。

以上控制流以正常取指、有效記憶體及必要 ABI 為條件；未知間接目標可以有額外副作用、不返回或改變共享狀態。沒有宣稱所有間接 side effects 已封閉。

## 與 c794 及後續 TX 的連結

[既有 event2 指令證據](rf-tx-event2-13d48.zh-TW.md) 固定 `17316 → 13d48 → 135e6`。`135e6` 條件成立時先 `1364e` 寫 `byte[2000c794]=1`，再呼叫 `9124(1333c,0,300,0)`；現在可見此呼叫依上述搜尋可能寫 scheduler 槽並呼叫 `[40058]`，但滿槽時沒有註冊。`1333c` 被當 callback word；如果某個外部機制日後真的呼叫它，`13340` 才清 c794。9124 本體沒有直接以 c794 為位址的 load/store；不能排除未知間接目標或別名的影響。

`135e6` 正常返回後，`13d48` 重新讀 c796/c799 等欄位；依結果可能 tail jump `9124(13346,0,100,0)` 或 `9124(13346,0,35,0)`，也可能直接 tail jump `13346(0)`。對 callback 13346 的排程只是槽寫入和 resident 呼叫的靜態路徑，不證明未來 callback 有執行。`13346` 的 `133b4..133e0` 掃描以 c794 為基底的重疊記錄，讀 c796/c799、c79a/c79d 等，符合另一組 mode=0 條件時進入資料處理；`13598..135a8` 形成對 `8a56` 的呼叫和 stack buffer 指標。完整有界資料與初始 stores 見 [既有 TX 視窗](rf-tx-event2-13d48.zh-TW.md)；這些是靜態呼叫參數，不證明實機發射、事件送達、IRQ 或完成。c794 與記錄欄位是否同時有效、執行順序、所有寫入者及 resident 目標均未閉合。

## 驗證

```
python scripts/verify-app-event2-9124.py
python -m unittest discover -s tests -p test_app_event2_9124.py -v
```

負測逐一翻轉 300 個 window bytes 的最低 bit，另測截短和 window 外變更（後者 window 通過、整檔 hash 拒絕）；不覆蓋所有 bit 組合或語義。原有 event2 / TX source gates 保持不變。
