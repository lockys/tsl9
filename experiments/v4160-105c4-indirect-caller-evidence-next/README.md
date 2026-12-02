# V4.1.60：兩個間接呼叫 trampoline 的局部證據

離線、靜態、手工限定窗口；不是全程式 CFG、完整 caller graph、ABI 還原、執行結果或可達性證明。本資料延伸 [`../v4160-105c4-callers-bounded-next/`](../v4160-105c4-callers-bounded-next/README.md)，但 verifier 不依賴其程式或輸出。所有 PC 均**假設**完整 BIN offset 0 對應 PC `0x8000`，RV32 little-endian，包含 C 指令；這是分析映射而非由 hash 證明的載入地址。BIN 長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，路徑 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`。

## 證據與重播

`disassembly.txt` 是 rasm2 6.2.4 +1 對真 BIN 所取五個窗口逐指令的原始反組譯（地址、長度、bytes、文本）；窗口 `[105c4,105d0)`, `[107c6,10816)`, `[1083c,10870)`, `[10944,109c4)`, `[10bbe,10bf8)`。`seqz`、`ret`、`bleu` 等為工具別名，不是額外效果。這些窗口從指定入口按指令長度解碼，邊界只是手工假定，不排除其他入口、重疊解碼或外部邊。直接呼叫的 callee 本體刻意作邊界，不把其行為視為已知。

反組譯採用本機 tool-index 的 `C:\Users\locky\Tools\radare2\bin\rasm2.exe`，對各窗口以 Python 唯讀切片 `BIN[pc-0x8000:end-0x8000].hex()`，執行 `rasm2.exe -a riscv -b 32 -s <pc> -D <hex>`；僅分析 bytes，不執行 target。對任何碼路徑並無可達性結論。

在 repo 根目錄（也可將 BIN 路徑作 `verify.py` 唯一參數）：

```text
python -I -B experiments/v4160-105c4-indirect-caller-evidence-next/verify.py
python -I -B -O experiments/v4160-105c4-indirect-caller-evidence-next/verify.py
python -I -B experiments/v4160-105c4-indirect-caller-evidence-next/test_verify.py
python -I -B -O experiments/v4160-105c4-indirect-caller-evidence-next/test_verify.py
```

標準函式庫，僅讀 BIN；不需要 rasm2、其他實驗、網路或執行 firmware。verifier 先核全檔長度/hash，再核手寫五窗完整 bytes、獨立位元解碼 15 條所列直接 branch/jump 和四組 AUIPC/ADDI；不以 disassembly.txt 當輸入。測試另繞過 hash 層，逐 byte 翻轉各窗口、測越界、短 BIN、錯 hash、誤把 jalr 當直接目標等；一律明確拋例外，`-O` 不消除。此 verifier 固定 bytes 和所列直接邊，**不驗證反組譯文本、全部指令語意、事件模型或路徑可達性**；人工審閱仍必要。窗口常數和報告互相一致不構成獨立來源。hash 只固定身份，非來源、映射或正確性證明。

## 約定與未知值

以下是條件事件模型，不執行程式。`S` 為各 trampoline 入口 sp，所有算術為 RV32；`M[x]` 為實際記憶體內容。保存/載入、任何 callback 的 load、其他 load/store 都可能 fault；事件僅描述此前操作成功、指令確實依窗口順序執行的分支。`jalr` 先讀目標再寫 `ra=PC+2`，PC 為目標 `& ~1`；目標不因此有效。外部 callee 包括 `820c`、`9124`、`1074c`、`12a08` 以及一般情況下的 `a3/a5`：除指令明示的 link 外，其寄存器、記憶體、副作用、是否返回及返回地址一律未知，不能自動套用 C ABI。後文「正常回到某 PC」只是條件，不自動保證 sp、s0、s1 或 stack 沒被改寫。`ret` 也是間接跳至**當時** ra 清最低位，非已知 caller。

## 0x1083c 的完整局部 CFG（到 return / 外部 call 邊界）

| 區塊與邊 | 條件寄存器/stack 事件 |
|---|---|
| `1083c–10846` | `sp=S-16`；`a5=入口 a0`；`a0=入口 a1`；`M[S-8]=入口 s0`，`M[S-4]=入口 ra`；`jalr a5`：link `ra=10848`，目的 `入口 a0 & ~1`，一般未知。若 callback 不返回，沒有後續事件。 |
| `10848–1084a` | **若**控制回到 10848，`s0=該時 a0`；零 → `10866`，非零 → `1084c`。這是 callback 返回值的消費，但只能稱為返回時的 a0。 |
| `1084c–1084e` | `a0=0`，直接 call `820c`，link `10852`。callee 任意；只有若其回到 10852 才繼續。 |
| `10852–10862` | `a3=0,a2=2000,a1=0,a0=107c0`（AUIPC/ADDI）；直接 call `9124`，link `10866`。其身份/效果未知；若不回到 10866，沒有本地尾段。 |
| `10866–1086e` | `a0=當時 s0`；依**當時 sp** 載入 `ra=M[sp+12]`、`s0=M[sp+8]`，`sp+=16`，`ret` → loaded ra `& ~1`。唯有 sp 仍是 S-16 且相關 slot 未被改寫才恢復入口 ra/s0；若要說輸出仍等於 callback 返回值，還須 s0 在中間所有 callee 保持。零路徑無此兩次外部 call，但 callback 本身仍可能改寫 stack/sp。 |

從 `10944` 的指定連續路徑，`a1` 和 s0 是入口指標 P，`a0=105c4`，JAL link 為 `1095a`。在上述路徑及正常讀取下，已知 leaf `105c4` 的四條指令只讀 `M8[P+3]`、改 a0、讀 ra，不改 sp/s0/記憶體，返回 `a0=(M8[P+3]==4)`，並返回 `10848`。若 leaf 讀取 fault 或此入口／地址不合法則沒有該結論。值為 0 時，且兩層原本的 stack 存取都成功、slot 不遭其他外部改寫，直接走 `10866`，以 0 回到 `1095a`；值為 1 時，需額外假設兩個外部 callee 返回並維持相關 s0/sp/stack，才能推得 `1095a` 見到 1。不能把這個額外假設當作證據。

`1095a` 使用當時 a0 做零分支：零至 `109bc` epilogue return；非零再讀 `1095c` 的 PC-relative byte，若零亦至 epilogue。否則 `10966–109b0` 讀當時 s0 指向的 offsets 4、5、7、6、8，計算後寫半字 offsets 4、6 和 byte offset 8，並設 a0 為當時 s0；`109b4–109b8` 恢復 stack 後 tail jump `12a08`。這些讀寫亦可能 fault；s0 是否仍為 P、返回地址和 stack slots 是否保持，不能只因呼叫返回就推定。完整逐指令效果見窗口；`12a08` 不追入。

## 0x107c6 的完整局部 CFG（到 return / 外部 call 或 tail 邊界）

| 區塊與邊 | 條件寄存器/stack 事件 |
|---|---|
| `107c6–107d6` | `sp=S-32`；`M[S-8]=入口 s0`，`s0=入口 a0`，`a0=入口 a4`，`M[S-12]=入口 s1`，`M[S-4]=入口 ra`，`M[S-20]=入口 a1`，`s1=入口 a2`；`jalr a3`，link `107d8`，目的 `入口 a3 & ~1`，一般未知。 |
| `107d8` | 若回到此處：`a0==0` → `10810`；否則 → `107da`。 |
| `10810–10814` | `sb 0,0(s0)`，跳 `107ee`；使用的是**當時 s0**。 |
| `107da–107e6` | 讀 byte `M8[s0]`，讀 `a1=M32[sp+12]`，`a5=(byte+1)&255`；unsigned `a5>=a1` → `107f8`，否則 → `107ea`。 |
| `107ea–107f6` | 存低 byte `a5` 至 `M8[s0]`，再從當時 sp 的 +28/+24/+20 載入 ra/s0/s1，sp 加 32，ret 到載入 ra 清最低位。此路 a0 未由本地後續指令改寫，但 callback 自身結果未知。 |
| `107f8–1080c` | 存 0 至 `M8[s0]`，`a0=0`，直接 call `820c`（link `10802`）；若回到此處，從**當時 sp** 載入 s0/ra，`a0=當時 s1`，再載入 s1、sp 加 32，`jal x0,1074c`（tail；不寫 ra）。`820c` 可改 s1/sp/slots；tail callee 的行為和最終返回均未知。 |

一般 callback 或 `820c` 均可能更改 frame。僅當 sp 和各 slot 適當保持時，epilogue 才恢復入口值；不把此當 ABI 前提。直接 tail 到 `1074c` 不是對 `105c4` 的間接目標，也不是本窗口內的 return。

## 與兩條已知取址路徑的連結

`10bc2` 第一個 call：a3 由 `10bc6` pair 得到 **1056e**，而非 105c4；a0=`gp+326`，a1=10，a2=2，a4 未在窗口內定義。`10bda` JAL 進 `107c6`，link `10bde`。第一個 callback、callee、分支和是否返回都是未知；`107c6` 也可能 tail 到 `1074c`。若最後確實回到 `10bde`，此處不使用第一個 call 的 a0：`a4=當時 s0`，隨後從當時 sp 恢復 s0/ra；`10be4` pair 設 a3=105c4，a2=3、a1=10、a0=`當時 gp+327`，sp 加 16，`10bf6→10bbe→107c6` 均不寫 ra。若第一個 call 及其後續維持外層 s0、sp、slot，a4 才等於 `10bc2` 入口 P，tail 的 ra 才是外層入口 ra；當時 gp 也須另外維持才是原 gp。這些都是條件而非既定 callee 副作用。

在上述 tail 路徑確實到 `107c6`、且 a3 仍為 105c4 時，callback a0 是當時 a4（有額外保存條件才是 P）。leaf 成功讀取、返回時 s0 仍是 trampoline 入口 `gp+327`，s1=3，stack 不被 leaf 改寫，a0 僅為 0 或 1：0 分支向 `gp+327` 寫零並經 `107ee` 返回；1 分支讀此 byte，令 `n=(byte+1)&255`，若 `n<10` 存 n 並返回 a0=1，否則存零、call `820c`，再在上述未知條件下 tail `1074c`。所有具體讀寫/return 仍受合法性、fault 和 frame 條件限制。由指令指定的 `gp+327` 不保證是有效物件。

## C / volatile 的邊界

leaf 在成功讀取時的布林結果與先前 candidate `const volatile unsigned char *p` 的 `p[3] == 4` 一致，前提是 C 指標、生命期、至少四個可讀 byte 等成立。機器碼上的單次 `lbu` 不區分 volatile/non-volatile 來源；caller 的結果分支、callback 存取及其他外部呼叫也無法證明 volatile。局部可以觀察 RV32 寄存器的傳值、link、stack 保存慣例，**不能證明**原 C prototype、類型、調用約定或任意 callee 符合 RISC-V C ABI，更不保證合法 entry/成功執行。
