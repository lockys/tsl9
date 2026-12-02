# 10 個 callback address canonical 的獨立契約審查

**結論：這十個地址已有真實 code storage，可在新的明示 address-only 層綁成 section-relative GLOBAL NOTYPE/size0。ABI、resident 調用方式與生命週期未知，並不使已確認的指標常量本身缺少 provider。**

這不是十個 callback 行為已驗證，也不是新增十項功能。它將已捕獲的原始指令正確列為地址來源；來源 coverage 仍是 76420B。完整韌體、resident、硬體與可刷寫狀態仍未閉合。

## 實際基線與引用

使用 `exports/v4160-residual-entry-stage.json` 指定的 actual ELF，receipt SHA-256 `69f33a420171620676b9beb9e01bcb68800a998764d820767330f11e2f64f074`。自行解析兩語言實物：660 allocations、8280 RELA、23 named UND，C/C++ object bytes 相同。固定原始 ID2966 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

下列每個 canonical 都只有 **一筆 type23 `R_RISCV_PCREL_HI20`、addend0** 的直接符號引用，另有指向其 own HI 的 type24 LOW。十者沒有 canonical direct CALL/JAL、R32 data relocation、非零 addend，或 STT_FUNC/C prototype 要求。原始 AUIPC/ADDI 與 actual ELF HI/LOW 均逐點核合，得到的 32-bit 值精確等於原 entry address。

| canonical 尾碼 | HI / own LOW | 現有 code section 的起點＋offset | 原始值的下一個使用者 |
|---|---|---|---|
| `901a` | `909A / 909E` | `901A + 0` | a0 → `90A2` 間接呼叫，nominal slot `40080` |
| `b0d0` | `B128 / B12C` | `B0D0 + 0` | a0 → `B130`，nominal `40080` |
| `11442` | `12632 / 12636` | `11356 + 236` | a0 → `1263A`，nominal `40080` |
| `119c8` | `12546 / 1254A` | `119C8 + 0` | a0 → `1254E`，nominal `40080` |
| `17476` | `1760C / 17610` | `173EE + 136` | a0 → `17614`，nominal `40080` |
| `174ee` | `17644 / 17648` | `173EE + 256` | `1764C` 保存到 SP+16，record base SP → `1765A`，nominal `401C4` |
| `1979a` | `19A76 / 19A7A` | `19764 + 54` | `19A7E` 保存到 SP+72；相對下述 record base 為 +56 |
| `197be` | `19A80 / 19A84` | `197BE + 0` | `19A88` 保存到 SP+76；record +60 |
| `197f0` | `19A92 / 19A96` | `197BE + 50` | `19A9E` 保存到 SP+60；record +44 |
| `1995c` | `19B26 / 19B2A` | `197BE + 414` | a0 → `19B2E`，nominal `40080` |

每項都有同 entry/offset 的既有 GLOBAL NOTYPE0 私有 anchor。十個 entry 分布在七個已捕獲 code sections 中，全部是已驗原始 instruction starts。`report.json` 記錄完整 ELF section 名、source offset、entry raw bytes、原始 HI/LOW、raw RELA file offset/12B record、symbol metadata 與後續 consumer PC。

`1979A/197BE/197F0` 所在的原始設定流程先做 `19AB4 → 18F56`；這個 helper 只將記憶體讀出的六個 bytes 寫到傳入目的區並返回，**不是 resident forwarder**。其後 `19AEA` 才將 SP+16 放入 a0，`19AEC` 透過從 nominal `400A4` slot 載入的值呼叫。+56/+60/+44 是原指令直接可證的 record-relative pointer store offsets，不需套用候選 SDK prototype；record 完整讀域、copy/retain 行為與 lifetime 仍未知。工具及報告不讀取或輸出實體 UID 值。

nominal slot 表示原指令所用的常數與預期 saved-base-register 情境，不是已驗安裝的 resident 函式身分。沒有觀察任何 callback 被實際呼叫。

