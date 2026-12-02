# V4.1.60 residual entry：獨立原生 producer

依已封存 `../code/proposal.json` 保存四段原始條件程式碼：

| 自有 anchor 尾碼 | original VA 區間（右端不含） | bytes |
|---|---|---:|
| `residual_entry_10c34` | `[10C34,10C36)` | 2 |
| `residual_entry_10c36` | `[10C36,10C7A)` | 68 |
| `residual_entry_10d2e` | `[10D2E,10D30)` | 2 |
| `residual_entry_10d30` | `[10D30,10D60)` | 48 |

總共 **120B、42 條原始指令、4 個獨立 executable sections**。四個自有 GLOBAL 符號均為 **NOTYPE/size0**，沒有 C-callable prototype，也沒有把原 canonical 升格為 FUNC。沒有新增 RO、record storage、RAM、table、alias 或 canonical provider。

來源與 plan 為 `src/residual_entry_native.c/.h` 及 `residual-entry-plan.json`。C 檔是精確 instruction-storage 的 inline assembly container；不是高階 C 語義或完整原始碼還原。控制流與入口依據沿用已封存 code proof：兩組來源資料指標分別含 `10D30/10D2E` 與 `10C36/11544/10C34`，其 base 被捕獲程式交給未知 resident slot。實際讀取、選用、呼叫方式、ABI、別名及 lifetime 仍未被證明。

基線是 `exports/v4160-reachable-code-stage.json` 指定的 actual 656 allocations／8267 RELA／23 UND。每段與舊 allocation 的差集均已核合，沒有重配舊 bytes。唯一 standalone UND 是現存真 `__tsl9v4160_ram` carrier，四個 PC-relative target 都以其真 offset 表示；本單元不為它製造定義。原 23 個 canonical UND 必須在後續完整整合中維持，本 producer 沒有聲稱完成該整合。

## 實際驗證

Canonical receipt：`build/d25acba530fe4fefbb098c1fe99d6b42/verification.json`。

- 用既有 NDK clang 各自編譯 C11、C++17，target `riscv32-unknown-elf`、RV32IMAC/ILP32；沒有執行產物。
- 兩個實際 ELF32/ET_REL/EM_RISCV 物件 bytes 相同。實際 4 個 ALLOC code sections 為 120B、4 個 GLOBAL NOTYPE0、13 筆 RELA。
- RELA 多重集為 BRANCH16×3、RVC_JUMP45×2、PCREL_HI20×4、own-PCREL_LO12_I×4；LOW 必須回指同實體 section 內的正確 HI。
- 舊 frozen `verify-reachable-code-extension.py` 的 **source_gate 與 gate** 已實際接受本 0RO plan。舊完整 countercases 額外假設有 RO/table，故沒有假造資料去呼叫它；本單元使用自己的 artifact countercases。
- 在 host 上只計算 ELF relocation 表達式並更新記憶體中的 section buffers，四段結果均逐 byte 等於原 ID2966。沒有寫出還原 BIN、沒有呼叫 linker、沒有產生 executable/address-witness 或執行 RV32。
- 每種語言 7 個實際 ELF mutation fixtures 都重開解析並被拒絕：私有 anchor 改 FUNC、SHN_ABS、非零 size，RET opcode 變動，branch addend 改變，LOW 指向錯誤符號，以及刪除一筆 RELA。共 14 個反例。

較早 `build/95b22a6f7f8e424d87a8334222fb0508` 保留為歷史首輪 PASS；之後只補強 producer verifier 的 baseline-stage、原 proof members 與舊符號碰撞 checks，再產生上述 canonical receipt。C/H/plan 未變。歷史 receipt 的舊 verifier hash 不當作目前可重播來源。

## 原生唯讀重播

從原 W 工作目錄執行：

```powershell
python -B apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/native-producer/verify-native.py --check apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/native-producer/build/d25acba530fe4fefbb098c1fe99d6b42/verification.json
```

`--check` 只重讀來源、基線實物、編譯物件與 mutation fixtures，核對 hashes、typed metadata、13 筆語意 RELA、own-HI、原始 bytes，沒有編譯或寫入。產生與編譯腳本在 scope 封存後會拒絕再次 `create/build`。

所有寫入均限制在本 scope。沒有修改 ROOT、D、frozen verifier 或舊 sealed code proof；沒有連網、目標執行、模擬、硬體/Flash 操作或 BIN。後續完整整合與 23 個平台/opaque 契約仍由父工作處理。
