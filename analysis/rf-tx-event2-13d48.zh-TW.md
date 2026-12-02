# APP event 2 → 13D48：離線指令與控制流

固定對象為原始 ID-2966 V4.1.60 decoded APP，base `0x8000`、大小 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`scripts/verify-app-event2-13d48.py` 硬編碼原始 `135e6..13660`、`13d48..13dd4`、`172b6..17320` 三個右端不含的 byte 視窗及整檔身分。下述是對固定 bytes 的靜態解讀；完整逐條位址、opcode、bytes 可參考原始 [radare2 擷取](callback-providers-2026-10-24/evidence.json) 和 [指令重建](../src/native/receive/callback_providers.c)。checker 僅比對 bytes，並非反組譯器或執行證明。

## 呼叫和返回

在 [先前 handler 分析](rf-tx-4005c-app-handler-flow.zh-TW.md) 的條件下，bit 0 未設且 bit 1 已設時，`17312` 設 a0=0，`17316` 呼叫 `13d48`，返回到 `1731a`，handler 以保存的 events XOR 2 作 a0，還原暫存器並返回。此結論假設 callee 及其 tail target 正常返回並遵守所需 ABI；`13d48` 的返回 a0 被 handler 覆蓋。入口 a0=0 不是後續判斷值：`13d4c` 先呼叫 `135e6`，`13d88` 測試的是該呼叫返回的 a0。

## 固定指令路徑

以下地址為原指令地址。`13d48` 儲存 ra、`13d4c` 呼叫 `135e6`；後者視 `2000c796` halfword、`2000c799` byte、`2000c798` byte，及 `2000c79a` halfword、`2000c79d`/`2000c79c` byte 判斷，可能呼叫 `9124(1333c, 0, 300, 0)`，並寫 `2000c794=1`；正常返回值為 0 或 1。詳細各分支見 [callee 原指令重建](../src/native/receive/callback_flow.c) 的 `135e6..13660`。此呼叫本身已有副作用，須假設其下游正常返回；不能把 event 輸入 0 當作 callee 返回 0。

`13d50..13d86` 重新讀取 live 記憶體：先讀 `2000c796` halfword；若不等 `fffe` 且 `2000c799` byte 為 0，跳至 `13d88`；否則讀 `2000c79a` halfword 與（僅前者不等 `fffe` 時）`2000c79d` byte。若 halfword 等 `fffe` 或 byte 非零，`13dce` 還原 ra/sp 並直接 return，a0 仍為 `135e6` 返回值。注意讀取跨越呼叫，不假設欄位不變。

到 `13d88` 時：

* a0 非零：`13d8a` 設 a3=0、a2=100，`13d90..13d9e` 還原原 ra/sp，a1=0、a0=`13346`，tail jump `9124`。
* a0 為零：`13da2` 呼叫 `81b0`；取返回 a0 與 `[gp+344]` 以 32-bit 模減計算差。無號差 ≤34 時 `13dc6` 設 a3=0、a2=35，再 tail jump `9124(13346,0,35,0)`；否則 `13db8` 存返回值到 `[gp+344]`，a0=0，還原 ra/sp 後 tail jump `13346(0)`。

兩種 tail jump 都不先返回到 `13d48`，而是把原 ra 留給目標；目標若正常按 ABI 返回，直接回 handler `1731a`。`9124`/`13346`/`81b0` 的內部行為及其終止性不由本 checker 證明；100、35、34 的單位和實體效果亦未證。

## `135e6` 完整返回條件與讀取次序

令 `H0=LHU[c796]`、`M0=LBU[c799]`、`A0=LBU[c798]`，`H1=LHU[c79a]`、`M1=LBU[c79d]`、`A1=LBU[c79c]`，地址前綴均為 `0x2000`；不是原子快照。先讀 H0；僅 H0≠FFFE 才讀 M0，僅 M0≠0 才讀 A0。若三者都符合 `H0≠FFFE && M0≠0 && A0≠0`，直接進入設 flag/呼叫路徑，完全不讀第二組。否則依序讀 H1；僅 H1≠FFFE 才讀 M1，僅 M1≠0 才讀 A1。第二組三條件均符合亦進入設 flag/呼叫路徑；其餘情況直接返回 0。注意 mode 是**任意非零**，不是只接受 1 或 2。

