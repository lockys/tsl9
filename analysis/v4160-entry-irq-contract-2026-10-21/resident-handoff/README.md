# 歷史 V1.31 resident 的條件式 handoff 事實

本 scope 重新解析已保存的歷史 Intel HEX，並核對其 **V1.31 原始 operands**。沒有使用 V1.40 的入口、copy 或 zero 常數替代。輸入是官方 fixed commit `ec059e0b18046b111ee850e44f105fcd095e775c` 的參考檔；不是已從 TSL9 實體讀回、確認相同的 resident。

`contract.json` 是可用於後續可讀 C/C++ backend 的有限事實契約；`source-map.json` 保存每個請求區間、實際 carrier/file offset、SHA256、缺洞，以及原始來源 provenance。原 instructions 的7個 JSON views 與兩輸出由唯讀 checker 重核。沒有執行、逐步解譯或模擬 RV32，也沒有生成 RAM/resident provider 或 BIN。

## 實際入口與 RAM 寫入

`40000` 的原始 `6fd0f267` 是 JAL x0，跳到 `6DE7E`。歷史 bootstrap 的68B、initializer 的114B，以及會複製到 RAM 的48B helpers，共66個指令、230B，由本輪原 bytes 重新分割核對。

AUIPC/ADDI 得到 GP=`20004000`、SP=`20010000`。bootstrap 把 `[40280,402B0)` 的48B seed 複製到 `[20000010,20000040)`。這個 seed loop 的 end 是 **exclusive**；正常固定參數下共12個 word。`6DEA6` 的另一條原分支可直接到 MRET，略過 initializer；固定正常 start/end 使該分支不成立，不能把分支本身刪掉。

Initializer `6DE0C` 的三個明確 SW 結果如下；它們的欄位角色和外部 ABI 沒有僅憑數值命名：

| 寫入地址 | 原始值 | 寫入 PC | 若第一段 copy 正常完成，該值對應的 source 地址 |
|---|---|---|---|
| 20000000 | 200007D0 | 6DE1C | 40A40 |
| 20000004 | 2000251C | 6DE26 | 4278C |
| 20000008 | 20002E34 | 6DE3C | 430A4 |

三段後續操作必須保持不同的迴圈邊界：

| 操作 | Source／值 | Destination，end exclusive | 原 last-word inclusive | 真正 bytes |
|---|---|---|---|---:|
| 第一 copy | 402B0 | `[20000040,20002E74)` | 20002E70 | 11828 |
| 第二 copy | 6EAA4 | `[20002E70,20002EFC)` | 20002EF8 | 140 |
| Zero | word zero | `[20002EF8,20003618)` | 20003614 | 1824 |

Initializer 的兩個 call 經 raw AUIPC/JALR 都得到 `20000010`，映射 seed 的 `[40280,40292)` copy helper。它在每次存取前以 **BGEU a2,a1** 判斷 `destination <= last`，包含最後一個 word。最後 tail JALR 得到 `20000022`，對應 `[40292,402B0)` zero helper；其 **BGEU a4,a5** 同樣包含最後一個 word。不能依一般 C memcpy/memset 的習慣改成 exclusive。

第一、第二 copy 重疊 `[20002E70,20002E74)`；第二 copy 與 zero 重疊 `[20002EF8,20002EFC)`。正常 source 流會按此順序覆寫。這不是不小心重配的 native allocation。

**真正缺少的來源條件：** 第二 copy 會要求 `[6EAA4,6EB30)`，但歷史 HEX 只保存前136B，最後 `[6EB2C,6EB30)` 四個 bytes 不存在於 carrier。這個最後 LW 的目的 word 隨後被 zero 覆蓋，只能說正常完成時最終為零。先前 LW 仍可能讀到未知值或發生 fault；不能補0/FF、略過讀取，或用後續 zero 宣稱來源完整。

## Stack、MEPC 與 APP 對照

