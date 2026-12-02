# 第二十二輪：設定更新、B0 回報與 RF callback 的靜態閉合

本輪只讀取固定 Runtime BIN，沒有執行／模擬原韌體、對外連線、操作 BLE/CAN、硬體或燒錄。C/C++ 重建程式未變更。原始 SHA-256 為 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base `8000`。

[evidence.json](evidence.json) 保存 83 個完整函式的 fresh r2 查核，共 2,989 條指令，其中 2,987 條可顯示，另外 2 條涉及共用驗證的 fallback credential 建構，只保留 VA、size、原始指令 hash 與遮蔽理由，沒有保存 bytes、opcode 或推得的 credential。這兩條仍在記憶體內與原 BIN／canonical 核對；不修改舊的封存證據。可讀內容見 [DISASSEMBLY.asm.txt](DISASSEMBLY.asm.txt)，範圍索引見 [coverage-index.json](coverage-index.json)。

整個 `13E6A..14A54` 是多指令共用的 BLE dispatcher。把它完整解碼，不等於裡面的所有兄弟指令都屬於免打擾；下列結論按 A3、AB、B9 的實際路徑區分。

## A3 的 admission、長度與資料流

`13E6A` 保存 handle、command、payload pointer、length。A3（163）路徑先找到兩個 registration slot 之一，要求對應 auth byte 非零，再到 `14070` 檢查 `81AA()`（gp175）非零。未登入或未知 handle 走共用的 registration／延後提示／回覆支線；未啟用則排提示後返回。這些是原碼 gate，不是測試時跳過的條件。

`140A2` 將**完整 length 參數**與 76 比較，並非只檢查低 byte。符合後要求 ROM112 配置 76 bytes、ROM76 複製 payload，將 temporary+4 的 14 bytes 交 `92D0` 比對本地硬體 identity；另外要求 temporary+36..39 各 byte 為 32..126。`92D0` 的完整子鏈到 `9298` 已在固定 source 內核對。這裡沒有公布或實際讀取使用者的硬體 identity。

重要的資料流邊界：原碼先驗證 temporary buffer，於 `140F8..14100` 釋放它；成功後使用的仍是**原始 payload pointer s0**。因此不能把後續 copy 虛構成已驗證 temporary 的不可變 snapshot，也未證明原始 buffer 在各 ROM／callback 間保持不變。

成功路徑順序如下：

1. 新 payload27 與舊 config3 的 bit4 不同時，先呼 `9AE0`，它取消 `9AB0`、寫 gp176，並做 GPIO/MMIO 分支。
2. 新 payload24 與舊 config0 的低 3 bits 不同時，呼 `F8F2`，將 gp276 的原值複製到 gp277。
3. 重新載入 gp84 指標，將 payload24..39 複製到 pointer+0，payload59..74 複製到 pointer+96。中間會再次讀 gp84；沒有假定 live pointer 不變。
4. `12F58` 保存固定 C298 區域、排 `95EC` delay argument100、呼 `13BE8` 取消／更新回報；新 config4 bit3 非零時另呼 `E096`，安排 `DF44` delay argument1000。

兩次設定 copy 是 16+16 bytes，沒有直接改 gp96／gp100／gp104 指向的 action/record tables。原碼的長度、identity、printable 檢查也不等於個別設定值已經有語意範圍驗證。失敗支線到 `14756` 的共享回饋與 BD reply；沒有觀察實機回覆、Flash 成功或輸出效果。

`DF44..E030` 已完整捕捉，內有 `17048(0,0)` 的條件 disable，以及多個其他共享功能 setter。因此 A3 的條件 reset **不能被當成無關的外部 stub**。本資料夾列出全部直接子目標；它們的跨資料夾閉合仍須由 root 的整合索引逐項綁定，沒有僅憑 DF44 的範圍就宣稱全部 setter 已完成。

## Action／record table 的來源與更新

啟動資料中的初始指標是：gp84→C298（設定 112 bytes）、gp88→C308、gp92→C408、gp96→C490、gp100→C590、gp104→C690。`1A834..1A84C` 的原始 pointer words 已直接核對；這證明初始化值，並非任意時間 live RAM 的讀回。

|路徑|本地檢查|實際資料操作|
|---|---|---|
|AB（171），write branch `14838`|common auth／81AA；length=256；payload255=5A|複製全部 256 bytes 到**當次 gp96 指標**，呼 `12C5E` 保存、`13474` 回報|
|B9/subcmd1，`1492C`|common auth／81AA；`17966` ready 非零；length=258；payload257=5A|payload1 為 0 時複製 payload2 起 256 bytes 到 gp100，其他值到 gp104；分別呼 `12D68/12E72` 保存|
|B9/subcmd2，`149BC`|只在共用 length>1 後進入；ready 非零；payload2 index<=35|呼 `1775E(payload1,payload2)`；此 branch **沒有**獨立的第三個 payload byte 長度檢查|
|B9/subcmd3|共用 admission 與 length>1|payload1 為 0 呼 `12D9A`，其他值呼 `12EA4` 預設；不能從 App 預設推定目前配置|

AB table write 與 B9 record write 這些 branch 沒有逐一驗證 action byte、七 byte record 的每一欄或所有 event 值。這是限定 branch 的原碼事實，不是整個系統不存在任何上游限制的宣告。event worker 必須按照 live pointer 與原 record 條件追查 fanout，不能只挑內建預設就把其他 target 排除。

