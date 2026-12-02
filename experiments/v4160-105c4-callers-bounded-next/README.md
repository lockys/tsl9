# V4.1.60 0x105c4：有限直接引用與 raw pattern

離線靜態證據；不是完整 caller graph、ABI 還原或執行結果。從 repo 根目錄：

```text
python -B experiments/v4160-105c4-callers-bounded-next/scan.py
python -OB experiments/v4160-105c4-callers-bounded-next/scan.py
python -B experiments/v4160-105c4-callers-bounded-next/test_scan.py
python -OB experiments/v4160-105c4-callers-bounded-next/test_scan.py
```

執行測試與 CLI 只需 Python 標準函式庫，不連網、不執行 firmware 或 Git。檢查使用非 `assert` 的明確例外，`-O` 下仍有效。測試包括全部 2048 個 C.JAL 位移、JAL 位元與正負極限、獨立 rasm2 解碼向量及三條真實 JAL、32-bit 回繞、短尾與 odd offset、錯誤目標，以及在完整 BIN 副本首尾及連續奇偶等多個位置插入 raw pattern。每個副本都攔截兩個 decoder 的每次呼叫，逐一對照整個副本中各 offset 的實際 bytes 與 PC，並對照呼叫總數。odd PC 使用 odd target：因立即數必為偶數，odd PC 不可能直接到 even `0x105c4`。

## 身份與可攜輸入

完整 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；本報告沿用 offset 0 → PC `0x8000` 映射，範圍 `[0x8000,0x1ac00)`。hash 固定身份，不獨立證明來源或映射。全 BIN 本身在 repo 中，不複製。

直接讀取主工作樹下列精確路徑並逐一驗證 SHA-256，不依賴 `evidence/` 的本地快照；缺檔或變動即失敗。hash 固定內容，並不自行證明發布狀態或來源權威。

| 身份 | 主工作樹路徑 | SHA-256 |
|---|---|---|
| manifest | `src/source-build-manifest.json` | `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739` |
| owner | `src/native/receive/feature_state_records.c` | `19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3` |
| spec | `experiments/tsl9-feature-state-records/spec-v1.json` | `4e04e3fdb4bf8f0d6bae85eb8f7f21071b800ea72719d9e45fa62083827aa893` |
| candidate | `experiments/v4160-new-leaf-turn/leaf.c` | `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff` |

測試從 `scan.py` 讀一次 bytes，核對固定 SHA-256 `b4f361bf8adca851119fde6fe4bd61ad2afee41736907b44aa92d329dffdd493`，直接 `compile`/`exec` 這些 bytes；CLI 仍是普通 Python 腳本。測試建立真正 timestamp-based 惡意 stale `.pyc`，用相同大小和 mtime 替換來源，確認普通 import 實際執行了 stale bytecode，而 pin 後 compile/exec 使用來源；並測來源及所有四個輸入 pin 變異。更新 `scan.py` 時需獨立審查後同步更新測試中的 hash。

manifest 指定 owner 路徑、其 hash、`feature-state-records` 單元及 `queue-consumer-a0-a5` profile；spec 的 `[105c4,105d0)` hash 為 `1a6fc39c99d02ec06c68795a2a9823f2e9b296a66a4572eea549eed337af4ae3`，與 BIN 12 bytes 相同。這是來源聲明與 bytes 的關聯，不是重新編譯或已連結的 ELF relocation 證明。

## 機器碼及 candidate

| PC | bytes（little endian） | 指令／效果 |
|---|---|---|
| 105c4 | `03453500` | `lbu a0,3(a0)`，讀取一 byte 並零擴展 |
| 105c8 | `7115` | `c.addi a0,-4`，RV32 模數運算 |
| 105ca | `13351500` | `sltiu a0,a0,1`，結果為 0 或 1 |
| 105ce | `8280` | `c.jr ra`，目標 `ra & ~1`，不寫 link |

因此成功讀取時最終 `a0` 為 `byte == 4`；讀取位址為入口 `a0 + 3`（RV32 位址運算）。本段只明確寫 a0、讀一 byte，不寫記憶體，不讀 a1；其他一般暫存器未由這四條指令寫入，ra 被讀取。fault、存取合法性及呼叫鏈不由 bytes 保證。

主工作樹 candidate 是 `unsigned leaf(const volatile unsigned char *p)`，正常分支 `return p[3] == 4;`，並有 `NEGATIVE` 的 `== 5`。在有效存活物件內至少四個可讀 bytes 等 C 前提下，回傳值吻合；`volatile` 是 candidate 的模型選擇，未由機器碼證明。它表達單一 pointer 參數及 unsigned 返回值，不描述其他暫存器保留，也不證明原本 C prototype、ABI、記憶體合法性或任何呼叫者。

## formal symbol 的直接 relocation 與窄窗口

主工作樹 owner 中，對 `tsl9_feature_state_records_provider_105c4` 恰有兩筆文字層 `R_RISCV_PCREL_HI20` 直接引用；配對各自 `PCREL_LO12_I` anchor。spec `PC_relative_pairs` 分別標為 `callback-address`。這些是**取位址 relocation**，不是直接 call；下表的原始 bytes 與 resolved immediate 均對照 BIN，所有窗口都有 pin。此計數限於這個 owner 文本的直接目標名稱，不涵蓋 alias、其他 object、鏈結後／間接引用。