## 為何舊模型保留 UND

舊 conditional-runtime admission contract 明示 callback canonical 維持 UND；舊 `verify-residual-entry-extension.py:84` 要求所有原 23 項仍 UND，並以數字 witness 填入原地址。這是當時用來避免將條件 code capture 誤稱 ABI/provider 閉合的保守模型政策。

此政策及舊 seal 不應回頭修改，也不是原 artifact test failure。但目前證據已能把兩類契約分開：

- **地址來源**：原始數值已由 source HI/LOW 確認，對應指令已保存於真 executable section，並有精確 entry offset；可提供 NOTYPE address identity。
- **行為及平台**：resident 是否／如何調用、C ABI、callback 的 saved-register 前提、lifetime、別名與 IRQ ordering、實體安裝仍未知，繼續以獨立欄位保留。

對本次十個僅取地址的引用，沒有技術證據要求等 ABI 全部已知才允許 section-relative NOTYPE 定義。反之，僅把任意缺失 body 的數值設成 ABS 仍是假的 provider；這裡之所以可綁定，是因為每個 entry 都有真原始 bytes、真 section、真 offset 及獨立 source reference。

## 對父工作 actual section-label probe 的核對

只讀審查父工作 `section-binding-probe/b7d9e2da60a1460aba8460f525f64b05/probe.json` 與實際 `SECTION-LABEL-PROBE-ONLY.o`，沒有執行 probe、compiler 或 linker。

實際輸出為 ELF32/ET_REL/EM_RISCV，SHA-256 `9952f90244819aa224ccbfd2b3de951b62507d4e6557e7eb75be65fe9cab457f`。十個 canonical 精確成為原 section/offset 的 GLOBAL NOTYPE0/default visibility，沒有 ABS/FUNC 或新增 storage。獨立重算結果：

- 660 個已配置 sections 的 bytes/type/flags/size/alignment/address 全部相同。
- 只排除十筆預期 canonical 變更後，完整 symbol 多重集（含 locals、SECTION、raw st_other）與其他 raw RELA symbol roles 多重集完全相同。
- 全 8280 筆 normalized semantic RELA 多重集完全相同；1116 個 HI、1114 個 LOW 的 own-HI 條件仍有效。
- named UND 精確為原 23 項減去這十項，得到 13；不是只湊數量。所有既有私有 anchors 保留。

這是一次父工作實際 partial-link probe；原 C/C++ 輸入物件已 byte-equal，但不冒稱本審查另外做了兩語言 fresh link。後續正式 address-only stage 仍需先重播完整舊 baseline gate，再核新明示十項變更、兩語言 final artifacts、original-VA numeric witness 與舊 read-domain/anchor/fixed-table 契約。沒有產生 firmware BIN。

## 可供新 gate 使用的機器契約

`bindings.json` 的 `bindings` 是十項明確清單，含 `canonical/originalVA/section/offset/elf_type/size/bind/other/reference_site/low/entry_source_evidence`，以及 source 後續 consumer。預期新增 allocations/bytes/RELA 都為 0；剩餘 UND 的完整集合亦列出。

只能在新的明示層接受這些 intentional definitions，不能把舊 frozen gate 改成寬鬆規則，也不能按「地址落在任何 section」自動綁定所有 canonical。禁止把 size0 擴成未證函式 extent，或把同址私有 anchor 的存在當成 ABI 證明。地址綁定成功與 runtime readiness 必須分欄呈現。

## 唯讀重播

從原 W 工作目錄：

```powershell
python -B apk-analysis/tsl9-v4160-contract-audit-2026-10-21/callback-obligations/check-callbacks.py --check
```

只讀已保存原檔、兩語言 actual ELF/witness、父工作的 probe 實物及本 scope 有界 r2 快照，重算 `report.json` 與 `bindings.json` 並要求 byte-exact；不編譯、不連結、不執行原始或重建 RV32。沒有修改 ROOT、D 或舊 sealed 證據。
