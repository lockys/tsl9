# V4.1.60 gp leaf：離線純 C/C++ 編譯連結探測

從 repository 根目錄重播（兩個輸出目錄均必須不存在，父目錄須存在）：

```sh
python -B experiments/v4160-gp-leaf-pure-c-probe/probe.py --out experiments/v4160-gp-leaf-pure-c-probe/my-run
python -O -B experiments/v4160-gp-leaf-pure-c-probe/probe.py --out experiments/v4160-gp-leaf-pure-c-probe/my-run-O
python -B experiments/v4160-gp-leaf-pure-c-probe/test_probe.py
python -O -B experiments/v4160-gp-leaf-pure-c-probe/test_probe.py
```

預設 Android NDK 27.1.12297006，可用 `--ndk-bin` 指定工具目錄。需要 clang、ld.lld、llvm-readelf、llvm-objdump；這些工具是受信任的實驗依賴，版本文字記錄於報告但不驗證二進位身分或供應鏈。`--out` 必填且必須全新，絕不覆寫既有 `results/`。每個 case 保存 linker script、完整 object/ELF、命令、`readelf -aW` 和 object/ELF 反組譯。完成後 `summary.json` 記錄整個 section bytes、期望、實際及 errors；任一矩陣不符退出非零但保留完整報告。工具失敗等提前中止時保留已寫的局部檔案，可能沒有 summary。只離線編譯及連結，未執行韌體、模擬器或硬體。

參考 BIN 固定長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，線性基址 `0x8000`；hash 是身分 pin，不認證來源。另核對 `0x186aa` 的 `97c1fe1f93816195`，依前一 survey 的 AUIPC/ADDI 解碼，啟動 gp 是 `0x20004000`。每個 ELF 只包含探測 leaf，非完整韌體；檢查 ELF RV32、可執行 section 原位及 executable PT_LOAD 映射，再與 BIN 的完整 6-byte window 比較。

## 實測

Android clang 18.0.2 / LLD 18.0.2；`rv32imac_zicsr`、`ilp32`、`-Oz`，C11 與 C++17。`leaf.c` 無 asm、無指定指令或 byte payload：分別回傳 `extern volatile unsigned char` 的值和 `extern unsigned char` 的位址；hidden 只是編譯器的 visibility 擴充。linker 提供 witness 位址，不聲稱是原始符號名稱或配置。

`-fno-pic -msmall-data-limit=8` 並以 `--relax --relax-gp` 連結，gp 設 `0x20004000`、witness 分別 `0x20004115` 和 `0x200040e8`，兩語言、hidden/default 均得到：

| section 原位 | 完整輸出 = 原 BIN | 指令 |
|---|---|---|
| `0xf992` | `03c551118280` | `lbu a0,277(gp); c.jr ra` |
| `0xd190` | `1385810e8280` | `addi a0,gp,232; c.jr ra` |

`-msmall-data-limit=0` 同樣成功：這裡 extern 無需實際放入 small-data section，關鍵是 linker gp relaxation；不是說所有 small-data 組合都相同。這是此工具及配置下兩個 leaf 的實測 byte 精確相同，不是完整映像或任意 C 實作成功。

以 `results/c_hidden_static_gp_normal/evidence.txt` 為例，object 先有 witness 的 `R_RISCV_HI20`、`R_RISCV_LO12_I` 和 `R_RISCV_RELAX`；連結後以 `--emit-relocs` 保留的完整 relocation 顯示 relaxation 與 `R_RISCV_NONE`，並非單靠 relocation 名稱判斷。最終反組譯明確以 **gp 作為 rs1**，因此機器碼執行時依賴 live gp，而非以 LUI 固定產生同一絕對位址。這仍以進入 leaf 時 gp 為 `0x20004000`、ra 有效為前提；load 另假設 RAM 位址可讀，無法由此證明硬體或 caller 狀態。

## 精確期望矩陣

以下每格依序為 `(d190, f992)` 的 exact；T 為完整 section 等於原始六 bytes，F 為不等。表對 C11、C++17 各自逐 case 適用；並非「全部成功」的斷言。欄位分別是 normal、wrong_gp、wrong_witness、shifted_pair、wrong_semantics。static_nogp 明確為 `--no-relax-gp`（不是 `--no-relax`）；pic_gp 有 `-fpic --relax --relax-gp`。

| visibility / 配置 | normal | wrong_gp | wrong_witness | shifted_pair | wrong_semantics |
|---|---|---|---|---|---|
| hidden / static_gp | TT | FF | FF | TT | FF |
| default / static_gp | TT | FF | FF | TT | FF |
| hidden / static_nogp | FF | FF | FF | FF | FF |
| default / static_nogp | FF | FF | FF | FF | FF |
| hidden / pic_gp | FF | FF | FF | FF | FF |
| default / pic_gp | FF | FF | FF | FF | FF |
| hidden / static_zero | TT | FF | FF | TT | FF |
| default / static_zero | TT | FF | FF | TT | FF |

程式逐項比對、檢查 80 個 ID 唯一且完整，並驗證 visibility、config、variant 與 ID 一致；測試也篡改矩陣、metadata 與輸出並驗證非零退出及報告保留。舊的 `results/summary.json` 缺少這三個 metadata 欄位，測試在記憶體中依 ID 明示補齊後才檢查；這是資料轉換，不表示舊 JSON 本身能通過 `check_results`。這些預期是此版本工具鏈實測的回歸基準；其他工具鏈差異會被拒絕，不能視為通用規律。已有 `run-guard-normal/`、`run-guard-optimized/` 為新跑的完整矩陣，原始 `results/` 不變。

## 對照與負例

80 case：兩語言 × hidden/default × 四配置 × 五個 witness/語意。`summary.json` 為逐 case 證據；所有 case 的 object/ELF 及完整表格留存。

* static `--no-relax-gp` 正常 witness 兩 leaf 均 10 bytes：`374500201305850e8280`、`37450020034555118280`，依賴 LUI 固定位址，不依賴 live gp。
* hidden PIC 即使 `--relax-gp` 仍為 10 bytes，使用 PC-relative；default PIC 可能經 GOT，均依保存的實測結果而非推論為準。
* 單改 linker gp 為 `0x20004004`，不改 witness：gp-relaxed 結果為 `1385410e8280`、`03c511118280`，與原 6 bytes 不同。若硬體 gp 仍為原值，存取/返回位址亦不正確。
* 只將兩 witness 加一，得 `1385910e8280`、`03c561118280`，不同於原始；語意負例分別回傳位址加一及 signed byte，得 `1385910e8280`、`038551118280`。這些不同的六 bytes 已保存，沒有用 payload 強制修正。
* gp 和兩 witness 同時加 `0x100`，static gp-relaxed 的指令仍完全相同：相對差不變，但這並非正確啟動 gp/witness。若執行時仍為原 gp，實際位址仍是原 witness；若 live gp 改變，實際位址也改變。故不能僅由 byte 相等推論固定的絕對位址，亦不能將此負控制視為正確部署。

上述只是靜態 ABI 與有限個編譯配置的結果；不證明所有 caller 保留 gp、該記憶體有效或其他三個候選可重建。`readelf -aW` 保留完整工具輸出，但本驗證器不是通用 ELF 安全驗證器。
