# 原始 Flash 控制鏈的靜態證據

來源是同一份 ID2966 Runtime；`197BE` 的50B條件片段依序直接呼叫
`18E98 → 18EC4 → 18EF2 → 18EB6 → 19764`。
前四個本體已在前階段600配置中保存；`19764` 是本輪必要的新增直接相依。

可確認的原始機器效果：

| 位址 | 原始指令效果 |
| --- | --- |
| `18E98` | 將 `45670123`／`CDEF89AB` 寫入 `40022004` 與 `40022024` |
| `18EB6` | 對 `40022010` read-modify-write，設定bit15 |
| `18EC4` | 將目的位址向下對齊256，設定bit17、寫入`+14` address register、設定bit6並輪詢status bit0 |
| `18EF2` | 設定bit16、等待status bits0/1，按word複製offset0..252，再設定bit21、等待bit0並清除bit16 |

在正常機器上下文及硬體等待迴圈能退出的條件下，copy迴圈是64次word stores，共256B。
`197BE` 保存原a2，將它放入a1供`18EF2`讀來源；最後在`19764`返回後設a0=0。
沒有看到wrapper檢查這些步驟的操作結果，不能把原始返回值解讀成硬體寫入成功。

保存的WCH Flash來源檔中，fast unlock／lock／erase-page／program-page的常數與動作相符
（`wch-ch32v20x_flash.c` 的818／836／850／890行）。這是硬體家族候選的支持證據，
不證實實體TSL9的MCU型號、原ROM版本、Flash幾何或完整OTA調用鏈。
原record／callback ABI與buffer大小前提亦未證明，不提供可呼叫的C函式signature。

`verify-flash-chain.py --check` 唯讀重算source／actual ELF／key bits／direct calls／word-loop欄位。
首次checker把`18F30`當成32-bit ADDI而拒絕；實際是2-byte C.ADDI，已按原始欄位修正。
此處只重播靜態證據，從未執行RV32片段或對硬體寫入。

完整facts、source hashes、原provider身分及未確認項見 `flash-chain.json`。
