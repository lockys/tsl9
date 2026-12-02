# 0x11bfe 呼叫點：離線靜態追蹤

本報告以 `experiments/tsl9-vcbb-boundary-offline` 的 V4.1.60 decoded APP 為對象（基址 0x8000、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）。下列為選定路徑的靜態推導，不是執行觀察。原始指令可對照 `src/native/receive/registered_callbacks.c`；本目錄測試直接核對原始映像中相關連續指令 bytes，不依賴該重建檔產生證據。

## 資料流及控制流

- `0x11a40` 設 `s3=0x40000`、`s4=gp+92`、`s7=0`；`0x11a58..0x11a6e` 從 `[0x4003c]` 取呼叫目標，設 `s6=0x4003c`，傳入某表格項目內位址、s2、6。呼叫後非零往 `0x1238a`；否則 s7 加 43，未到 129 時重試。這依賴正常 ABI 保留 s6/s7；不是全程動態證明。
- `0x1238a` 讀 `s5=[gp+92]`，並從訊息 s0 的 offset 8、10、12 取欄位，呼叫 0x838e；回傳非零離開。回傳零才在 `0x123aa` 得 `s5=[gp+92]+s7+9`，同一 slot 呼叫，以 a0 指向 `khid`、a1=s5、a2=4。結果零才到 `0x11a96`。
- 後續依次呼叫同一 slot：`KRemote`/7、`Insta360 GPS Remote`/19、`VC-BB`/5；a1 均為 s5。`KRemote` 結果非零走 0x123c4；否則 Insta360 結果非零走 0x11ac2，結果零到 0x11bfe。`0x11c0e` 的 JALR 目標是當時 `[0x4003c] & ~1`，不是 s6 本身；返回 `0x11c10` 時 a0 零跳往 0x11cc8，非零落入 0x11c12（接著檢查 s4 是否為 4）。`0x11cc8` 再呼叫同一 slot，參數 `BT KeyBoard`/s5/11。
- 因此呼叫處暫存器為 a0=0x1a5cc、a1=`[gp+92]+s7+9`、a2=5、目標取自 0x4003c；s7 在上述迴圈的正常路徑為 0、43 或 86。gp 值、RAM 表內容、指標有效性及 slot 的實際值均未由此證明。呼叫前的 s4 已改為 `[s0+10]`，與較早的 gp+92 角色不同。

## 候選語意及邊界

既有 `experiments/tsl9-wch-memcmp-contract/README.md` 靜態分析兩份公開 WCH 參考 resident：兩者各自 slot 0x4003c 的值均為 0x20000442，經不同的 flash-to-RAM 複製映射後，其 72-byte 比較候選 body 相同；在該分析的 Xwchc 解碼條件下，非空指標且長度非零時相等回 1、不等回 0，並有 MMIO/fence 副作用，**不是標準 memcmp 返回值**。本測試重新驗證兩份完整 carrier hash、slot 及對應 body hash；複製映射與指令語意依賴既有證據，並非本次獨立重新解碼。

**僅假設實機 slot 確實綁定此候選、呼叫與記憶體有效、前置條件成立**：該鏈是有順序的名稱前綴比對，`VC-BB` 五個 byte 相等才進入 `0x11c12`，包括 `VC-BBx` 也符合；不等才試 `BT KeyBoard`。這支持裝置名稱分流的推論，不證明其後功能、實際輸入長度或協定行為；`x` 不可因此刪掉。候選本身的 null/zero-length 特例和 MMIO 副作用不可忽略。V1.40 候選的版本字串不通過 APP 既有 21-byte gate；V1.31 參考也不證明裝置安裝了該 resident。slot 可變，因此不可把候選當作確定目標。

## 重現與限制

根目錄執行：

```
python -B -m unittest discover -s experiments/tsl9-vcbb-callsite-trace -v
python -B -m unittest discover -s experiments/tsl9-vcbb-boundary-offline -v
```

測試核對固定 APP hash、選定路徑與字串原始 bytes、兩個參考 carrier 的 slot/body；包含選定 bytes 突變、截斷、carrier hash 突變與條件性純 Python 前綴分流例。突變 carrier 同時測試完整 hash 拒絕，並以突變後重新計算的 hash 獨立測試 slot／body 拒絕分支；純 Python 模型不是韌體模擬或實際函式測試。選定視窗固定指令 bytes，但未實作獨立完整反組譯、全程控制流掃描或中斷/ABI 證明。依賴 repo 內的映像與 carrier，不下載、不修改既有檔案；未執行韌體、模擬器或硬體。REA MCP/CLI 在本環境不可用；以上是普通本地 bytes 與既有分析，不是 REA Evidence。
