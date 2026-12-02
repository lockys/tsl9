# R22：免打擾功能的離線反組譯

分析對象固定為先前從伺服器取得的 76,800-byte runtime BIN，載入基址 `0x8000`，SHA-256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`。先前下載紀錄對應 V4.1.00；這不是使用者目前 V4.1.60 裝置的 Flash dump。本文所有位址均指此固定檔案，不能直接套用其他版本。

本輪交付原始位元組對照的 ASM、依賴圖、狀態寫入來源、間接跳轉證據和獨立審查。**C/C++ 程式仍是 R19：免打擾原生函式尚未移植成可執行實作。** 完成反組譯與完成重建、燒錄或實機驗證是不同結果。需求判定保存在 [goal-audit.json](goal-audit.json)。

## 入口、啟用與工作排程

APK 中對應硬體類別的「免打擾／AP 輔助狀態」操作，經一般 BLE 指令 A1 進入原生 `17048`；A0 回報的 bit0 反映啟用狀態。不同硬體類別也可能以同一指令呈現其他名稱，不能只依「TSL9」裝置名稱認定硬體類別。APK 與核心入口的固定證據保存在前一輪交付 [R21](../round21/README.md) 及其引用的 R20。

已確認的核心路徑：

- `17048` 先做 `81AA` 准入，再寫入 gp+364 的低位元組及呼叫 `9770` 回饋；函式分支判斷仍使用完整參數。不能把所有非零 32-bit 參數都簡化為相同狀態。
- `16F4A` 讀取設定與啟用狀態，經外部 ROM 函式字請求計時。原碼中的事件1換算為乘1000除625，事件4使用原始值80；這不證明實際毫秒數。
- `170E2` 依事件位元優先處理事件1、2、4。事件1經 `16F4A` 後進入 `A212`；事件2受 cfg4 bit4 與 `AB12` 影響；事件4經 `13B5C(0)`。
- 停用路徑取消事件2／1並安排清理 `13B5C`、`1049A`。**它不會在此函式一次清空 BF0C、所有計數器或事件4。**
- `17176` 註冊工作回呼 `170E2`；cfg6 bit0 的開機恢復仍走相同准入條件。重設時的 BSS 清零範圍有獨立啟動碼證據，不能假定任意時間的 RAM 都是初始值。

## 狀態如何走到 CAN 資料

`A212` 的模式1進入 `A128`；其他模式以 BFB4 狀態與 `1049A` 清理路徑處理。模式1有兩條重要資料流：

1. `A128` 依 gp+180、`AB12` 與計數器條件，經 `B574/B57E` 寫入 BF0C 待處理值。接收側先以 `B5BA` 觀察原始記錄，再由 `BC1A` 修改記錄；`C1A4` 清除待處理值，`C154` 可再觸發 `A128(0)`。程式位址 BFB2 與 RAM BF0C 是不同概念。
2. `A128` 的優先分支可呼叫 `CEBA(3,1,0)` 寫入 BF34 四位元組記錄。本輪補齊模式1 CAN **0x229** 的 `CD1E/CD3A`：`CD3A` 處理啟用、階段與計數，修改記錄資料，依新低4-bit 計數與 **raw BF35** 查 `19D10` 表，再送交 `12864`。查表索引沒有先將 BF35 限制為3-bit；3-bit 遮罩只用於另一個 frame 欄位。

[table-proof.json](closure-pass7/table-proof.json) 核對五個直接 `CEBA` 來源 A148、AB90、D3D0、E074、E572，以及 CF26 的三個 32-bit 狀態常數。已辨識的本地寫入使啟用中的 BF35 值落在1..5，並保存表0..5共96 bytes。這是本地來源的參數範圍，沒有把任意外部 RAM 改寫也當作受約束。

各模式的實際相關接收支路保留在 R21 ASM 與本輪補充證據：

| 模式 | 相關輸入／回呼 | 用途界線 |
|---|---|---|
| 1 | 0x3C2、0x370；0x229 | BF0C 與 BF34 的消費路徑 |
| 1 | 0x678 → FE0C/FE58 | 校驗與 gp+354 准入狀態來源；匹配累計至第五次，不宣稱必須連續 |
| 1 | 0x257 → 1013A | gp+80 速度原始值、gp+82 狀態與事件來源 |
| 1 | 0x334 → 10564 | BFB0 共用准入旗標；同一分流中的其他功能另列排除證據 |
| 2／3 | 0x21C | 相關待處理狀態的消費支路 |
| 4 | 0x189、0x68C | 相關狀態與記錄支路 |
| 5 | 0x3A1、0x3EA、0x37A | 消費、鎖存與存活觀察；0x37A 未被遺漏 |
| 6 | 0x498；回呼104AE | 存活觀察與範本回呼；無實機週期保證 |

`12864` 的資料交付受 `8214` 等條件影響；不同通道接原生 CAN `189F8` 或 SPI `168F0`。本輪將傳輸與接收的相關直接 CFG 補齊到 ROM／MMIO 邊界。TX 請求、狀態位與記錄清除都不能當作 CAN ACK 或車輛實際動作的證明。

## 事件、設定與自動切換

[events](events/README.md) 包含完整 E0AA、1651A、15378、1775E 及表格／葉節點證據。E0AA 的階段與事件表會影響免打擾切換；事件87、count2 等只是必要條件的一部分，完整內層條件保留在 ASM，沒有省略為單一開關規則。

`1651A` 使用即時設定指標 gp+96 的127組 event/action byte pairs；每個匹配項均派送到 `15378`，不是第一個匹配就停止。gp+100／104 各有35筆7-byte 記錄，匹配後交給 `1775E`。設定是可變狀態，不能將目前表格內容假定為固定常數。

`15378` 的相對表有253個葉節點；本輪核對94個不同的本地 handler 目標並收集其直接依賴。cfg4 bit3、gp+357 與 action255 會改變准入／重設行為；`152D2` 寫入 gp+357，`152DA` 修改設定，必須連同下一次派送理解。

[config-report](config-report/README.md) 提供 A3／AB／B9 設定更新、E096→DF44 重設、預設值、記錄儲存與 B0 getter/packing 的證據。一般 BLE 共用 dispatcher 的憑證建構指令兩處已遮蔽，僅保留位址、長度與原始片段雜湊；沒有在新交付暴露值或使用它連線。

RF 回呼不是未知本地目標：兩個已辨識的 `1730E` 呼叫者都傳入 `1743A`；17372 保存到 C7A0，171F4 載入、17206 清除、1720C 呼叫。ROM 註冊路徑與實際執行回呼仍有清楚界線。

## 本輪補齊的來源與邊界

[consumer-deps](consumer-deps/README.md) 補上 B4EE／B532、EB32、D3E4、FD20、排程與取消目標等。其餘證據分批保存，批次編號是證據整理順序，不是韌體功能名稱：

| 證據目錄 | 主要新增內容 |
|---|---|
| [action-closure ASM](action-closure/DISASSEMBLY.asm.txt) | 設定動作葉節點、DF44 setter、回呼、六分支表與間接跳轉來源 |
| [pass2 ASM](closure-pass2/DISASSEMBLY.asm.txt) | E0AA 所有相鄰事件分支的實際被呼叫函式；准入／CRC與完整傳輸 CFG |
| [pass3 ASM](closure-pass3/DISASSEMBLY.asm.txt) | 9AB0、B480、176CC 回呼／取消目標 |
| [pass4 ASM](closure-pass4/DISASSEMBLY.asm.txt) | 接收任務16C6C、初始化16DAC、ROM註冊與SPI接收依賴 |
| [pass5 ASM](closure-pass5/DISASSEMBLY.asm.txt) | 0x678 的 FE0C/FE58、EB8A 校驗及9F26狀態更新 |
| [pass6 ASM](closure-pass6/DISASSEMBLY.asm.txt) | 9B2C、177D0 記錄覆寫與 gp+367..372 交互作用 |
| [pass7 ASM](closure-pass7/DISASSEMBLY.asm.txt) | BF34 消費與19D10查表來源 |
| [pass8 ASM](closure-pass8/DISASSEMBLY.asm.txt) | 1013A速度／狀態更新與823E事件閾值；10240是共用epilogue入口 |
| [pass9 ASM](closure-pass9/DISASSEMBLY.asm.txt) | A5FE、AD16/AD72、CDF4 的相關 getter 狀態寫入及直接依賴 |
| [pass10 ASM](closure-pass10/DISASSEMBLY.asm.txt) | 10564 的 BFB0 准入旗標來源 |

CFG 中共享尾段與非連續區塊以實際 ranges 列出；不能用最小到最大位址的包圍區間宣稱中間全屬同函式，也沒有恢復原始符號的宣稱。

`8518` 為 canonical 線性解碼在8516的 illegal row吞掉的對齊入口；獨立 fresh decode 證明它是 `li t1,15`。此處只採用16942呼叫所固定的長度11、填值0的可達路徑。8590／85A2 一般化分支在這個參數下不可達，沒有假裝恢復完整通用 memset ABI。

## 證據與驗證

- [callgraph.json](callgraph.json)：R21完整區間與 R22 CFG 的聯集、來源、間接跳轉 proof、仍需逐項範圍判定的 legacy RX targets。
- [verification-children.json](verification-children.json)：21項唯讀核驗的整合結果，含重新解碼、表格與回呼證據。保留 [初次檢查](verification-initial.json) 的來源hash舊值失敗記錄；重新綁定只改來源hash，CFG、指令及分支沒有變動。
- [integration-audit.py](integration-audit.py)：本機唯讀重新核對位元組、canonical、重疊一致性、獨立 RISC-V immediate branch解碼、ASM與87個未變動模型來源。
- [獨立審查](independent-review/audit.md)：先固定問題／預期證據，再核對實際候選；額外搜尋相關狀態的所有可辨識寫入來源與 selector，沒有僅以綠燈或函式數量認定完成。
- 本輪沒有重跑 C/C++ 行為測試，因為程式來源未修改；靜態核驗結果不是行為測試或實機測試。

## 尚無法由此 BIN 確認

ROM函式字的實作、實際排程時間與回呼執行、任意外部RAM／DMA改寫、CAN ACK、車輛實際反應，以及完整硬體BOM均未確認。Flash儲存路徑有「初始化112 bytes但要求寫256 bytes」的本地證據，剩餘144 bytes不能宣稱已知或安全。

本輪沒有執行／模擬原始韌體、連接BLE／CAN、操作硬體、燒錄或呼叫第三方API；原始BIN與既有R19程式保留。
