# ID2966：slot 40038 返回後的 40058，離線靜態界線

## 固定 APP 與可觀察參數

APP 為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，base `0x8000`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。完整函式 `171de..172b6` 的 bytes 與入口條件詳見 [既有逐指令分析](../slot-40038-offline/README.md)。這裏描述的是可靜態到達的分支，不是執行紀錄。

`17214` 間接呼叫 `[40038]`；假設正常返回、S0 按呼叫約定保留，令 A0 返回值為無號 R。S0≤1、=2、≥3 分別算 R%1001、R%2001、R%5001，基數分別為 2000、3000、5000*(S0-2)。fresh `byte[READ32(GP+84)+4]&1` 為 1 才把餘數加至基數；低 32 位乘 1000，再 unsigned 除 625 得 D。讀 `[40058]` 呼叫 `(A0=U8[GP+365], A1=1, A2=D)`；其返回 A0 **未檢查**。然後重新讀 `[40058]`、重新讀 task byte，恢復 frame 後尾跳 `(A0=U8[GP+365], A1=2, A2=80)`；最終返回值是尾端 callee 的結果。兩次 slot 和 task byte 讀取不能合併；前次呼叫可能改變它們。無法從此推定計時單位、成功、排程或事件實際發生。

## 公開 SDK 對照（不是裝置身分）

兩份已固定逐 segment 雜湊的稀疏 SDK carrier 由 `scripts/audit-resident-candidates.py` 載入，缺位址即拒絕，不把空洞當零：

| profile | `[40038]` word | `[40058]` word | 40058 起連續 332 bytes SHA-256 |
|---|---:|---:|---|
| V1.31 | `433a8` | `43728` | `8904d50d1266850605a200c20d7a9053aa94304a7340e4f0d072dfaf12aed5bc` |
| V1.40 | `43434` | `437b4` | `334dfdb9f90b5f7cc9f5bf0712c5928045c652e58b752a22f4b3d0595c5056d4` |

V1.31 公開 `original-dec2023/wchble_rom.h`（SHA-256 `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`）定義 base `40034`、`BLE_LIB_JT(n)` 為讀取 `base+4*n` 的 word；index 1 為 `tmos_rand`，index 9 為 `tmos_start_task`，後者 prototype `BOOL (tmosTaskID, tmosEvents, tmosTimer)`，各型別分別為 unsigned 8、8、16、32 bits（含返回）。因此 APP 的 byte、1/2、D/80 與該公開 prototype 的參數寬度相容，是**條件式**對應，不證明實機 ABI。V1.40 此處只驗證 carrier 的槽位與 bytes，未取得獨立 V1.40 header，不能把 V1.31 宣告冒充 V1.40 公開 ABI。兩版入口地址不同，不可硬編同一目標。

## V1.31 候選下游局部後果

依既有 [332-byte 指令紀錄](../../experiments/tsl9-resident-state8-service/evidence-v1.json) 與固定 bytes，`43740..43748` 讀、清 `4002420c` 並執行 fence.i；`43750..43760` 若 task 不小於 `U8[2000319d]` 或 `READ32(200031e0)` 為零，恢復該 MMIO word，返回 0。`4378a..437a6` 以輸入時間及 fresh halfword 等參與運算並呼叫 `6df1a`；超過局部界限亦返回 0。成功通過後呼叫 clock 指標，再讀 halfword 並計算 deadline；`43808..43810` 呼叫另一依賴找節點。找到非零指標則 `43812` 寫 word offset 8 並返回 1；否則 `43828..43832` 請求 16-byte 節點，失敗可呼叫可選 callback 後返回 0；成功則鏈入 `200031e8` 串列並寫入 event halfword、task byte、deadline 等，返回 1。`43860`/`43862` byte store 解碼依條件式 Xwchc profile；不得將其視作已證物理 ISA。這些是候選的靜態路徑，依賴、記憶體有效性、並行及實際時間均未封閉。後續候選 timer 服務及到期條件見 [timer service](../../experiments/tsl9-resident-timer-service/README.md)，即使節點建立也不證明派送。

上述候選解讀必須同時假設對應 resident 已安裝、映射及 ABI 相容、slot 未變、RAM/MMIO 有效、相關依賴正常返回；均未由 APP 證明。V1.40 332-byte 指紋不代表其 CFG 或語義已逐指令驗證。

## V1.31 入口、返回與 APP 條件式推導

