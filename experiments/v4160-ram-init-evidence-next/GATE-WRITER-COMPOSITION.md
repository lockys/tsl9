# Gate → writer：局部合成組合證據

此測試用同一份明確提供的 RV32 byte map，先執行 `gate_b2fe.run`；**只有 gate 停在 0xb340 且不是 ret** 才將其輸出記憶體、相同 a0 和原 ra 傳給 `writer_b364.run`。兩個模型各自以 `inspect` 驗證 BIN 長度、SHA-256 與指令欄位，並檢驗各自拒絕截短及異動的 BIN。輸入 map 不被修改。

測試比較完整有序記憶體 trace、最終 map、停止 PC、gate ret 指令位址、原 ra 與 writer 是否執行／終點；gate byte 事件正規化為 `(read/write, address, 1, value)`，writer 的 halfword 事件維持寬度 2。獨立公式 oracle 不呼叫任一模型的 `run` 或 `oracle`。成功的存取均假設記憶體位址可用，未預置的讀取以 KeyError 檢驗，並非總線、對齊或例外模型。

## 別名具體反例

取 `a0=0x1000`、`ra=0x1235`、key byte `[a0+3]=0`、state `[gp+199]=3`、writer 原目的 halfword `0xffff`，原始來源 `[a0+6..8]=c0 55 01`。對每個 offset `i`，設 `gp=a0+i-352`，使 gate 先將 0 寫入恰為 `[a0+i]` 的 flag；同一 a0、相同來源與 state 的控制組使用 `gp=0x3000`，flag 不別名來源。這些預置地址以衝突檢查建立，不靠覆寫字典掩蓋別名。

| i | gate 寫入後 writer 讀值（控制組） | writer 結果（控制組） |
|---|---|---|
| 6 | 00（c0） | 1364（1367） |
| 7 | 00（55） | 1027（1367） |
| 8 | 00（01） | 343（1367） |

測試另涵蓋 state=4、key=4 的可達分支，此時 flag 為 1，並選擇第 8 byte 初值 0 使其有效位確實改變。控制組與別名組的完整 trace 各自對照 oracle，而非只比較最終值。

## 分支與邊界

測試 key 低三位 0–7、state 0/3/4/255，涵蓋 gate 退回 `0xb320`、`0xb334`、`0xb370` 和到達 `0xb340`。拒絕時 writer 不執行，且可不提供 writer 的來源或目的資料。可達時以來源 `c0 01 01` 產生 `0x407`，分別令目的等於及不等於該值：相等經 writer 的 `0xb370` ret 至 `ra & ~1`，不等寫入 halfword 後停於 `0x13c4e`。測試明示奇數 ra（包括 `0xffffffff`）與 RV32 地址 wrap，並逐一刪除應讀取 byte 檢驗失敗。

在此目錄執行：

```text
python test_gate_writer_composition.py
python -O test_gate_writer_composition.py
```

這是已 pin 的兩個局部模型在有限合成輸入上的組合結果；不證明真實執行時指標、別名、可達性、記憶體映射或設備行為。未連接設備、未修改 BIN 或正式 source。
