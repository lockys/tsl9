# 原位完整映像保真：獨立實物審查

正式收據是 `experiments/tsl9-v4160-startup/build/image-fidelity-999d8125159a4d80bd6df9153f267002/verification.json`，SHA256 `2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd`。`review.json` 的 PASS 僅代表本輪 source/ELF/flat-file 保真檢查通過，沒有提供 resident、硬體、啟動、IRQ 或 OTA 驗證。

實際 C/C++ unit、merged object、numeric witness及 flat fixture 分別 byte-equal。新整合691個非空 ALLOC sections＝690個 file-backed PROGBITS及1個35160B NOBITS RAM。全部舊681個 allocation 的 metadata/bytes、所有舊 symbol occurrences（含 LOCAL/SECTION、bind/type/other）、8280筆原始 RELA site/type/S-role/signed addend及 normalized target 多重集均保留；HI/own LOW 再核相同。allocated globals由894→904、allocated locals由4657→4677，均由實際 SYMTAB 計算。

新unit僅有10個 private OBJECT，共95B，flags2/align1，0RELA、0UND。`.riscv.attributes` 的特定 local marker→ABS metadata 映射逐角色核對；不是按 `$d` 名稱略過 local symbols。最終 witness 的省略也只對精確的新10個無引用 SECTION與1個 comment marker處理，舊 symbols 沒有被省略。

完整 `[8000,1AC00)` 每個 byte 都有真正 section source storage，沒有 gap/overlap。所有非零 filesz 的 PT_LOAD 完整落在此範圍，PADDR/LMA=VMA，LOAD bytes逐一等於sections及原始檔。NOBITS/非ALLOC metadata/reference ROM均未輸出。`NOT-FLASH-VALIDATED-original-layout.bin` 為76800B，SHA256：

```text
0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667
```

merged object SHA為 `646dbe43772be3858223dd6ec7f022c0252deba5879f3d3ab98da2940c9edb97`，numeric witness SHA為 `66fbf4cf1d9731f5fcd4f71c66ec1c67fc4fd2487f710125ed6488cbde2e8420`。

## 95B的成因與選取規則

舊681 stage 的10個未表示區間，在 `preflight.json` 逐項保存原始 SHA、非零byte數、LOAD覆蓋及差異。header52B及19CA6的2B不在 file-backed LOAD；81CA的20B與18630的8B雖落在LOAD中，當時的 bytes 與原 source不符。其他部分 source為零，仍不能把偶然相同的 linker fill視為已捕獲來源。

兩個自製、資料用途的 tiny ELF曾實際交給 NDK LLVM18.0.2 objcopy，均輸出11B，從未執行其中 bytes。它們證明：

- `-O binary`排除 NOBITS與非ALLOC metadata，但即使沒有 `--gap-fill` 仍會替section間 holes補0。
- 有 program headers時，binary間距會採LMA/PADDR；另一fixture刻意令VMA間距16、LMA間距8，輸出採後者。

因此本輪先要求完整 section-backed source union與正確LMA，再驗最後hash。不是只看檔案長度或「沒有使用gap-fill」就判定保真。新95B被明示為opaque source carriers；私有OBJECT extent是本工程容器，不是恢復原function、padding分類或原C object boundary。

正常 objcopy 的log只保存 stdout/stderr，成功時為空；沒有argv trace。本審查以收據hash綁定的verifier命令、tiny ELF工具實測、實際完整output與獨立ELF/layout檢查作證，沒有宣稱log記錄argv，也沒有重跑producer、完整objcopy或RV32。

## 拒絕證據與仍缺契約

父收據的24個實際負例檔（每語言8 ELF＋4 flat）已重新讀取hash，通過本獨立gate時全部被拒。另有4個自製 actual-byte fixtures，保存在本scope `scratch/`，每個只修改明列欄位：

| 反例 | 獨立拒絕條件 |
|---|---|
| actual witness 的 PADDR加1000 | LMA/PADDR必須等於原VMA |
| actual witness 的第一file-backed LOAD移到40000 | 不允許原runtime範圍外的ROM LOAD |
| actual merged private OBJECT的st_info17→18 | 真RO storage只能保持private OBJECT，不得變FUNC |
| actual witness的rom_entry ABS值40000→40004 | numeric witness只允許精確原40000義務 |

`review.json` 記錄所有原/突變hash、原始field/file offset及拒絕原因。這些都是host metadata/bytes檢查，不是執行變造韌體。

嚴格final link的真實log仍只報未定義 `__tsl9v4160_rom_entry`，且沒有strict ELF。numeric witness僅以該40000地址作絕對數值解算，不能當作resident provider。十項callback與十二項data runtime契約未閉合；retained source外仍有1144B的已知局部潛在讀域未提供。完整檔案byte重現不證明功能修改、原C來源完整恢復、實體平台相容或可燒寫。

本輪沒有ROOT/D或舊seal寫入，沒有網路、target execution、ISA模擬、硬體或刷寫。父 `IMAGE-FIDELITY.md` 的保真/未驗證界線已閱，內容與本審查吻合；該父文件由父交付另行保護，不是本scope的mutable replay前提。

## 唯讀重播

原workspace cwd：

```powershell
python -B apk-analysis/tsl9-v4160-image-fidelity-2026-10-21/image-review/audit-image.py --check
```

此入口只讀現存source、ELF、fixtures與sealed proofs，逐byte重算 `review.json`；不編譯、不呼叫objcopy、不寫scratch、不執行RV32。tiny ELF預檢亦可用同目錄 `preflight.py --check` 單獨唯讀重播。`final-audit.json` 列本scope所有成員hash及size。