設 flag 路徑先在 `1364e` 寫 `c794=1`，然後呼叫 `9124(1333c,0,300,0)`；只有此呼叫正常返回時 `13658` 才覆寫 a0 為 1 並返回。`1333c` 被傳作指標，若它之後被呼叫，`13340` 清 c794；其登記、執行及時機不由這些指令保證。呼叫不返回或記憶體存取不成立時不能推定有返回值。`13d48` 返回後的新讀取可不同於上述讀值，包含 `9124` 可能修改共享狀態的情況。

## 具體 TX 資料指標與狀態來源（有界）

* `13346` 的 stack frame 為 144 bytes；`13362` 把兩個由 `9e84` 返回的暫存器拆成 stack halfwords，透過 `[0x40000+72]` 間接目標請求清除 `sp+20` 起 76 bytes。其後多個 getter 與間接呼叫填入資料，不能把 buffer 視為單一已知常數或原子 snapshot。
* `133b4..133e0` 以 `2000c794+4*i`、i=0/1 掃描，依次讀 `+2` halfword、`+5` byte、必要時 `+4` byte；選擇和 `135e6` 不同：handle 非 FFFE 且 mode **等於 0** 才進入資料處理。名義記錄互相重疊，不假定獨立 struct 或有效配置。
* `1356e..13598` 兩次各重新讀 live `[gp+84]` 指標 P，分別經 `[0x40000+76]` 間接目標以 `(dst=sp+44, src=P, len=16)` 與 `(dst=sp+79, src=P+96, len=16)` 呼叫；兩次 P 可以不同。這是呼叫參數，不證明 target 真是 memcpy、P 可讀或資料存活。`13598..135a8` 以當次 slot 的 halfword 為 a0，傳 `(a1=160,a2=sp+20,a3=76)` 給 `8a56`；這是同步呼叫的 stack 指標，不能推斷被下游保留後仍有效、送出或接收。另一路 `135ca` 也會在不同條件形成此呼叫；此處不聲稱完整 payload 內容或下游行為。
* `14c8a..14cc8` 固定視窗包含對 `2000c794` 起 10 bytes 的清除請求以及兩個 FFFE halfword、四個零 byte 的 stores；這是條件式初始化路徑，不能假設已執行或狀態未被覆寫。`gp+84` 的具體值、指向的有效範圍與內容、所有寫入者、執行期 task ID 均未由本窗口閉合。

新增 `scripts/verify-app-event2-tx-sources.py` 另行固定 `1333c..133f0`、`1356e..135ac`、`14c8a..14cc8` 原始 bytes 和整檔身分，不更動原 gate。這些視窗只固定所列指令，不驗證間接目標、所有資料來源、callee 或執行語意；手工解讀須結合原指令。測試逐 byte 翻轉最低位、截短與視窗外變更，不是全部位元或運行測試。

## 與 TX 的界線

上述欄位判斷、可能通知及 gp 相對時間欄位是 APP 程式的條件式狀態處理，不是已證明的 RF 發送完成或 TX 狀態轉換。與 completion 側的關聯僅為前述文件的 live task-ID、slot、登記與 scheduler 假設；尤其 slot `4005c` 的候選 stop 不是 event 投遞證據。未觀察硬體、實際 slot 身分、事件是否發送或取消、共享欄位的執行期值；不能據此推定實機 delivery。

## 重現

```
python scripts/verify-app-event2-13d48.py
python -m unittest discover -s tests -p test_app_event2_13d48.py -v
python scripts/verify-app-event2-tx-sources.py
python -m unittest discover -s tests -p test_app_event2_tx_sources.py -v
```

正測原檔與固定視窗；負測三個視窗每 byte 的最低 bit 單獨翻轉、截短、以及視窗外變更（視窗仍匹配但整檔 hash 拒絕）。不涵蓋全部 bit 組合，也不驗證執行語意。
