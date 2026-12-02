# 0x40000 與 0x4004c：原廠映像交叉見證

在 repo 根目錄離線執行：

```sh
python experiments/tsl9-slot-4004c-callsite-audit/audit.py
python experiments/tsl9-slot-4004c-callsite-audit/test_audit.py
```

工具固定驗證 ID2966 V4.1.60 decoded BIN 的完整 SHA-256，直接核對兩個既有 dispatcher 指令記錄與原廠 BIN，並重用 `tsl9-memory-rom-contract/verify-v1.py` 的 reset 解碼。測試包含原始輸入、修改及截斷映像、個別指令視窗修改及截斷。這是把既有分散證據接至同一固定輸入，並非新發現函式實作。

* 映像依既有裝載座標只涵蓋 `[0x8000,0x1ac00)`；reset 在 `0x18730` 的 JAL（rd=zero）直接跳至 `0x40000`，不是對 `0x4004c` 的直接呼叫。
* `0x1494c` 視窗的 `lui`／`c.lw` 從數值位址 `0x4004c` 取 word，透過該 word 間接呼叫；呼叫前設定 `a0=sp+51`、`a1=s0+2`，此視窗未建立 `a2`。
* `0x14b08` 視窗以相同方式呼叫，呼叫前 `a0=word[gp+96]`、`a1=s0`、`a2=256`。這兩處局部暫存器證據與記憶體複製用途相容，但不能單憑此認定 memcpy 或完整 ABI。
* 此 APP reset 複製來源 `[0x1ab60,0x1abe0)`，目的從 `0x20004000` 開始；這是 APP initializer，與上述 slot 的數值位址不同。複製後的內容和實際 slot 值仍取決於啟動及後續覆寫。

`0x40000` / `0x4004c` 均在這份 APP 映像之外；這個事實本身不證明它們屬於 ROM、Flash 或任何特定 SDK。slot 的內容、callee、整體呼叫慣例、所有權及執行路徑仍未知。既有候選 SDK 類比與兩版本 initializer 證據見 `experiments/tsl9-memory-rom-contract/initializer-audit.md` 和 `experiments/tsl9-memory-rom-contract/verify-v1.py`。需同版已取得的對應 resident 映像或其他可靠所有權／ABI 證據才能進一步縮小未知；不可把候選位址填成實作。

無 REA 工具連接；本分析使用本地 Python 與既有指令解碼，不包含 REA 證據。不執行目標、不操作硬體、不產生韌體或刷寫；以上不足以證明可燒錄。