`12FDC..13124` 的完整 boot load 從固定 Flash 地址要求載入設定與各 table；設定檢查是 printable 的設定密碼欄位，table 分別檢查自己的 marker，失敗時呼各 default helper。`12C90`（C490）、`12D9A`（C590）、`12EA4`（C690）要求清零 256 bytes，再寫預設 literal／marker；這些是初始資料來源，不是本次硬體的已觀測內容。設定的 112-byte save 與 record 的 256-byte save 仍依原 caller 分開；底層 Flash write 的物理結果沒有被離線資料證明。

## B0 的全部 getter 子鏈

`135D4..13960` 及 32 個直接／遞迴 getter 全部重新解碼。[b0-packing.json](b0-packing.json) 保存按固定 source 綁定的 33-byte packing、getter masks 與原 R14 解釋，並列出本輪 fresh 函式 hash。

`135D8` 的 C790 pause byte 非零時在建立 frame／呼 ROM 前就返回。否則要求 ROM72 清 33 bytes，執行全部 getter 與兩次 pointer copy，**然後**才逐一檢查 registration 的有效 handle、mode1、auth byte，交 `8CFA(command176,length33)`。因此沒有符合 slot 也可能先讀完 getter；兩個 slot 分享這次組裝的 frame，但它並不是硬體狀態的原子 snapshot。

這 32 個 getter 的本地 body 沒有直接載入 gp84 config pointer，也沒有非 stack 的 store；它們讀共享 RAM、傳回 raw pointer 或整數。GP232 的 4-byte copy 與 GP252 的 5-byte copy 交給 ROM76；原始資料與共享狀態可在不同讀取間改變。設定仍可能經其他 producer 改變這些狀態，不能將「getter 不直接讀 config」誤寫成「設定完全不影響回報」。

B0 是混合 telemetry，沒有讀 `843A` 的 enable byte。免打擾 enable 對 App 的對應位元仍是另一條 A0 report 的證據。B0 的 in-BIN 直接 getter 子鏈在本資料夾閉合，送出後續沿 R21 的 `8CFA→87C4→ROM` 介面；真正排程／radio／App 收到資料未經驗證。

## B9 readiness 確實抵達 RF helper

`17966` 在 gp378 為零時清 gp377，安排 `17474` delay100，再讀回 gp378；它不會憑空使 ready 成立。`17474` 呼 `1730E`，以 `17484/-74` 將 **1743A** 作為 a5 callback。整份 canonical 的直接 target census 另一處是 `17514`，`17500/-198` 同樣建立 callback1743A；兩個 caller 的完整 body 都已重新解碼，沒有把已知的本地 callback 當成 ROM。

`1730E..173BC` 檢查 C7A5 busy byte，更新 gp366 sequence、header、counter、長度、payload copy，於 `17372` 將 caller a5 存到 **C7A0**。`171C2` 停止 event2、清 C7A4/C7A5，讀 C7A0，先清 callback slot，再以原參數 tail callback。`1743A` 會排 task event1；參數為零且 ready 原本為零時，取消 `17474` 並把 gp378 設成 1。這是本地狀態判斷，沒有把 raw 0 宣稱為實體 RF 已成功。

`173BC` 的初始化要求清 C79C 起 268 bytes，將 **1724A** 交 ROM128 請求註冊 task，並將 **172C2** 存在傳給 ROM452 的 32-byte stack 結構 offset16。後者按呼叫形狀是 callback 候選，沒有把候選 ROM ABI 當作實際 ROM 已執行它的證明。`1724A` task 的 event1 呼 ROM464/460，event2 呼171C2；`172C2` 依參數與 response bytes 選171C2或17216；`17216` 減重試 counter、可排 event1 或以 1 完成。這些已知本地 body 全部捕捉，真正 RF stack 的實作仍在 ROM。

`179CA` 將 **174CC**（`179F6-1322`）交到 ROM128 請求註冊，回傳值低 byte 存 gp108。它清 gp376..378 與 115-byte queue，並呼 `1775E(1,0)`。174CC 的 event1 消費 queue 並呼1730E；event2 依 gp376 從當次 gp104 取七 byte record、可能退回 index0，依 flag 與 packed word bits10..15 的子類型1/2 改寫資料，最後交 `C612→C544→12864`。固定 pattern table `1A76C` 的七個 words 已核對，原碼以 gp370 作**先讀表再更新 modulo7**的索引；未知初始狀態不能被任意縮小成合法 0..6。

以上鏈是設定 readiness／record fanout 的真實本地依賴，不因最初研究免打擾就將它刪去。設定 table 裡其他 action／record 的實際 target，由本輪 event scope 的完整 dispatcher 證據綁定。兩份 scope 的接口是 gp96/100/104、`1775E`、174CC 與 C612；不存在本次硬體封包或有效 RF 時序的量測。

## 完成判定與仍需整合的證據

本 scope 已有：完整 A3 admission／copy／failure 路徑，AB/B9 上傳／預設／boot-load 資料來源，B0 builder 全 getter 子鏈，以及 RF 的實際 callback producer/consumer、task 註冊與兩個直接 caller。`bindings.json` 逐項區分本地已確認、跨 scope 的已知 target 與外部未知。

尚需 root 逐個綁定 DF44 的共享 setter、event worker 的 `1775E`，以及 R20/R21 的 `81AA/908E/9102/12864` 等真實 body，才能宣稱整條功能在 supplied BIN 內完成靜態閉合。任意 pointer alias、ROM／硬體 writer、排程是否真正回送、實車作用和完整原始碼均未由這些指令數量證明。

`audit.py --verify` 只做唯讀 fresh decoding，核對原 bytes、canonical、完整函式條件分支目標、保存 JSON、coverage index 與可讀 ASM。遮蔽指令只在記憶體內比對。沒有操作第三方 API、硬體、原始程式，也沒有寫入已封存的 R21 或 C/C++ 程式。