以下是固定 `43728..43874` 的 listing 解讀，並非執行。入口直接比較完整 A0 與 `U8[2000319d]`：`43754 bleu count,a0,43764`，故須 unsigned `A0 < count`；count 是 byte，APP 的 task 也是 byte，故最大可能通過 task 為 254（還須 count=255），255 必拒絕。此處沒有獨立的固定 task 數上限；count 的來源和值未證實。clock word `READ32(200031e0)` 必須非零。兩個拒絕分支皆恢復原 `4002420c`，走 `437b2` 返回 A0=0。

通過入口後 `4378a mul`、`43794 mulhu` 將 **完整 32-bit A2** 與 fresh `U16[2000323c]` 相乘，加 800 帶進位，以 A1:A0 作 64-bit 被除數，A3:A2=0:1600 呼叫 `6df1a`。`43790` 亦將完整 A2 保存於 S3 供 `437d6..437ea` 再次計算；入口沒有把 D 截成 8 或 16 bits。這是資料流觀察，不保證依賴的 ABI/語義；假定 helper 正常返回且輸出 A0 為 Q，只有 `Q <=u (READ32(20003238)-30000000) mod 2^32` 才繼續，否則恢復 MMIO 返回 0。後續 fresh halfword、clock 和 helper 結果可能改變，不能把兩次運算合併，也不能從這裏保證時間單位或真實排程。

若兩次 APP 的 slot 讀取**各自**都解析至此 V1.31 候選，且 ABI、控制流、記憶體及依賴正常：第一次 `(task₁,1,D)` 經上述入口和界限；返回 0 或 1 均被 APP 忽略，APP 然後重新讀取 task₂ 和 slot，以 `(task₂,2,80)` 尾跳。第二次若仍指向此候選，獨立接受或拒絕，且其 0/1 才成為 APP 最終返回值。若第一次不正常返回，或第二次 slot 不同，不能套用此結論。找到既有節點與成功分配均返回 1；找不到且分配失敗則可選 callback 正常返回後返回 0。這些返回不證明事件派送或真機行為。

## 驗證與限制

`python -B analysis/slot-40058-offline/verify.py`：固定 APP 完整 hash，重用 `check_flow.py` 核對整段 APP 指令及 V1.31 slot 40038/函式；兩個 profile 驗證 40038、40058 指標及各自 332-byte 指紋。逐一 XOR 或刪除兩槽和下游每個 byte，另逐一修改 APP 函式 bytes 及截短 APP，直接測試拒絕；mutation 在載入後執行，不僅依賴來源整體 hash。這是 byte/mutation 守衛，不是獨立反組譯、語義模型、全 APP callsite 掃描或實機證據。V1.40 的 332-byte 範圍只是與 V1.31 等長的驗證窗口，並非證明函式邊界。

另執行 `python -B analysis/slot-40058-offline/test_v131_entry.py`：逐指令 listing 與固定 carrier bytes 對照並驗證連續邊界，對每個目標 byte 分別變更及刪除測試拒絕；獨立的手寫條件模型測 task 邊界、clock 為零、完整 32-bit D、unsigned 界限及兩次呼叫獨立性。模型注入 helper 返回值，不是 ISA 模擬，也不能獨立證明 listing 語義。

### 三條自訂 load 的離線來源交叉核對

執行 `python -B analysis/slot-40058-offline/check_custom_lbu.py`，不需要外部工具、網路或硬體。它先重播既有 [LLVM Xwchc 來源檢查](../wch-resident-candidate-2026-10-21/instruction-reference/README.md)：固定來源原文 `QK_C_LBU : RVInst16CL<0b001, OPC_C0`、立即數位元配置、繼承的 compact register 欄位，以及七條原始 assembler 測試預期 bytes。這是 LLVM 來源定義及測試向量，不是已執行 WCH 工具鏈或實機指令；原始向量的暫存器都是 s0，非零索引依繼承的暫存器解碼定義推得。

| PC | image bytes（little endian） | 選定 Xwchc 下的判讀 |
|---|---|---|
| `6df48` | `18 23` | `qk.c.lbu a4, 0(a4)` |
| `6dffc` | `14 23` | `qk.c.lbu a3, 0(a4)` |
| `6e09a` | `98 23` | `qk.c.lbu a4, 0(a5)` |

`helper_reference.load()` 先以完整 image hash、連續邊界和 bytes 錨定實際 listing；新檢查器再對固定預期與解碼結果逐一比較。它測試各目標 16 個單 bit 變更（包含仍合法但操作數不同者）、各四個 listing 欄位變更，以及四份來源各一個記憶體內 byte 變更；來源突變是 hash 完整性反例，並非獨立語意證明。選用 Xwchc 時編碼判讀有來源支持；實際硬體啟用哪個 profile 仍未知，不能據此證明執行、裝置身分或語意結果；標準 RV32IMAFDC 的 `fld` 競爭解讀仍然存在。未修改 gate。

