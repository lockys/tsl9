# 0x18008 caller：局部證據與停止邊界

**結論：尚不能排除整體非零輸入，但目前也沒有證據證明非零可達。** 在以下從 `0x17fc4` 開始的兩條局部控制流中，到 `0x18008` 時 `a3` 均為零；第二條雖然先讀取非零的 `12(s0)`，在呼叫前被 `0x17ff8` 清零。這不證明其他入口不存在。此文件不將使用者提出的「從 12(s0) 讀值」誤寫成非零值一定傳到 scheduler。

## 證據、重現及限制

* 正式來源 `src/native/receive/action_primitives.c` SHA-256 `729ff67a897ea4d0c946b5aaca006eb53fddd91e6e97b77126b061a0fcb9ce96`；特別是 `block_17fc4`, `block_17fd8`, `block_17ff8`, `block_17ffe`。本次未重新編譯或證明該 source 的連結結果。
* 真實參照 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；平面映射 base `0x8000`。這是倉庫參照資料的身分固定，不是裝置來源或真實執行的證明。
* `caller_18008_evidence.py` 固定 `[0x17fa8,0x1802e)` 每個位元組的原位 ledger，亦固定完整 source hash。下表是離線 RISC-V 反組譯的人工語義紀錄。`local_flow` 是針對載入後分支的有限抽象，不是指令解碼器、獨立執行器或全程模擬；位元組固定並不自行證明表格解讀正確。
* `python -B experiments/v4160-105c4-closure-next/test_caller_18008_evidence.py` 和相同命令加 `-O`：枚舉三個代表性 word 與所有 256×256 byte 比較；測試多個指令位址和 source 突變，即使重算傳入 hash 也拒絕。word 的零/非零分類是手寫模型，不是窮舉全部 2^32 值，也不是可達性測試。測試不完整，無法偵測 ledger 以外、且重新指定 BIN hash 的突變。

## 原位指令及路徑

| 地址 | 指令及作用 |
|---|---|
| 17fa8,17faa | `addi sp,-16; sw s0,8(sp)` |
| 17fac,17fb0 | `auipc s0,0x1fff5; addi s0,s0,-1676` → `s0=0x2000c920` |
| 17fb4,17fb6 | `lw a5,12(s0); sw ra,12(sp)` |
| 17fb8,17fbc | `auipc a4,0x1fff5; sw a5,-1688(a4)` → 寫 `0x2000c920`；非寫 `0x2000c92c` |
| 17fc0 | `jal ra,0x17c4e`：未知 provider，停止跨呼叫的保存性推論；不能假設其保存寄存器、記憶體或一定返回。若其不遵守 ABI，甚至 `s0` 的返回值也未知。 |
| 17fc4 | `lw a3,12(s0)`：返回後以當時的 s0 重新讀取，非前次 `a5` 快照；若 s0 按 ABI 保存，位址為 `0x2000c92c`。 |
| 17fc6,17fca | `auipc a4,0x1fff5; lbu a4,-1695(a4)` → `0x2000c927` |
| 17fce,17fd2 | `auipc a5,0x1fff5; lbu a5,-1702(a5)` → `0x2000c928` |
| 17fd6 | `bnez a3,17ff4` |
| 17fd8,17fda | `li a2,20; bltu a4,a5,17ffe`；進入時 `a3` 是剛讀到的零。否則落入 17fde。 |
| 17ff4 | `bleu a5,a4,1800e`；不成立即 `a4<a5` 時落入 17ff8。 |
| 17ff8,17ffa | `li a3,0; li a2,100`；覆寫剛載入的非零值。 |
| 17ffe,18000,18004,18008 | `li a1,0; auipc a0,0; addi a0,a0,-128; jal ra,9124`；`a0=17f80`，沒有修改 a3。 |
| 1800c | 返回後 `j 17fde`；scheduler 是否返回未知。 |
| 17fde,17fe2,17fe4,17fe6,17fe8,17fec,17ff0,17ff2 | `lbu a5,7(s0); lw ra,12(sp); lw s0,8(sp); addi a5,1; auipc a4,0x1fff5; sb a5,-1729(a4); addi sp,16; ret`。注意先讀後恢復 s0；寫 `0x2000c927`。若堆疊與其他位址 alias，不能假設保存內容未變。 |
| 1800e,18010,18012,18016 | `li a5,3; li a0,0; auipc a4,0x1fff5; sb a5,-1770(a4)` → `0x2000c928=3` |
| 1801a,1801e,18022,18026 | `auipc a5,0x1fff5; sb zero,-1779(a5); auipc a5,0x1fff5; sw zero,-1782(a5)` → 清 `0x2000c927`、`0x2000c92c` |
| 1802a,1802c | `jal 17f80; j 17fde`：可遞迴重進前段；不假設呼叫返回或中間狀態維持。 |

局部路徑 A：17fc4 讀到零 → 17fd6 不跳 → 17fd8 設 20 → 17fda 在 unsigned `a4<a5` 時跳 17ffe → 18008，`a3=0`。路徑 B：17fc4 讀到非零 → 17fd6 跳 17ff4 → unsigned `a5>a4` 時不跳 → 17ff8 把 a3 清零、設 100 → 17ffe → 18008。兩條都只是條件式局部路徑，並未證明 provider 返回、記憶體值組合可產生、或從系統入口可達。

別名尤其重要：17fbc 的 word store 覆蓋 `0x2000c920..0x2000c923`，不涵蓋 17fc4 後讀取 `a4` 的 `0x2000c927`、`a5` 的 `0x2000c928`，或 word `0x2000c92c..0x2000c92f`；因此不能推論該 store 直接改變這些來源。未知 provider 仍可改變記憶體或 s0。堆疊存取若與這些位址重疊，也可能產生 alias。18026 清除 `0x2000c92c..0x2000c92f`，若 s0 未改變，正是 17fc4 讀取的 word；遞迴進入及 17c4e 使其後仍不能假設零。

停止邊界：未建立 `0x17ffe` 的全映像完整入邊、`0x17c4e` 的寫入/返回/ABI contract，也未建立遞迴或異常入口的可達性與 alias 條件。不能由這個局部分析聲稱「非零不可能」，也不能聲稱非零可達或 scheduler 實際接收非零。未連設備、未提交。
