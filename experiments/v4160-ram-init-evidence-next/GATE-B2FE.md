# `0xb2fe` 前驅 gate：離線有限指令證據

固定原 BIN `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；假設檔案 offset 0 映射至 `0x8000`。`inspect` 驗證整檔，`decode` 直接以位元欄位解碼並檢查每個 PC、操作數與分支目的地；另解碼切片外被分支指向的 `0xb370` ret。非通用模擬器。

## 指令與邊

| PC | 指令 | 下一 PC |
|---|---|---|
| b2fe | lbu a4,3(a0) | b302 |
| b302 | lbu a5,199(gp) | b306 |
| b306 | addi a3,a5,-4 | b30a |
| b30a | sltiu a3,a3,1 | b30e |
| b30e | c.andi a4,7 | b310 |
| b310 | sb a3,352(gp) | b314 |
| b314 | c.bnez a4,b322 | b316 / b322 |
| b316 | c.li a4,4 | b318 |
| b318 | bne a5,a4,b340 | b31c / b340 |
| b31c | sb zero,199(gp) | b320 |
| b320 | c.jr ra | ra & ~1 |
| b322 | c.li a3,5 | b324 |
| b324 | bne a4,a3,b336 | b328 / b336 |
| b328 | c.li a4,4 | b32a |
| b32a | beq a5,a4,b370 | b32e / b370 |
| b32e | c.addi a5,1 | b330 |
| b330 | sb a5,199(gp) | b334 |
| b334 | c.jr ra | ra & ~1 |
| b336 | c.li a3,4 | b338 |
| b338 | bne a4,a3,b370 | b33c / b370 |
| b33c | bne a5,a4,b370 | b340 / b370 |
| b370 | c.jr ra | ra & ~1 |

以入口兩次讀取值定義 `k=raw&7`, `s=state`：先按順序讀 `a0+3`、`gp+199`，再寫 `gp+352 = (s==4)`。`k=0,s!=4` 或 `k=4,s=4` 到 b340；`k=0,s=4` 寫 state=0 並從 b320 返回；`k=5,s!=4` 寫 `(s+1)&255` 並從 b334 返回；其餘從 b370 返回。返回以實際輸入 ra 清除最低位，而非將 ret 指令位址當成目的地。b340 僅作停止邊界，不執行其後指令。

## 驗證與限制

`test_gate_b2fe.py` 將 decoder 驅動的執行器與不依賴指令表的 oracle 比較：共享合成 byte RAM 最終內容、讀寫事件與順序、出口、ret PC 和 ra。以各自的地址公式處理 32-bit 回繞；對非 alias 和輸入 alias flag 的配置各窮舉 256×256，輸入 alias state 時只測物理上可同時存在的 256 組值。另涵蓋 gp/a0 wrap、奇數 ra、三種 ret 和 b340。直接對每條指令每一位元 mutation 呼叫 `decode`，不依賴整檔 hash 的拒絕；另外測整檔 pin 和截斷。所有 mutation 都僅在記憶體中。

在本目錄執行：

```
python -m unittest -v test_gate_b2fe
python -O -m unittest -v test_gate_b2fe
```

兩者各 4 tests 通過。這是指定入口及有限合成模型下的離線結果，不證明硬體映射、指令實際可達、正常完成、其他入口、非同步變動或設備行為；沒有連接設備，也未修改 BIN 或正式 source。