`6DEBA` 呼叫 initializer，正常 link value 是 `6DEBE`。Initializer 在 `6DE0C` 減 SP16，`6DE12` 將 RA 存到 **2000FFFC**；`6DE72` 必須 freshly load 同一個 word，再在 `6DE74` 加回 SP16。最後 tail-call zero helper 用 RA 返回，才會到 `6DEBE` 的原始 `73002030` **MRET**。這不是普通 RET。

因此可讀 model 應保留 save/load 數值地址、順序、unknown/HALT/TRANSFER 或相等的 backend 邊界。若外部 writer/IRQ 修改該 stack word，不能直接假設 RA 仍為6DEBE。自己的 low-RAM 寫區不碰這個 stack word，只排除本地明確寫區的直接衝突，沒有排除 physical alias、IRQ或 fault。

在這230B的完整 bounded bootstrap/initializer/helpers 中，沒有任何 explicit CSR read/write，包括 **沒有 MEPC 或 MTVEC 寫入**；只有最終 MRET。這是 bounded source 事實，**不是**全域 MEPC 不變、沒有中斷，或 MRET 的 vendor privilege/CSR 效果已驗證。

原 ID2966 APP reset 的實際 operands 給出相同 GP/SP，初始化 `[20004000,20004080)`，zero `[20004080,2000C958)`。現在681-allocation actual ELF 中的真 NOBITS carrier 是 `[20004000,2000C958)`，35160B；SP 是數值地址，沒有額外 stack storage 證明。

APP 原始 CSR 操作為：`186FA` WRITE BC0=31、`18700` WRITE804=3、`1870C` SET MSTATUS mask1888、`1871C` WRITE MTVEC=803B。Clock call 返回後，`1872C` 明確 WRITE MEPC=9008，`18730` 跳40000。原9008的 C/IRQ ABI與完整硬體上下文不能由這些數字單獨推得。

在正常 aligned/mapped 記憶體、成功存取、預期 ISA/privilege 語義、沒有 intervening trap/IRQ/alias mutation、fresh RA 正常返回等條件下，歷史 candidate 的 bounded code 沒有覆寫 APP 設定的 MEPC，最終 MRET 可交還該值。不可把這句縮成「resident 一定回9008」。

歷史 candidate 的 local low-RAM write union 是 `[20000000,2000000C)` 與 `[20000010,20003618)`；`[2000000C,20000010)` 沒有被這條路徑寫入。這些區間不與 APP globals carrier 重疊。但 **2000FFFC 在已建立 NOBITS 之外**，所以相同 GP/SP不證明 stack/RAM容量、安全保留區或 IRQ frame 合約相容。

額外的原 APP consumer 是 `18742` 從20000004載入 pointer，`18744` JALR，接著 `18746` MRET。上述 V1.31 初始 word 會使該 pointer 為2000251C，對應 first-copy source4278C；這支持後續原 frame-contract 的條件式對照，沒有證明實際 resident、frame producer或回呼 ABI。

## 可實作的事實與停止條件

後續 backend 可直接採用這份來源綁定的 copy/zero 範圍、live stack transactions、raw CSR handoff界線及失敗/未知條件；不需要先虛構 resident provider。最後缺少4B來源、實體 RAM/alias、interrupt entry frame、MSTATUS/vendor CSR、真實 installed resident identity等仍須明列為外部條件。

本輪 current681 的兩語言 object/witness hash核對一致，8280 RELA保留，`__tsl9v4160_rom_entry` 仍是真正 GLOBAL NOTYPE UND，numeric witness 的40000不是實體 provider。沒有修改 ROOT/D、舊 seals，沒有讓 strict link、IRQ、硬體或 OTA readiness 變成通過。

唯讀重算（原 workspace cwd）：

```powershell
python -B apk-analysis/tsl9-v4160-entry-irq-contract-2026-10-21/resident-handoff/inspect-handoff.py --check
```

此命令只解析固定本機 HEX、source、ELF 與 JSON，逐 byte 比較兩個報告，不呼叫 disassembler、compiler、linker、target 或網路。成員與外部來源 hash 見 `final-audit.json` / `source-map.json`。
