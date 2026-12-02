# Reset loop：受限原始指令解碼

此實驗是**條件式靜態分析**，不是裝置觀察，也不證明此程式碼可達、會完成或最終記憶體值。假設 BIN offset 0 映射至 `0x8000`、指令從名目位址執行、記憶體操作成功，且沒有例外、干擾或後續覆寫。沒有執行固件或連接設備。

`inspect` 固定 76800 bytes 與 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。`decode` 刻意分離 pin，直接按 RV32 指令位元欄位解析，只接受此特定 loop 的寄存器、操作數、語意與分支端點，不是通用反組譯器。它另解碼 GP、SP、copy source 和 zero end 的 AUIPC/ADDI；固定檢查其計算位址。這不獨立證明入口或整段 prefix 可達。

`0x186b2..0x186b9` 原始 bytes 為 `17 81 ff 1f 13 01 e1 94`：`AUIPC sp,0x1fff8`，接著 `ADDI sp,sp,-1714`，計算出 `0x20010000`。兩條均只寫 SP、不寫 GP，也不是控制轉移；嚴格檢查 opcode、目的／來源暫存器及計算結果，避免在 GP 初始化與 loop 之間忽略變異指令。

| 位址 | 解碼約束 |
|---|---|
| 186b2, 186b6 | AUIPC sp,0x1fff8；ADDI sp,sp,-1714 |
| 186c2, 186c6 | ADDI a1,gp,0；ADDI a2,gp,128 |
| 186ca | BGEU a1,a2,186de |
| 186ce, 186d2 | LW t0,0(a0)；SW t0,0(a1) |
| 186d6, 186d8 | C.ADDI a0,4；C.ADDI a1,4 |
| 186da | BLTU a1,a2,186ce |
| 186de, 186e2..186e9 | ADDI a0,gp,128；AUIPC/ADDI a1 |
| 186ea | BGEU a0,a1,186f8 |
| 186ee, 186f2 | SW zero,0(a0)；C.ADDI a0,4 |
| 186f4 | BLTU a0,a1,186ee |

目的起點、終點及步長由已解碼 operands 和位址計算；獨立高階有界模型按 guard/步長列舉，先要求兩端均在 `0..0xffffffff`，再拒絕未對齊、反向、超過 10000 次及 32-bit wrap；合法對齊的空區間可接受，`0x100000000` 即使作為空區間端點也拒絕。結果：copy 32 words，來源首末 `0x1ab60` / `0x1abdc`，目的首末 `0x20004000` / `0x2000407c`；zero 8758 words，首末 `0x20004080` / `0x2000c954`，排除端點 `0x2000c958`。

測試對變異資料只在測試作用域配對 SHA，無 byte witness，因此 branch 條件、來源／目的寄存器、目標、load/store、步長和位址設定的變異須由 decoder 拒絕；SP 指令對逐 bit 變異並測試替換成控制轉移；另直接測試截斷、空區間及模型 wrap／界限。pin 本身另測。所有檢查使用例外，不依賴 Python `assert`。

在本目錄執行：

```text
python loop_decode.py
python -m unittest -v test_loop_decode
python -O -m unittest -v test_loop_decode
```
