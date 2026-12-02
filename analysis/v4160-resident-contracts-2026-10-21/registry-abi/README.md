# Registry 與 resident ABI：兩層可見契約

本輪證明 Runtime 內的 register／table／callback payload 值流，並用已保存 WCH SDK 與 ROM candidate bytes 作具體對照。沒有取得原機 resident pointer word、完整 body 或 ABI；`901A` canonical 仍是真 GLOBAL NOTYPE／size0 UND，不能用同位址已捕獲指令代替它。

權威基線為 ROOT `build/data-anchor-extension-ecb8f64d6d3640f2b8d2d6f6f6ad776e/verification.json`，SHA256 `df90a9590431a62c937231117675a308feac9887a9aebce5825ee9bc76d86c09`。actual C11/C++17 ELF 同 SHA `8fb03b3812de21f08e6f6bf47d3dd504e74c28a5db0f6a8dfb254aa185209cbe`，614 配置／7238 RELA／31 UND。原 ID2966 SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

`review.json` 分成 `actual_original_contract` 與 `SDK_candidate_context`；前者是原 Runtime bits 與 actual ELF，後者不是 target provider。checker 重新核 selected sections 的原 bytes/type/flags/symbol identities、`909A` 真 HI23／own LOW24、唯一 reset→40000 control RELA，以及局部 r2 反組譯。另有三個 raw contract mutant 被拒絕：錯 callback register、把15改16、錯回傳 byte store operand。靜態 mask 公式 fixture 只檢數學關係，不執行原指令。

## 907A 如何傳遞 901A

原 `907A..90B0` 有兩個不同的間接呼叫：

| 原 PC | 可證 register／operand | 尚未證實 |
|---|---|---|
| `9082` load；`9094` C.JALR a5 | nominal slot40048；a0=`2000BE08`、a1=0、a2=180 | 是否真清除這180B；ROM memory effects |
| `9096` load；`909A/909E` 取址；`90A2` C.JALR a5 | nominal slot40080；a0=`901A` canonical | ROM 是否註冊／如何呼叫、clobbers、狀態值與 callback ABI |
| `90A8` SB | 把第二次呼叫返回 a0 的低8bit存到 gp+166，即已知 GP 下的 `200040A6` | 返回值一定是合法 task ID 或一定成功 |

slot 基址由 `907E` LUI s0,40000 建立，但在 `9096` 讀 slot40080 前已跨過未知呼叫9094。因此 nominal 數字可見，s0 被保留仍是未證 ABI 條件。原碼沒有先驗證返回值才 SB。

本地 table 為數值上 `2000BE08`、15 slots、stride12、共180B；callback word在+4、payload word在+8，byte+0參與是否保留的判斷。這是 observed field roles，不是原 C struct 型別。reset 的 `186EE` clear loop 數值範圍 `[20004080,2000C958)` 含該 table，且發生於 clock call／`18730 → 40000` 之前；不能由此保證 resident handoff 後沒有修改，或907A每次呼叫都得到已清空 table。

目前 actual allocations 沒有40080的原 pointer word，也沒有`20000000`低 RAM jump word。reset把控制交給40000；既有8180片段則透過低 RAM word間接轉移。這些讀取和交接不是「Runtime已提供 resident slot table 初始化」。本輪只對列出的 families 取證，沒有聲稱全域不存在間接寫入。

## 901A 的本地呼叫與返回

`901A` 不使用 entry a0 才作判斷，而是掃 a1 的 bit0..14，取第一個設定位元 i。若全無，返回0；例如只有bit15時也返回0。

選中後，`9034/9038` 取 table base，`9040` LW 取得 slot+4 到 a3，非零才呼叫。`9048` LW 把 slot+8的 payload 放入 a0；byte+0為0時，`9050/9054` **先**清除 callback/payload words，再於`9058` C.JALR a3。非零時保留它們。這直接證明 callback 的 a0 值來自已保存 payload；其他 argument registers 不被擅自指定 C 型別。

callback 回傳值在`905A`立刻被LI a0,1覆蓋。`905C..9064`形成 `low16(entry_a1 XOR (1<<i))`；即使選中slot的callback word為0，仍沿相同mask-return路徑。本輪可證第一個選中bit的返回公式，不能把callback回傳值當作901A的event-return值，也不證 resident 實際用何種參數進入901A。

