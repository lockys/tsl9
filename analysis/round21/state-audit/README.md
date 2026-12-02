# 第二十一輪：免打擾共享狀態、回報與回饋鏈

本資料夾對同一份 Runtime BIN 做離線靜態查核。新增 57 個完整函式與 6 個明確標示的視窗，共 1,437 條 fresh r2 指令；另將整份 canonical listing 中直接使用 gp180..188、gp364、gp365 的 47 條指令重新解碼。原始 BIN、APK 均未執行，沒有模擬原韌體，也沒有網路、BLE、CAN、硬體或燒錄操作。這是完整函式的靜態覆蓋，並不是所有路徑都會在實機執行的證明。

原始 Runtime SHA-256：`32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，base `0x8000`。[evidence.json](evidence.json) 每條指令包含 VA、bytes、size、opcode 與直接分支目標；[DISASSEMBLY.asm.txt](DISASSEMBLY.asm.txt) 提供相同範圍的可讀清單。[coverage-index.json](coverage-index.json) 明確區分完整函式與局部視窗。

## 已確認的狀態寫入

下表是整份 27,783 條 canonical 記錄的**明確 gp operand** 查詢結果，並非任意指標 alias 的全程式證明。每個找到的 operand 都另外由 r2 解碼、與原 BIN bytes 核對。

|狀態|找到的直接寫入 VA|作用／證據邊界|
|---|---|---|
|gp364，`0x2000416C`|`17056`|`17048` 寫入 enable 低 byte；沒有在這裡寫 config 或 Flash|
|gp365，`0x2000416D`|`1719A`|`17176` 把 ROM128 回傳值低 byte 存為 task ID；沒有檢查成功|
|gp180|`9EA6,9EC4,9EE2`|共享優先狀態；不得只由 enable 推定其值|
|gp181|`9F38,9F40`|共享倒數／重設資料，值 25 不是本機時間實測|
|gp182|`9ED2,9F4C`|延後事件相關狀態|
|gp183|`9E8E,9FBC,A272`|mode1 待處理／輸入路徑共用|
|gp184|`A01E,A268`|輸入觀察與自動 producer 共用|
|gp185|`9FB8`|輸入觀察狀態|
|gp186|`A18E,A1C6,A1E2`|A128 選擇／翻轉狀態|
|gp187|`A154,A1D4`|A128 counter；關閉 enable 不會在 17048 中直接清除|
|gp188|`A174,A1B2`|A128 選擇狀態|

上述 producer／consumer 的完整語意由本輪其他資料夾整合；本資料夾不另造一份可以操作車端的 C/C++ 實作。

另有保守的直線常數 locator：只追 AUIPC/LUI/LI/MV/ADDI，遇控制轉移就清除推導，只輸出指定 RAM 區間。它找到 BF0C 的 `B578/B5AC/BBC0/BD54/C1A8`，BF34 的 `CDEC/CEC8/CF26`，BFB4 的 `1049E/106A4` 等寫入。這不是完整 alias census；原始記錄與明確限制保存在 `bounded_static_stores`。其中 `CF26` 是 **4-byte** 寫入，不能被當成只有 BF34 一個 byte 的狀態變更。

## 初始化與設定的邊界

`183FE..1844C` 是啟動初始化視窗：gp 設為 `20004000`，先從 `1A7E0` 複製 136 bytes 到 gp 區，接著將 `[20004088,2000C950)` 逐 word 清零。位於初始資料 `1A834` 的 `98 C2 00 20` 因此對應 gp84 的初始指標 `2000C298`。此視窗同時涵蓋 enable、task ID、gp180..188、BF0C/BF34/BFB4 與回饋 callback 的 BSS 初值；它不證明現在實體 RAM 仍為零。

App 保存狀態用的 config[6] bit0 和 gp364 enable 是分開的資料。`14138..1415A` 的設定更新路徑將原 payload24..39 複製到**當次載入的 gp84 指標**，另將 payload59..74 複製到 pointer+96；這是局部視窗，並未把它標為整個 A3 dispatcher 已閉合。`12F8A` 將固定 RAM 設定區 C298 的 112 bytes 清零，寫入三個預設 word，再透過當次 gp84 的 pointer+12 填預設資料。不能把 live gp84 永遠當成不可變常數。

`12F58` 複製 C298 的 112 bytes 到本地 stack，將地址參數 `08077A00` 交給 `9B6C`。本輪也捕捉 `9B6C` 及 `18BE4/18BEC/18C0A/18C18/18C46` 全部直接子函式。低階 18C46 的迴圈消費 **256 bytes**，因此不能把 112-byte 的已知前綴等同整個待寫區塊，這個 caller 沒有證明餘下 144 bytes 的內容。最後停在 Flash MMIO 與忙碌輪詢，沒有讀回驗證或裝置寫入成功的證據。沒有實際呼叫這些函式。

## 啟用跟隨、重設與門檻

`A94C/A97C/A9BC` 三個完整函式由 config4 bit4 控制：前兩者可在 enable 為零時送 `17048(1,0)`，A97C 另先安排 A94C 的延後 callback；A9BC 可取消 A94C 並送 `17048(0,0)`。A94C 另要求 AB12 非零。原本的 11 個直接 `17048` 呼叫位置 census 保留於本輪資料，與 R20 caller 視窗一致；不包括無法辨識的任意間接呼叫。

producer reset 的 `D0CC/AF18/FEE4/8202/9B14` 已補完整清單：D0CC 透過 ROM72 清除 BF44 起 19 bytes；FEE4 清 gp300 起 3 bytes；8202 僅在 unsigned argument<=2 時清 gp193+argument。AF18 清 gp192 起 4 bytes、設三個 gate byte 為 3，再註冊 AEEC 並呼 ROM556。AEEC 在 event bit1 下，把 gate byte<=2 的值加一並回傳原 mask XOR1。9B14 是 gp176 為零才對 MMIO4001080C 做 XOR2 的 helper。這些是原碼參數與寫入順序，沒有把 MMIO 意義擴充為實體硬體已確認。

## event4 到 App 回報的完整本地鏈

`170E2` 的 event4 呼 `13B5C(0)`。`13B5C` **先**執行 `133FA` 的共享 pending／暫停副作用，再檢查兩個連線 slot、mode、時計與排程門檻。`133FA` 的特定 valid/mode!=0/auth!=0 分支把 C790 設為 1，安排 `13156` 於 delay argument300 清除；不能把它當成純查詢。13B5C 使用 `81B0` 的 ROM124 時計換算，可能立即 tail13160，也可能交 9102 延後。

`13160..133FA` 的整個 A0 builder、全部直接 getter 子鏈與 `8CFA` enqueue 已重新捕捉。getter843A 取 enable 全 byte，builder 把它併入 payload index19 的狀態 byte；App 只讀其中 bit0 的對應關係沿用 R20 APK 映射。其餘回報欄位來自共享 getters，不能將整個 A0 payload 視為免打擾專用資料。

`8CFA` 選擇 connection slot 後在 `2000B18C + slot*1062` 寫 frame header、payload 與 checksum，更新長度與進度，向 ROM80 post **gp156 或 gp160** 的 event1。註冊視窗 `8F56..8F7E` 兩次將 `87C4` 地址交給 ROM128，回傳 task IDs 分別存到這兩個 gp slot。這解除了「一到 ROM80 就當作整個送出結束」的錯誤界線。

`87C4..8A3C` 整個 callback 包含多種共用事件。本地回報走 event1/event2 分段、重試 counter、buffer 配置與進度更新；`89C2` 將 packet structure 交給 ROM212，另一條清理路徑會呼 ROM300，並有 ROM296 配置、ROM316 連線／傳輸 gate、ROM184 長度查詢。不能把清理分支當成資料已送出。其餘 event4/8/0x8000 為同 callback 共用的另外分支，已留在 ASM 但不重新命名為免打擾功能。ROM 內部協定、排程事件實際回送、實體 radio、接收 App 是否收到回報，均未由離線資料確認。

## 回饋序列、IRQ 與 callback

`93EE/93CC/9388/94CC/977C` 全部完整捕捉。93EE 在舊 BECC pointer 非零時先 ROM104 釋放，清 BECC 與 BEC8，呼 93CC 關閉 timer；再交 ROM112 配置 count*6。9388 在 config2 OR BEC0 非零時清序列 index/state/deadline 並啟動 MMIO timer；它沒有清 BEC8。

977C 是共享 IRQ，依狀態 0/1/2/3 讀 entry、計算 compare/deadline、處理 sentinel、釋放與停止。狀態3在 BEC8 callback 非零時，先清它，再以 a0=0 間接呼叫。直線 locator 找到 BEC8 的三個直接常數寫入為 `9416` 清零、`94E0` 保存 a1、`9924` 清零；BSS bulk zero 是另外的初始化寫入，沒有被這個 locator 當成逐 byte writer。

整份直接目標 census 有三處 `94CC`：`E98C` 的 completion callback 參數是 `99C6`；`13E1C/14762` 參數為零。前者是別的操作留下的共享回饋／完成 callback，不是 DND 正常呼叫一定會啟用的 reset。由於 93EE 在舊 pointer 為零時不清 BEC8，不能從 DND 入口單獨假定 callback 一定為零。是否可能以具體中斷交錯抵達該狀態尚未證明。

`99C6`、`18ED2`、`16B78`、`16708`、`1660A` 已完整捕捉，故已知的本地 completion callback 沒有停留在只見地址的階段。它們最後落在 clock/GPIO/SPI/CSR/PFIC MMIO、時計來源與原碼輪詢／自迴圈；原碼存在不代表已執行，也沒有提供硬體操作程式。

## 核對與尚未確認

執行 `audit.py --verify` 會重新使用本機固定 r2 進行上述範圍的唯讀解碼，比對 BIN bytes、canonical 的 VA/size/opcode、完整函式所有條件分支目標、saved evidence、coverage index 與可讀 ASM。它也在前後比對 BIN、canonical、作為邊界線索的 R14/R20 檔案與 r2 executable hash。r2 DLL 未逐一 hash。程式不會自行寫檔。

本 scope 完整函式的直接本地呼叫 frontier 僅剩已有 R20／本輪 root 證據的 `17048/908E/9102`。設定更新**視窗**另出現 `9AE0/F8F2` 的其他 side effects，並沒有把該視窗誤稱成整個 dispatcher 閉合。剩下的未知包括任意指標 alias、未知外部 writer、ROM/DMA/硬體狀態、完整 caller reachability、實機時間與物理效果。這些限制不等於原碼不存在，也不能以單純測試數量取代功能完成判定。
