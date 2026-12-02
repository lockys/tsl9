# R64：初始化／provider 契約與原 clock leaf

最具體的初始化缺口是 **copy source／pointer-provider obligation map**。目前沒有最終 linker bindings 或已證的初始化內容／provider；reset覆蓋某個pointer槽，不能把它升格為有效值或callability。另一方面，新批准的原 `1849E..18588` 核對確認可直接縮小啟動差異：它是**無callee、但有16B frame**的93指令函式；並非零stack。

本包分兩條獨立證據線：

- [memory-evidence.json](memory-evidence.json)：只讀retained R51／R57／R58／R60 metadata，以及實際R63產品C/H/verifiers，**不讀新的raw／canonical或initialized payload**。[audit_memory.py](audit_memory.py) 可重現對表，不重跑舊producer。
- [leaf-evidence.json](leaf-evidence.json)：父方另行明確批准的唯一新original code範圍 `1849E..18588`，234B；一次限定fresh r2＋raw／canonical／獨立immediate decoder核對。[audit_leaf.py](audit_leaf.py) 不讀任何新callee或資料內容。整體Runtime hash僅用於身分核對。

沒有編譯、執行／模擬原始或重建target、網路／硬體操作，也沒有修改產品／父stage／舊seal／Git／設定／memory。本包沒有產生ET_EXEC或BIN。

## Retained reset的精確數值

下列為原映像的數值契約，不是新版配置、實體RAM容量或provider證明。R51 retained source SHA256=`dc765ce67aea5227bc856366f4a36e57df7022505600972ed758c999c056d885`。

| 欄位 | Runtime | BOOT |
|---|---|---|
| 原reset範圍 | `183FE..18492`，148B／40指令 | `2BD8..2C6C`，148B／40指令 |
| GP／SP | `20004000`／`20010000` | 同左 |
| `.data` copy source | `1A7E0..1A868` | `3E90..3EF8` |
| copy destination | `[20004000,20004088)`，136B／34words | `[20004000,20004068)`，104B／26words |
| BSS zero destination | `[20004088,2000C950)`，35016B／8754words | `[20004068,200099A0)`，22840B／5710words |
| vector／mtvec | `8038`／`803B` | `1038`／`103B` |
| clock call | `1849E` | `2C78` |
| mepc／entry | `8FE6` | `1A52` |
| ROM handoff | `JAL x0→40000` | 同左 |
| BSS-end至SP的數值gap | `36B0`＝14000B | `6660`＝26208B |

原loop先做unsigned start/end比較；符合時才以LW／SW word、pointer+4拷貝或SW zero，再unsigned回跳。以上word次數只對原對齊範圍成立，不是任何外部RAM狀態的動態驗證。GP／SP建立在第一個C call之前；之後 CSR順序為 `BC0=31`、`804=3`、`mstatus OR1888`、`mtvec=vector|3`、clock call、mepc、ROM40000尾交付。ROM如何接手、是否建立低RAM provider、何時MRET仍未證。數值gap不是完整stack capacity；BOOT與Runtime不可互換linker configuration。

目前產品 `target_reset.c` 仍將GP／SP明寫上述數值，data／BSS／ROM由外部linker symbols提供；vector與entry雖已有defined C objects，最終位置仍未驗證。verifier要求ET_REL沒有allocated writable sections，不能據此聲稱 `.data`／BSS 已配置完成。

## 哪些 UND 涉及初始化，哪些不會因此閉合

本輪沒有重新解析ELF或重跑producer；以下是**目前已交付 verifier 的222個精確UND契約**，與retained numeric origins交叉核對，不冒稱fresh native測試：

| 類型 | 個數 | copy／zero能說明的事 |
|---|---:|---|
| 原BSS中的numeric point identity | 34 | 原reset正常完成時，已知point／已觀察固定window可能為zero。extent、配置、後續writer、ownership、pointer效力仍不成立，不能自動消除UND |
| opaque RO numeric point | 21 | 不在reset RAM destinations；仍需明確RO／payload／provider契約，內容未讀 |
| linker contract | 6 | 五個data／BSS邊界可由最終layout提出，但必須驗GP／對齊／來源範圍與內容provenance；ROM40000仍需physical handoff證據 |
| opaque address carrier | 6 | 不因copy／zero而滿足角色、ABI或callability |
| 未重建code reference | 155 | 本輪不讀其body；copy／zero無法取代程式實作或provider |

34個BSS point包括新增heap `2000418C`；這不證明raw `7000`的單位、extent或allocation。C790仍沿用既有config identity，不新增重複storage。C91C的raw ROM52 operand仍不是已證52B寫入span。21個RO中包含既有protected payload references與version reference，僅使用numeric metadata，沒有讀內容或其單獨hash。

最重要的pointer槽甚至不一定有UND名稱：