## 9124：本地狀態變更與 delegated return

`9124` 是 Runtime 本體，與 resident table 不同。原指令可證：

- input a2=0：找15個slots的空callback欄位；`9166/916C`保存 input a0／a3，byte+0設0，然後以保存的task byte及`low16(1<<i)` tail-call nominal40050。最後返回契約在未知resident。
- input a2≠0：先按callback欄位匹配input a0；若找到且舊payload非零，先交nominal40068，再覆寫flag/payload。找不到則搜尋空slot，`921C`保存callback pointer。無匹配且全滿時走`924C`返回1。
- `91D0..91E0`時間參數公式是 `DIVU(low32(input_a2 * 1000),625)`，不是經過溢位檢查的任意精度換算。
- input a1=0：走nominal40058呼叫，`9230`將其a0返回值做SEQZ；a1≠0則tail-call nominal4022C。後者返回值未在本地正規化。

完整a1是否為0的branch與SB保存的low8(a1)不是同一條件；例如高位非零但low8為0，不能自行把其型別縮成bool或宣稱所有return均為統一success旗標。既有caller的常數可另作有限輸入證據，不是原 ABI 的全域約束。

## 13EB4 的 payload 契約

`13D18/13D1C`把`13EB4`放入a0，`13D20`直接call9124；a1=0、a2為100或10、a3=s0。因此成功保存、該slot被選中、字段未變等條件下，`901A/9048`傳入的callback a0正好是該s0 payload。

原`13EB4`對a0=0直接RET；非零時保存為s0，局部有兩次index0/1路徑、按guard讀取payload byte0，並將payload+1傳給既有13E98。其非零結尾把原payload放回a0，`13F28`從nominal40068載入t1、`13F2E` JR t1。這不是本地free成功、完整callee-return或void函式的證明；resident如何處理payload仍未知。原canonical identity、條件byte-storage identity與C signature繼續分開。

## 已保存 SDK 的具體對照

本輪沒有再下載SDK或重建candidate ROM。已保存的V1.40 `hardware/wchble_rom.h`明示 function table base40034、slot19在40080、`tmosTaskID=uint8_t`、`tmosEvents=uint16_t`，candidate callback prototype為 `(taskID,event)->events`。它支持理解原901A的參數／返回形狀，但不是V1.3原機ABI證明。

固定revision64be955的V1.30 candidate envelope中，slot40080的word為43AFE。既有`fresh-candidate-decode.json`保存的region確實涵蓋`43AFE..43B2E`48B；本輪離線抽取並重新靜態解碼，含vendor compressed byte指令。該候選流程在count<capacity時把a0存入handlers[count]、count++、返回舊count；否則返回255，沒有本地拒絕NULL handler。相關candidate state是`2000304D`count、`2000304E`capacity、`20003074`handler-array pointer。

已保存candidate scheduler片段則在linked RAM `2000090A` C.JALR a5：a0取u8 current task index，a1取u16 pending mask並先清原mask，a5來自handler array；callback返回a0再經suppression／新pending合成並以u16存回。這是具體candidate value-to-call context，足以避免只靠header名字猜測；它仍不是原機40080 pointer word或真正resident dispatch證據。r2原本把部分vendor opcode顯示為浮點load/store，報告同時保留原標籤及既有LLVM欄位規則推導的candidate解碼，沒有套到原機ISA作全域假設。

APP的15×12B table、candidate handler-pointer array／pending-event array、SDK候選內另一48-record結構必須分開。candidate memory、版本、clobber、呼叫慣例及初始化不因「地址和形狀相近」變成target provider。

剩餘契約是原機resident entry/table/body的byte身份、低RAM安裝內容、40080及各timer/free slot的實值與ABI，以及resident保存並呼叫901A的真正路徑。沒有這些證據，本輪新增provider數為0、31 UND不變；沒有硬體／IRQ／OTA可用性結論。

重播只讀既有輸入，輸出本scope的review.json：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' -X utf8 -B apk-analysis/tsl9-v4160-resident-contracts-2026-10-21/registry-abi/review-registry.py
```

不執行或模擬原RV32／候選SDK，不執行host adapter，不網路／BLE／flash，不修改ROOT/D/舊seal。正式candidate decode只在r2記憶體中處理hex，不輸出BIN。README/seal與一次readonly readback完成後停止寫入。
