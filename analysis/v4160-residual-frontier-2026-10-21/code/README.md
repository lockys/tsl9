# ID2966 V4.1.60：剩餘 code frontier

這是本機靜態、來源綁定的條件 entry 提案，不是 native 整合、可刷寫 BIN 或 resident ABI 證明。沒有執行原始或重建 RV32、模擬、連網、硬體操作，也沒有修改 ROOT/native、D 或舊 seal。

基線是 `reachable-code-extension-f9e3d9060b7d455e9fe0a1301b219abe/verification.json`，SHA-256 `00231f94565e68b5a8d85df6a5c5fbc1a0e2d18a104a39d18415b604e3a67cc6`。自行讀 actual C/C++ ELF 得到 656 allocations、8267 RELA、23 named UND；numeric witness 每段已納入 bytes 都與固定 ID2966 原檔相等。原檔 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，分析基址 `0x8000`。

## 可整合的最小範圍

| 獨立條件入口 | 原始區間（右端不含） | bytes | 入口證據 |
|---|---|---:|---|
| `10C34` | `[10C34,10C36)` | 2 | 原檔 `1A67C` 的完整 LE32 指向這條 RET。 |
| `10C36` | `[10C36,10C7A)` | 68 | 原檔 `1A674` 的完整 LE32 指向此 setter。 |
| `10D2E` | `[10D2E,10D30)` | 2 | 原檔 `1A66C` 的完整 LE32 指向這條 RET；不是前輪 `10CE0` 可達尾端。 |
| `10D30` | `[10D30,10D60)` | 48 | 原檔 `1A668` 的完整 LE32 指向此 wrapper。 |

兩個 12B 候選 record 的原 word 值為 `1A668:{10D30,10D2E,0}`、`1A674:{10C36,11544,10C34}`。這裡的 12B 是三個已讀 word 的來源範圍，**不是已證 resident 讀域或原始 C record extent**。

已捕獲 `12372/12376` 取 base `1A674` 至 a2，`1237A/1237E` 取 base `1A668` 至 a1，`12382` 透過 nominal `401B0` slot 呼叫未知 callee。證據支持保存這四個來源指標所選定的條件 entry；未知 callee 是否讀取、如何選擇或呼叫這些值，以及 ABI、別名與時序，均沒有被觀察到。

合計 **120B、42 指令、4 個實體 code 單元**。從每個獨立入口的 CFG 均能走訪各段全部 bytes，不靠相鄰符號或填洞。新增 **5 個 direct control RELA＋4 組 own-HI/LOW RAM pair＝13 RELA**；3 個 RET、1 個未知間接 call、1 個未知間接 tail；沒有缺失的新 direct callee。

`10C36` 比較 a0 與三個既有 RAM halfword；匹配後選取 12B stride 中的 byte，寫入 a1 的低 byte。四個 PC-relative 目標全在既有 RAM carrier，不配置新 RAM。`10D40` 呼叫從 nominal `40038` 讀出的值，回來後 `10D4A` 做 `a0 % 1000000` 放至 a2，將保存的原 a1 放至 a0、a1 清零，再於 `10D5E` 尾跳從 nominal `40170` 讀出的值。這些 slot 的實際功能與正常返回條件未被證明，不能直接稱為計時 API。

建議四個自有 code labels 均為 GLOBAL NOTYPE/size0，不宣稱原 C 函式簽章。原 23 個 canonical UND，尤其 `1A668/1A674`，必須維持；本提案不新增 record RO、不用同 VA code storage 自動綁定 canonical。若整合成功，來源 coverage 僅可從 76300B 增至 76420B、缺口 bytes 從 500B 降至 380B；這些是 bytes 計數，並非功能百分比。

## 沒有納入的範圍

本次要求中的 `[11356,11442)` 236B **已存在**於 `.text.tsl9v4160.conditional_runtime_11356` `[11356,114E2)` 396B，且 actual witness bytes 與原檔相同。新增配置必須為 0，不能重複保存。

`81CA..81DE` 是可解碼的 20B 本地序列，呼叫既有 `81B0` 後相乘並返回；但在本次捕獲 code 的 direct/相鄰 own-register AUIPC/LOW 入邊，以及完整原檔的 LE32 指標搜尋中，都沒有找到獨立入口證據。`18630..18638` 是四條各自 self-jump；亦無上述入口證據。硬體 vector 選擇未知，不能只從相鄰的已納入 vector-loop pool 推定它們必須執行。兩者均保留未納入，不等同 padding。

`8446/8496/851E/19CA6` 各 2B 都是原始 `0000` halfword；沒有證據可當作已知 instruction entry 或 NOP，不用補 code。物理 ISA 與 inertness 也沒有由零值證明。r2 對這些非法/未知邊界可能顯示比 `size` 更長的 lookahead bytes；checker 比對完整顯示 bytes 與原檔，但只對真正納入的 42 條指令要求 exact width，不把 lookahead 當指令範圍。

掃描目前所有已捕獲 code 共 **24543 條原始指令**，沒有指向本輪 code 候選視窗的 direct control 或相鄰 own-register AUIPC/LOW。完整原檔指標搜尋為上述四個 entry 找到各自唯一的 LE32 occurrence。這些界限沒有關閉任意間接指標或未捕獲來源的可達性。

`proposal.json` 含全部 30 holes/500B 的來源 SHA 與分類、duplicate correction、四個 root CFG、完整 instruction/direct/pair ledger、原 pointer words 與 caller PC。

## 唯讀重播

在原 W 工作目錄執行：

```powershell
python -B apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/code/check-code.py --check
```

這會重讀固定原檔、actual ELF 與已保存有界 r2 快照，重算並要求 `proposal.json` byte-exact，不呼叫 r2、編譯器、連結器或執行目標。快照只作反組譯文字；指令寬度、raw bytes、direct immediate、相鄰 HI/LOW、儲存體重疊與 CFG 由本機 checker 再核合。
