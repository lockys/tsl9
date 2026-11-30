# v4.1.60 trap 程式（`0x8448..0x851E`）可讀 C

完整線性清單在 `0x8446`、`0x8496`、`0x851E` 的 2-byte 填充後會錯位（顯示成 `illegal`／假指令）。真正入口依既有 [trap 數值契約](../tsl9-trap-profile-contract/README.md) 是 `0x8448`（Ecall M/U 向量）與 `0x8498`（LLE wrapper）；`resync.asm` 是自這兩個入口重新對齊的反組譯（radare2）。

`trap.c`：
- `0x8448..0x8496`：CSR `0x804 |= 32`；`mepc = frame[0]`；自 128-byte frame 還原 ra..t6（29 個暫存器）；`sp += 128`；`mret`。
- `0x8498..0x851E`：`sp -= 128`；存 ra..t6 到 frame（`frame[0]` 不寫）；以 `a0 = *(GP+384)`、`a1 = GP+384` 呼叫該 handler 指標；返回後還原暫存器、`sp += 128`、`mret`。

`test.py`（`rv.py` 加入 `csrs`／`csrw`／`mret`，並載入 `resync.asm`）：2,000 組隨機暫存器與 frame，核對 CSR、`mepc`、全部暫存器還原、`sp`、`frame[0]` 未被改寫，以及 handler 破壞暫存器後 wrapper 仍完整還原。結果見 `verification.json`。

限制：C 未經編譯器編譯；CSR `0x804` 的硬體意義與 handler 語意未由 BIN 證實。僅離線靜態分析。

```sh
python -I experiments/v4160-trap-readable/test.py
```
