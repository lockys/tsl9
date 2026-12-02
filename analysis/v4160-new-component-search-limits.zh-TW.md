# V4.1.60 未解析元件搜尋：未達成報告

## 結論

本次**未找到並完整靜態逆向一個可確認先前未解析的小型元件**。以下記錄一個被排除的候選及來源核對；不能把它當作新的元件逆向成果，也沒有以檔案雜湊測試冒充元件行為測試。沒有操作硬體、執行目標韌體或修改其他檔案。

## 來源與座標

- 檔案：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes。
- SHA-256：`0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
- 下述應用程式位址以檔案映射起點 `0x8000` 換算；不代表此檔含有起點之前的 boot/ROM。它是本地 decoded 檔，hash 本身不證明供應鏈或裝置來源。

## 被排除的候選：四 bytes `0x1a69c..0x1a6a0`

實際檔案 offset `[0x1269c,0x126a0)` 是 `31 32 33 34`，區段 SHA-256 `03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4`。該四 bytes 可按 ASCII 顯示為 `1234`，但此觀察不證明用途、認證功能或實際運行時內容。

排除原因：`analysis/v4160-exclusion-inventory.md` 已辨識這個不透明資料視窗及相同區段 hash；`src/native/startup/settings_defaults.c` 的 `0x1318a..0x131b6` 已記錄該位址作為參數、長度為 4 的間接呼叫序列。這雖然仍留下被呼叫 provider 的實際語意未知，並不符合本次要求的「先前確實未解析的新元件」。沒有以已知資料換名聲稱新發現。

檢查既有分析包括 `FEATURE-COVERAGE.md`、`analysis/next-inputs-after-round82.md`、`analysis/v4160-exclusion-inventory.md`，以及 `analysis/` 與 `src/native/` 對 `1a69c` 的文字搜尋。這是候選導向的有限搜尋，不是整個儲存庫所有元件已解析的證明。

## 離線正負核對

以下只測試身分／突變偵測，**不是韌體或元件功能測試**。以 Python `hashlib.sha256` 讀入原檔，確認長度、完整檔 hash 與上列區段 bytes／hash；正向結果均符合。複製到記憶體的 bytearray 後，對 offset `0x1269c` XOR 1；其完整檔 hash 不等於固定 hash（負向通過）。原檔未被修改。可重算：

```python
from pathlib import Path
from hashlib import sha256
p = Path('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin')
b = p.read_bytes()
h = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
assert len(b) == 76800 and sha256(b).hexdigest() == h
s = b[0x1a69c-0x8000:0x1a6a0-0x8000]
assert s == bytes.fromhex('31323334')
assert sha256(s).hexdigest() == '03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4'
m = bytearray(b); m[0x1a69c-0x8000] ^= 1
assert sha256(m).hexdigest() != h
```

## 尚缺與工具限制

仍需找到可由原始機器碼明確界定、且既有報告和函式語意均未覆蓋的候選，然後獨立追蹤完整控制／資料流、設計真實行為正負測試。已列出的四 bytes 的實際用途與間接 provider 語意也仍未知。沒有 REA MCP 工具，shell 中亦沒有 `rea` 可執行檔；未安裝套件、變更註冊或使用網路。上述是一般檔案工具結果，不是 REA Evidence。結果不構成硬體、OTA 或可燒錄安全性證明。
