# V1.31 RF_Tx copy 長度及 alias：合成模型

沿用 [固定 callsite/dataflow 與 forward helper 證據](rf-copy-helper-provenance.zh-TW.md)，不是新證明。非零 txBuf 分支在 `64e0e` 讀 P=[0x20003534]，先寫 P 的 packet type 低 byte、P+1 的 length 低 byte，再呼叫 helper(dst=P+2, src=entry txBuf, count=entry A1)。count 是實際保存的完整 u32；header 的 uint8_t 簽名本身不能證明高位為零。copy length 0 不做 payload store，但前兩個 store 仍發生，helper 仍有 MMIO 前後動作。其他前置 guard、呼叫 ABI、有效記憶體及正常完成均為條件，不保證任一長度可達。

令 W=0x20003534。非環繞且 length L>0 時，payload 寫 `[P+2,P+2+L)` 與 pointer word `[W,W+4)` 相交當且僅當 `P+2 < W+4` 且 `P+2+L > W`；L=0 不相交。整數 P 範圍分別是 L=1：W-2..W+1；L=2：W-3..W+1；L=4：W-5..W+1。前兩個 header stores 也可能獨立覆蓋 pointer word，甚至 length=0。相交只表示寫入位置，不表示 byte 改變或形成有效 pointer。

合成例：初始 word 為 P=W-2，source=W-1，length=4。先寫 P=type、P+1=4，forward copy 依序讀取剛寫的 byte，將 word 四個 bytes 寫為 04，最後 word=0x04040404；不是 memmove snapshot。這是自洽的數值狀態而非可達狀態的證明。

`scripts/rf_tx_copy_model.py` 是純 host byte-map 模型：輸入 P 是已讀取值，並不替 caller 驗證其與 word 一致；不執行 guard、其他 calls、MMIO 或異常，拒絕無來源、缺 byte 與環繞。它保留 prefix stores 與逐 byte 即時讀取，輸入不變。先前或其他呼叫、interrupt、間接寫入可能改變 pointer word；prefix/copy 自身亦可能改變它，而後續 `64e28`、`64e5c` 重新載入，不能假設仍等於本模型的 P。未證明其他呼叫實際改變 P，也不排除其可能。

## 本次 sequence 審核與限制

`tx_copy_from_word` 從合成 byte-map 小端讀 W（對應 64e0e），將該值固定在暫存器語義的 P，再按順序執行兩個 stores、以原 P+2 作目的地及原 source 作來源逐 byte 搬移，最後觀察 64e28 的重讀。這些值不是每次 store 後重新載入；source 的**內容**則在每次 helper 迴圈讀取。測試 P=W 時，header 立即改寫 pointer word，但 payload 仍從原 P+2 開始；另以 P=W-2、source=W-1 驗證新寫入的 length 傳播至整個 pointer word，重讀得到 0x04040404。均為合成反例，非可達性證據。

64e5c 是另一個較後的重讀，與 64e28 之間尚有其他指令及呼叫，本模型不推定兩次相等，也不模擬中間效果。模型亦不處理中斷、並行寫入、fault、MMIO 副作用或 MMIO alias；需假設地址為普通可讀寫記憶體、helper 映射成立且無外界修改，並排除 helper 的 MMIO 操作影響所用 bytes。`tx_copy` 的外部 P 可與記憶體不一致，僅表示已載值後的局部狀態；需要自洽首次讀取時使用 `tx_copy_from_word`。驗證是靜態窗口 hash 與 host model，不執行目標指令。測試獨立於全 image hash 對 load、branch、stores、參數、call 和兩個 reload 所在窗口作單 byte mutation，並非證明全部可能 mutation 或指令語義。

重現（含負例，不使用硬體）：

```
python -B scripts/check-rf-copy-provenance.py
python -B -m unittest discover -s tests -p test_rf_tx_copy_model.py -v
python -B -m unittest discover -s tests -p test_rf_copy_provenance.py -v
```

## 三條指令的 bounded 單步模型

`scripts/rf_tx_header_steps.py` 使用 `check-rf-tx-header-window.py` 的 static decoder，僅接受固定 PC 及原始 bytes 的 `64e0e` load、`64e14` 和 `64e18` stores。每一步由解碼欄位選取寄存器及 offset，操作顯式 u32 registers 和 byte-map，回傳獨立 state；地址加法按 u32 取模，跨界 word、缺失或無效 byte 則 halt，該步不寫入。未知 PC 或任何指令 byte mutation 亦 halt，halt 後不再執行。caller 負責選擇單步順序；不模擬 branch、fetch、helper、其他指令或完整 ISA。映射存在不代表真機可存取，亦無 alignment、MMIO 或例外語義的主張。

`python -B -m unittest discover -s tests -p test_rf_tx_header_steps.py -v` 對照現有 Python copy model 的 header，涵蓋 P 與 pointer word 不相交及 alias、自覆寫、unmapped、逐 bit mutation 與 sticky halt；並比對已識別 image 的三條 bytes。純 host 合成狀態，不接觸硬體。

## 固定窗口順序 interpreter

`scripts/rf_tx_window_interpreter.py` 從明確起點 `64e0e` 依 caller 提供的 address-to-byte code map fetch，逐條執行固定窗口至 `64e24` JALR 邊界；解碼 BEQ、參數設定及 AUIPC，並沿用上面的三條 data instruction decoder。邊界只回報 target 與 registers，不執行 JALR 或 helper。指令必須與固定候選 bytes 完全一致；缺 fetch、mutation、unsupported PC 或 data byte unmapped 均 halt，已完成的先前步驟保留。taken BEQ 前往 `64ee0`，不屬此 subset，故在該處 halt；不聲稱模擬該路徑。caller 提供的 registers 和普通 byte-map 均是合成狀態，不處理 MMIO、alignment、fault 或並行行為。

`python -B -m unittest discover -s tests -p test_rf_tx_window_interpreter.py -v` 手編測試 taken/fallthrough，將 header 結果與既有 synthetic 單步模型比較，檢查 helper 參數及 target，並測缺 byte、各 byte mutation 和候選 image 身分。這是有限 host 模型，不是獨立硬體驗證。

這不是模擬器或真機觀察，不證明設備 resident、startup、呼叫可達、buffer 容量或初始化成功。
