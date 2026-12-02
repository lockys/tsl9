# 0xab7c → 0x8202 → 0xab96 離線組合

本實驗使用 `slice.py` 和 `after_8202.py`，另以有限指令模型執行 getter；不是注入任意回傳值。固定 BIN、位址映射、長度及 SHA-256 同本目錄 `README.md`。三個 decoder 預設驗證全檔身分，getter 額外逐條驗證 bytes；變造測試的 `pinned=False` 只停用全檔身分檢查，沒有停用指令檢查。

| PC | bytes | 模型執行 |
|---|---|---|
| 0xab92 | efd00fe7 | JAL 至 0x8202，寫 ra=0xab96 |
| 0x8202 | 17450020 | AUIPC a0,0x20004：a0=0x2000c202 |
| 0x8206 | 0345f5cd | LBU a0,-801(a0)：讀 0x2000bee1 |
| 0x820a | 8280 | C.JR ra（ret）：PC=ra & ~1 |

getter 模型從編碼提取 opcode、目的及來源暫存器和帶符號 immediate，以 RV32 位址運算，執行至 ret，記錄每條指令與讀取；不聲稱是通用解碼器。`slice.py` 到 JAL 前停下，組合層從已 pin 的指令位元解出 JAL opcode、rd 和帶符號 offset，計算 target 與 link，核對前段 target 和 ra 目的暫存器後執行；getter 的返回 PC 必須等於 link 才進入續段。續段在 0x167a6 的 JAL 前或 0xabbe 的 ret 前停止；相等的前段路徑直接在 ret 前停止。

記憶體是跨階段共享的 byte map：前段先依序寫 s1、ra、s0 三個 stack word，再讀 0x2000bee8；getter 再讀 0x2000bee1；續段必要時寫 0x2000bee8，然後依序讀 ra、s0、s1。完整事件序列及最終全部暫存器、記憶體、停止點、目標與獨立公式 oracle 對照；事件含固定 JAL 和 getter 各指令及記憶體事件。模型與 oracle 各自複製輸入，測試亦確認輸入不變。

測試涵蓋 256 個選擇值的相等／不等路徑、getter 0/1/255，另遍歷 getter 全 256 byte、高位非零選擇值；兩個全域 byte 分別與三個 entry stack 保存槽各 byte 別名、32-bit stack 位址 wrap、奇偶和邊界 ra。所有 getter 指令逐 bit 變造及截斷須拒絕，另測全檔身分、缺失及非法 byte。另以相同 stack 位址但不同預設 ra，驗證保存的 ra 覆蓋 getter byte 時可分別走零與非零路徑。負向 mutant 不執行 JAL，getter 實際 ret 至舊 ra & ~1 而非續段，並與正常事件和結果區別。別名覆蓋僅限所列全域地址、stack 槽及測試背景，並非所有地址或初始狀態的證明。

```text
cd experiments/v4160-call-ab7c-next
python -B test_getter_composition.py
python -B -O test_getter_composition.py
```

兩種模式各 5 tests 通過。這是有限離線模型與測例，oracle 和模型共用 RV32、指令及 byte-map 語意假設，仍可能共用理解錯誤；不推論實機記憶體、ABI、對齊、上游可達性、中斷、並行、MMIO 副作用或呼叫後續行為。沒有連接設備、修改 BIN 或既有 source。