| 窗口及原始指令 | 能夠限定的推論 |
|---|---|
| `10944: 4111` stack -16；`10946: 22c4` 存 s0；`10948: aa85` mv a1,a0；`1094a: 2a84` mv s0,a0；`1094c: 17050000 130585c7` auipc/addi a0,-904 → 105c4；`10954: 06c6` 存 ra；`10956: eff07fee` JAL ra → 1083c | 窗口入口 a0 同時複製到 a1/s0，a0 改為 leaf 位址，再直接跳至 1083c；不證明執行到此。 |
| `1083c: 4111 aa87 2e85 22c4 06c6 8297` | 依序 stack -16、mv a5,a0、mv a0,a1、保存 s0/ra、`c.jalr a5`。若從上述路徑連續到此且無其他干擾，間接目標為 105c4，callback 的 a0 為 10944 入口 a0；其他參數不從此窗口推定。這只是條件路徑，不是所有間接 caller 的列表。 |
| `10bc2: 4111 22c4`；`10bc6: 97060000 9386869a` → a3=1056e；`10bce: 2a84 0946 a945 13856114 06c6`；`10bda: eff0dfbe` JAL ra → 107c6 | 首先建立**另一個** 1056e 位址，保存入口 a0 至 s0，設 a2=2、a1=10、a0=gp+326，然後呼叫 107c6；不可把這個 JAL 當作直接呼叫 105c4。 |
| `10bde: 2287 2244 b240`；`10be4: 97060000 9386069e` → a3=105c4；`10bec: 0d46 a945 13857114 4101 e1b7` | mv a4,s0，恢復 s0/ra；取得 leaf 位址至 a3，a2=3、a1=10、a0=gp+327，恢復 sp，`c.j` → 10bbe。若前一呼叫正常返回且保存 s0，a4 是 10bc2 的入口 a0；這是條件假設，不是對前一外部呼叫或 ABI 的證明。 |
| `10bbe: 6ff09fc0` JAL x0 → 107c6；`107c6: 0111 22cc 2a84 3a85 26ca 06ce 2ec6 b284 8296` | tail jump 不寫 ra；107c6 建 stack、保存 s0、mv s0,a0、mv a0,a4、保存 s1/ra/a1、mv s1,a2、`c.jalr a3`。在上述條件路徑下 callback 的 a0 為先前保存的入口指標；a1=10、a2=3 在此窄窗口未被改寫，但不能保證它們是原 ABI 參數。 |

## 獨立解碼向量來源

使用 tool-index 中 `C:\Users\locky\Tools\radare2\bin\rasm2.exe`，版本 `6.2.4 +1`（commit `485e5e205b190fc297a2a95a6f982ff5d9f54039`），離線執行以下命令產生**反匯編預期值**；不執行 target。兩個 C.JAL 的固定輸入 bytes 為手選 hex，非測試編碼器產出。此版本的 RISC-V assembler 對 `c.jal 0x1100` 回報無法組裝，因此這些是 rasm2 **反匯編**生成的向量，不能聲稱由 rasm2 彙編生成。它把 RV32 C.JAL 顯示為 `jal`；測試明確檢查隱含 rd=x1、正負 displacement 與 target。

```powershell
& 'C:\Users\locky\Tools\radare2\bin\rasm2.exe' -a riscv -b 32 -s 0x1000 -d 0122     # jal 0x1100 (+256)
& 'C:\Users\locky\Tools\radare2\bin\rasm2.exe' -a riscv -b 32 -s 0x1000 -d 7d3f     # jal 0xfbe (-66)
& 'C:\Users\locky\Tools\radare2\bin\rasm2.exe' -a riscv -b 32 -s 0x10956 -d eff07fee # jal ra, 0x1083c
& 'C:\Users\locky\Tools\radare2\bin\rasm2.exe' -a riscv -b 32 -s 0x10bda -d eff0dfbe # jal ra, 0x107c6
& 'C:\Users\locky\Tools\radare2\bin\rasm2.exe' -a riscv -b 32 -s 0x10bbe -d 6ff09fc0 # j 0x107c6 (rd=x0)
```

最後三條 bytes 另逐一從 pin 過的真實 BIN 指定 PC 讀取，再檢查 decoder 和 scan；測試時不要求安裝 rasm2。

## 全映像 raw 掃描範圍與結果

在完整 BIN **每一個 byte offset**（含奇數、重疊、資料），掃描完整 little-endian 4-byte JAL opcode `0x6f`，及 2-byte RV32C C.JAL opcode `half & 0xe003 == 0x2001`；decoder 實際呼叫分別 76797 與 76799 次（計數在每次呼叫處遞增）。自寫 decoder 組合立即數並 sign-extend，target 為 `(PC + delta) mod 2^32`；JAL 包含全部 rd，C.JAL 隱含 rd=x1。結果：兩種 raw pattern 解析至 `0x105c4` 的命中皆 **0**，因此沒有可列的直接 JAL/C.JAL caller。對 odd 位置的掃描不是將其當有效指令；所有可能的命中均標 `raw pattern; instruction boundary and reachability unproven`，包括 halfword 對齊但可能是另一指令的中間或資料。x0 JAL 亦非 call。C.JAL 解釋限 RV32C（RV64C 相同 encoding 為 C.ADDIW）。

沒有掃描 JALR、C.JALR、C.J、其他分支、非相鄰取址、runtime 修改、其他映像或隱含 alias；本次零命中不證明沒有間接 caller、沒有其他控制流或可達性。表中兩條條件間接路徑也不宣稱完整。未在設備執行，亦不證明原始 ABI。