另可執行 `python -B analysis/slot-40058-offline/check_helper_decode.py --clang PATH_TO_CLANG --objdump PATH_TO_LLVM_OBJDUMP`。此 checker 使用 `helper_reference.load()` 實際提供給 interpreter 的 listing 和固定 carrier，將 914 bytes 製成 RV32 ELF，再逐條比較 LLVM 反組譯的位址、操作數及分支目標；涵蓋 296 條，局部測試 5 個 byte 與 3 個 listing mutation。已以 Android NDK 27.1.12297006 LLVM 執行通過。三條 `qk.c.lbu` 在標準 RV32IMAFDC 下解碼為 `fld`；checker 明確核對這三處標準解碼及 listing，但自訂解碼仍是條件式，LLVM 並未驗證它。`bleu` 與 LLVM 的 `bgeu` 經交換操作數正規化。此比較驗證 model **讀取的指令**，不獨立驗證 Python interpreter 的每個語義實作；`test_helper_reference.py` 另以算術測試 model，並非硬體執行或全域證明。

### 實際 helper bytes 的窄 RV32 執行

`python -B analysis/slot-40058-offline/test_rv32_helper.py` 以獨立的 `rv32_helper.py` 從固定 V1.31 image bytes 解碼執行 `6df1a..6e2ac`，不使用 listing opcode 作執行語義；載入仍重用既有 hash、逐 byte 及 table 檢查。這是 40058 候選呼叫的算術 helper，**不是整個 40058 函式**。只映射 helper 和 256-byte table，限制步數，未知指令、越界讀取和取指均拒絕。明確選用條件式 LLVM Xwchc profile 的 `qk.c.lbu`，另測全部 32 個 immediate。測試固定邊界與 seeded 樣本，逐例比較既有 listing model，非零除數另比較 Python 整數除法，並涵蓋實際 listing 中每種 mnemonic；未知 16/32-bit 指令和預算耗盡均測試拒絕。這不是全輸入證明或完整 ISA 模擬，也不證明真機 ISA、resident 身分或排程行為。

### 位址與分支 coverage

執行 `python -B analysis/slot-40058-offline/helper_coverage.py` 重現 [helper-coverage.json](helper-coverage.json)；從 hash 固定的實際 helper listing 建立基本區塊與條件分支目標，從 byte interpreter 執行時記錄 PC 和實際下一個 PC，而非按 mnemonic 推測。9,678 個固定邊界、seed 40058 樣本及兩個直接 helper 輸入逐例與 listing model、非零除數的整數商比較：296 條中執行 285，81 個基本區塊中 75，90 個條件分支方向中 83。JSON 逐一列出 11 條未執行指令、6 個未執行區塊入口及 7 個未觀察分支方向；未觀察不代表不可達。區塊和分支的靜態分母依賴已固定 bytes 的 listing 解碼。

新增的兩個輸入來自針對靜態 listing 的確定性搜尋：`6df96` 的 taken 需要先通過 `6df88` 的商修正、`6df92` 不進位，且加一次除數後仍小於乘積；`6dfc8` taken 同樣需要第二位商修正後仍不足。搜尋採 32-bit 非零除數及 64-bit 被除數，固定結果分別為 `(0x6a00c2caa2e2f7bc, 0x8aabe717)`、`(0x31867d6ca398c225, 0x9704dd83)`，測試明確核對各自 edge。這是直接 helper 輸入；APP 到達這些輸入的證據未知。其餘七個方向（`6e12a` fallthrough、`6e134` 與 `6e138` 各兩方向、`6e168` 和 `6e234` fallthrough）未找到見證，未知是否可達，沒有宣稱不可達；尤其 `6e134/138` 需先到達未觀察的 `6e12a` fallthrough。搜尋不是完整限制求解或不可達證明。

在該目錄執行 `python -B -m unittest test_helper_coverage test_rv32_helper`：以原始輸入見證逐一將每個已到達指令改成未知編碼並確認拒絕，也測試非法輸入、映射、預算及既有未知指令測試。這不表示所有合法但語意改變的 mutation 都會被 interpreter 拒絕；完整 image 來源仍由 `helper_reference.load()` 的 hash 檢查保護。

未執行實體目標、未連硬體或修改既有 gate；coverage 是條件式離線模型觀察，不是硬體證明或全輸入證明。上述 LLVM 驗證並非 REA Evidence。
