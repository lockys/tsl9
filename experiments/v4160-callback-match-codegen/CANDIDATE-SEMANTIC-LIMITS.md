# v4.1.60 candidate 的有限語意比較

這是離線、合成環境下的 host 執行，不是執行原 BIN 或設備。本次以同一份初始 registers/RAM 和同一合成 provider 修改，同時餵給 `../v4160-c35a-offline/match_projection.c` 與從原 BIN 驗證身分和指令後建立的有限 decoder；逐項比較完整邊界 registers、PC、RAM、記憶體事件及 PC trace。這不推論全部環境等價。兩者在 0x910e 停止，僅輸出下一目標 r6，並未呼叫該目標；candidate 則直接呼叫 `finish`。比較將 r6、r10、r11 分別對應為候選 finish target、flag、mask，是明確的 adapter 約定，不是 ABI 證明。

## 可重現實驗

在 repo 根目錄執行：

```text
python -B experiments/v4160-callback-match-codegen/test_candidate_semantics.py
python -B -O experiments/v4160-callback-match-codegen/test_candidate_semantics.py
```

測試實際把原樣 candidate 和 projection 一起 host 編譯為動態庫：C11、C++17 各 `/Od`、`/O2`（非 Windows 用 `-O0`、`-O2`），並呼叫編譯後的函數。另將 candidate 的不通知、不清 key 兩個 mutant 實際編譯並執行，送入與原候選完全相同的比較 assertion，確認兩者皆被拒絕；不是只檢查文字。Windows 沿用既有 `test_match_projection.py` 的 MSVC 環境設定。所有產物位於臨時目錄。Python `-O` 是額外控制，與 C 編譯最佳化維度不同。

## 情境與觀察

三方各自重設同一抽象情境：index 2、key 0x77、payload 0 或 0x12345679、flag 3、尾目標 0x1111 或 0x2222。projection 配置獨立合成 RV32 記憶體、frame、gp 和 provider；candidate 配置獨立 C table 與函數指標。provider 非零 payload 時觀察清除前的 key/payload，再選擇不改變狀態，或把共享 flag 改為 9、尾目標改為另一個目標；保留模型暫存器、正常返回 0x90e0。零 payload 不呼叫 provider，即使選擇了改動方案也沒有 side effect。各組都確認清零、通知條件與 mask 4。

* 無 side effect 或 payload 為零時，在上述 adapter 下目標/flag/mask 同為 `(初始目標, 3, 4)`。
* payload 非零且 provider 改值時，projection 與 decoder 在返回後從 `gp+166` 讀到 flag 9，然後從 `0x4005c` 讀到另一目標；候選在呼叫前由 caller 將 flag 3 和對應初始目標的 finish 函數以值傳入。兩個不同的 host callback 各自記錄實際執行者，因此可見候選以 `(3, 4)` 呼叫先前選擇者，而模型交出另一數值目標與 9。模型目標是數值，沒有執行該地址。
* candidate 的 provider 可以修改外部共享 flag 或 target，但介面無法回寫已傳入的 flag 值或 finish 函數指標。以具體 callback 型別來說它是提前取樣，不代表不同介面本身必然錯誤；如果呼叫者保證這些值不變，這兩項差異不會出現。不能透過測試聲稱 candidate 能延遲讀取 `0x4005c`。

provider 收到的模型 target 是 `0x40068` 讀出的合成值清除 bit 0；candidate 的 notify adapter 明確對應同一 target，並記錄及斷言目標與 payload。測試逐項核對 projection 的完整記憶體事件，包括 PC、讀寫、地址、寬度及順序：payload、可選 0x40068、frame 讀取、flag、key store、payload store、0x4005c、最後 frame 讀取；另與 decoder 全事件及 trace 比較。兩邊 callback 均看到尚未清除的表項。candidate 的源碼順序是取 payload、可選 notify、清 key 和 payload、呼叫已傳入 finish；測試沒有攔截 host 每次記憶體存取，因此不聲稱實測了其完整讀寫次序。

## 邊界

這些是特定同步、正常返回、記憶體不 fault 的合成 provider；不宣稱真機能觸發這些 side effects，也不假定任何實際 provider、保存暫存器 ABI、函數指標有效性、別名、非返回或 fault 行為。projection 是內部 frame 的有限 RV32 模型，candidate 是普通 C 函數；目標呼叫與尾跳、記憶體操作順序及介面並非無條件可互換。這些結果不是原位替換、完整語意等價或不等價於所有使用方式的證明。
