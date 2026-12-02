# v4.1.60：late candidate 的 RV32 局部反組譯

離線重現：

```text
python -B experiments/v4160-callback-match-codegen/rv32_late_disassembly.py
python -B experiments/v4160-callback-match-codegen/test_rv32_late_disassembly.py
python -B -O experiments/v4160-callback-match-codegen/test_rv32_late_disassembly.py
```

腳本將 `late_candidate.c` 原樣複製到暫存目錄，使用既有 `probe.py`、manifest standard C/C++ flags 與 tool-index 的 clang 真編譯，讀取實際 ET_REL ELF、section、symbol 和 RELA。對固定身份 BIN（長 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）的 `[0x90cc,0x9110)`，及實際 candidate symbol bytes，逐條呼叫 tool-index 的獨立 `rasm2` RV32 decoder。按標準 RV32IMC 的低位長度規則切分，逐條核對固定人工審視 ledger 的地址、bytes、rasm2 文字並重組輸入；這只證明這批 bytes 的切分與固定觀察一致，不證明 decoder 真正消耗的長度或一般 ISA 指令合法性。單行非空亦不保證合法；不聲稱能擋住所有非法編碼。Xwchc 擴充可能有不同解讀，這不是其解碼或合法性證明。缺工具、截斷、所列格式異常或固定 ledger 改變即失敗。輸出 JSON 包含工具和 manifest 雜湊、flags、完整 section、relocations 和每條指令。以下是特定 bytes 的手動審視觀察，C/C++ candidate bytes 均相同。rasm2 沒有傳入實際 PC，單條解碼的分支字串以零起點呈現，絕不可當作實際目的地。獨立從 C.BEQZ bitfield 計算相對目標，與固定預期核對：原 `0x90d6 → 0x90e0`，candidate symbol-relative `0x22 → 0x26`；兩者只是編碼目標，不證明可達性。窗口中的 `jalr`/`jr` 為間接跳轉，不能由指令 bitfield 推出目的地。

## 原 BIN：68 bytes，25 條

```text
90cc b147       li a5, 12
90ce b307f402   mul a5, s0, a5
90d2 a697       add a5, a5, s1
90d4 8847       lw a0, 8(a5)
90d6 09c5       beqz a0, 0xa
90d8 b7070400   lui a5, 0x40
90dc bc57       lw a5, 104(a5)
90de 8297       jalr a5
90e0 b147       li a5, 12
90e2 b307f402   mul a5, s0, a5
90e6 8545       li a1, 1
90e8 b3958500   sll a1, a1, s0
90ec 2244       lw s0, 8(sp)
90ee b240       lw ra, 12(sp)
90f0 c205       slli a1, a1, 0x10
90f2 03c5610a   lbu a0, 166(gp)
90f6 c181       srli a1, a1, 0x10
90f8 be94       add s1, s1, a5
90fa b7070400   lui a5, 0x40
90fe 23a20400   sw zero, 4(s1)
9102 23a40400   sw zero, 8(s1)
9106 03a3c705   lw t1, 92(a5)
910a 9244       lw s1, 4(sp)
910c 4101       addi sp, sp, 16
910e 0283       jr t1
```

## candidate：80 bytes，symbol-relative offsets

```text
00 0111       addi sp, sp, -32
02 06ce       sw ra, 28(sp)
04 22cc       sw s0, 24(sp)
06 26ca       sw s1, 20(sp)
08 4ac8       sw s2, 16(sp)
0a 4ec6       sw s3, 12(sp)
0c 52c4       sw s4, 8(sp)
0e 2e84       mv s0, a1
10 b145       li a1, 12
12 b304b402   mul s1, s0, a1
16 aa94       add s1, s1, a0
18 8844       lw a0, 8(s1)
1a 3a89       mv s2, a4
1c 328a       mv s4, a2
1e 93898400   addi s3, s1, 8
22 11c1       beqz a0, 0x4
24 8296       jalr a3
26 03450a00   lbu a0, 0(s4)
2a 23a20400   sw zero, 4(s1)
2e 83270900   lw a5, 0(s2)
32 8545       li a1, 1
34 b3958500   sll a1, a1, s0
38 c205       slli a1, a1, 0x10
3a c181       srli a1, a1, 0x10
3c 23a00900   sw zero, 0(s3)
40 f240       lw ra, 28(sp)
42 6244       lw s0, 24(sp)
44 d244       lw s1, 20(sp)
46 4249       lw s2, 16(sp)
48 b249       lw s3, 12(sp)
4a 224a       lw s4, 8(sp)
4c 0561       addi sp, sp, 32
4e 8287       jr a5
```

## 可證差異及界限

* candidate 比所選原窗口長 12 bytes；前者是完整 object symbol，後者只是固定窗口，不能由此推論完整原函式長度。
* 兩者都有間接 `jalr` 和末尾 `jr`；原窗口以 `lui`/load 組合取間接目標，candidate 使用傳入寄存器及指標 load。這些指令本身不證明目標值或動態可達性。
* 原窗口 `lbu 166(gp)`；candidate 是 `lbu 0(s4)`。原兩次 store 在 finish 指標 load 前；candidate 的第二次 store 在該 load 後。記憶體位置是否 alias、實際效果及路徑需額外證據。
* candidate frame 調整 32 bytes 並存取六個保存槽；原窗口展示還原三個寄存器和 `sp + 16`，其窗口外 prologue 未在此比較。
* 兩個實際 object 的 ELF relocation 清單皆為空，故沒有待映射的 candidate 指令 relocation；不能將空 relocation 解讀成已連結絕對地址。若出現 relocation，腳本按實際 ELF section-relative offset 和已知寬度對應覆蓋指令，未知寬度或非邊界 fail closed。

負測使用真編譯 ELF 損壞 header、截斷、架構和 symbol bytes，以及不完整/長指令、未對齊地址、decoder 無效輸出、看似合理但錯誤的固定 ledger 文字與缺工具。另在真 ELF 上注入合成 relocation records 測試已知、未知、跨 symbol 界線及其他 section；單獨的合成 mapping 亦涵蓋跨指令與 symbol 外。這些 records 並非真 ELF 中出現的 relocation。正常和 `-O` 測試見重現命令。未執行原 BIN，未連設備，未修改原 BIN 或正式 source。