- **GP+84／88／92**＝`20004054/58/5C`：Runtime copy source分別為 `1A834/38/3C`，BOOT為 `3EE4/E8/EC`。這證明來源地址可計算，**沒有讀取或知道這些word的值**，也沒證指向範圍／ABI。不可用零替代opaque `.data`，也不可把BOOT payload套到Runtime。
- **GP+112**＝`20004070`：Runtime屬copy，BOOT卻屬zero。`20004068..20004088`整段有同類差異，是具體layout反例。
- **GP+384**＝`20004180`：兩個原BSS都覆蓋此4B槽；reset期的zero不產生可呼叫provider。retained R58證明原HAL `1973A` 從RAM8讀word、`19740`寫GP384；**RAM8本身的建立者／值仍未知**。
- **RAM0／RAM4／RAM8**＝`20000000/04/08`：全在兩種原copy／zero之外。ROM40000或外部initializer仍可能供應，這不是陰性搜尋可以排除的事。

copy／zero描述reset階段的條件效果，不能證明ROM／IRQ或後續callee沒有改寫。current C witness API的 `pointer_provider_required` 只在輸入明確標成pointer-load時成立；某個舊row只標read時，false不等於已證它不是pointer。

## 最有用的下一個host checker

可安全擴充目前 `runtime_memory_layout.c/.h`，保留舊API／range semantics，再加metadata-only **initialization-source map＋provider obligation registry**。對 `address/bytes/use` 回報：copy時的 `data_load+(address-data_start)`與長度，或zero／outside／cross／wrap／address-only；另列provider required或role未知。**永不由coverage設provider_ready**，不讀payload、不產linker symbols、不配置RAM。

新mapper不能只沿用既有RAM-shape validation：還需驗 `data_load+offset+bytes` 的uint32 wrap、word alignment及可選carrier extent。現有 `rml_observe_witness` 的任務是訪問分類，因此未替這些新source要求背書。保留既有保守endpoint契約：`[UINT32_MAX,2^32)`仍屬wrap。

JSON中14個明確metadata邊界case涵蓋GP84／88／92、BOOT4068 zero vs Runtime copy、GP112差異、Runtime最後copy word／首zero word、GP384 zero但provider未滿足、RAM8 outside、最後BSS word／one-past、copy-zero cross、uint32 wrap與C91C address-only。這些是source-backed預期，不是本輪C/C++執行結果。父方實作時再加入 mutated `data_load` wrap／misalignment、空區間及critical-slot role未標pointer的反例；不要更動舊frozen witness的歷史語義。

## 新批准的原 SystemInit：無call，**有16B frame**

原 `1849E..18588` 為234B／93指令，fresh r2、raw、canonical逐項一致；完整CFG93節點全部可達、8個control edges、沒有任何call或PC pair。**最初父訊息「無SP」描述不符原碼，已在封存前回報更正**：`184A8 SP-=16`，`18580 SP+=16`，`18582 RET`；RET後 `18584/18586` 是可達failure tail。第一個MMIO讀 `184A2` 甚至早於SP配置，順序不可任意移動。

兩個stack words為SP+8的counter與SP+12的mask／decision；`184E4/184E6`先清零。33個W32 MMIO sites的原序完整列在JSON，只有 `40021000/+4/+8`；沒有讀取MMIO實值或推定MCU型號。`1852A/18532`與`18534/18536`兩組fresh讀／同值寫回也必須保留，不能當一般記憶體no-op刪除。

第一個poll在 `184F6` fresh讀word0、mask `20000`寫SP12，**counter先加1**再判ready／4096上限；假設私有frame未被外部修改，最多4096次，ready也至少做一次。poll結束後 `1850C/18510`重新讀word0，以fresh bit17決定後續，不能重用最後poll的mask。其後 `1855A/18560` 等bit25非零，`18578/1857C` 等word4&12等於8，兩者皆無界；4096不是整個初始化的timeout，更不是物理毫秒。

正常返回且frame未遭外部改寫時，a2=`20000`、a3=`40021000`；fresh bit17為0的路徑a4/a5=`0/1`，成功通過後續wait的路徑為`8/8`。a0/a1/a6/a7、RA、GP、s0..s11、t0..t6不改，SP回入口值。這些是原寄存器效果；不證實體clock結果、等待必定終止或硬體ABI。

目前live `startup_clock.c` 還是48B naked shim→private C core路徑，會增加原函式沒有的call stack／控制流程；可由父方新234B exact-body component取代平台入口，同時保留舊host模型／fixtures。應要求平台恰一個 `sc_native_init` 定義、原16B frame與所有nonrelocated bytes／edges／MMIO序，並保留原reset／IRQ／vector body與RO identity；本輪沒有編譯或檢查父方新source，不能把這項建議當已交付結果。

## 身分與封存

本輪仍只核R63 live：355files／243inputs，manifest SHA256=`fcde35f804b3a316c60d85ab603d00b494c04c8f2d8d87d51f2446ab87e24e68`；使用的8個current C/H/verifier逐檔比對manifest。本包7個非build檔案的精確hash與輸入來源由 [final-audit.json](final-audit.json) 一次回讀封存；之後停止修改。新leaf原始碼read scope與retained-only memory線分開記錄，不把reset覆蓋或source recognizer視為原硬體可燒錄證明。
