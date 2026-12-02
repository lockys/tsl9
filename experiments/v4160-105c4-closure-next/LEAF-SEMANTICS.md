# 0x105c4 有限語意比對

重播（Windows、NDK 及 Visual Studio Build Tools 路徑見腳本）：

```
python -B experiments/v4160-105c4-closure-next/test_leaf_semantics.py
python -OB experiments/v4160-105c4-closure-next/test_leaf_semantics.py
```

在腳本指定的本機工具上，兩次均通過 RV32 clang 的 `-std=c11`、`-std=c++17`，以及 host MSVC 的 `/TC /std:c11`、`/TP /std:c++17`。MSVC 同時使用 `/WX`，不支援標準旗標的警告或編譯失敗會使測試報錯，不會退回預設標準。腳本驗證 76800-byte BIN 的 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，按線性基址 0x8000 讀取 0x105c4 起的 12 bytes。從 `v4160-new-leaf-turn/leaf.c` 新鮮編譯 RV32IMAC ILP32 並無 relaxation 原位連結，借用該實驗 ELF parser 抽取 `.leaf`；C/C++ 各得到 `034535007115133515008280`。這不是單靠 byte equality 的判定：有限解碼器對 BIN 和兩份新 leaf 各自執行 LBU、C.ADDI、SLTIU、C.JR 的實際欄位語意，未知指令或提前返回即拒絕。

host 正常版本將同一來源的 clang section/used/noinline attribute 替換為 MSVC noinline，分別以 C 和 C++ 編譯可執行程式，透過真正的函數呼叫及有效四-byte array，對 `p[0..2]` 的五組圖樣 `(0,0,0)`、`(1,0,0)`、`(0,1,0)`、`(0,0,1)`、`(19,37,83)` 各測試 `p[3]` 的 256 個值。每份 machine code、每組圖樣、每個 byte、六個合成 a0（含 `fffffffd` 至 `ffffffff` 的地址加三 wrap）均比較結果、單次讀取地址及長度、其餘 31 個暫存器和 return target；布林結果只允許 0 或 1。空記憶體另外驗證 machine model 在計算後地址報錯；host 絕不使用合成指標或無效指標。將真實 BIN 指令改成比較 5、把 host C 用 `NEGATIVE` 改成比較 5，或另外編譯使返回值依賴 `p[0..2]` 的 host mutant，均走相同 `compare` 且以結果不符拒絕。這些圖樣不是其他 bytes 的窮舉。測試不依賴 Python assert。

## 界線

機器碼解碼是有限模型，不是通用 RV32 模擬器或實機執行；以固定初始暫存器圖樣和有限地址測試，並非形式證明。C 端實測返回值；C 端讀取位置依據候選源碼 `volatile p[3]` 與編譯器/語言語意，**沒有對 host 真實記憶體讀取進行儀器化**，也沒有比較 host 實體暫存器。合成 wrap 是 RV32 模型，不能轉換成有效 C 指標或用來聲稱 C 對 wrap 地址有定義。C 調用假設物件壽命、指標 provenance 及至少四個可讀 bytes 均有效；不證明 target 指標、MMIO、匯流排錯誤、volatile 硬體行為或故障後狀態。模型假設普通 byte 記憶體、讀取無副作用、無非同步修改。ABI 假設 a0 是指標、a0 為返回值、ra 是偶數返回地址；模型檢查指令對全部其他通用暫存器的影響，但不證明 C 編譯器生成的 target ABI 或整體呼叫鏈。

正式 `src/native/receive/feature_state_records.c` 中 `tsl9_feature_external_10944` 在 1094c 把 leaf 地址放入 a0，再交給 1083c；`tsl9_feature_state_records_block_10bde` 在 10be4 把地址放入 a3，另經 107c6 傳遞。這些是靜態來源線索，並未在本測試中證明可達性、指標有效性、所有 caller 或先前呼叫遵守 ABI。`v4160-105c4-real-object-contract-next/ACTUAL-SURVEY.md` 的 object/relocation 結論仍有其列明限制，本測試沒有補齊它們，也不核准正式整合或全韌體等價。

BIN hash 僅固定身份，非來源認證。Python、helper、MSVC/NDK、動態依賴、環境及檔案系統受信任；沒有 pin 工具或完整 host include closure，也未防並行替換。暫存編譯與 host 執行在系統暫存目錄，結束刪除；不連設備、不執行 target code、不修改既有來源/BIN。
