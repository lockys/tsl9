# 固定原廠影像的 0x4004C 載入模式調查

在 repo 根目錄離線重現：

```sh
python -B experiments/tsl9-slot-4004c-raw-scan/scan.py
python -B experiments/tsl9-slot-4004c-raw-scan/test_scan.py
```

掃描固定 SHA-256 的 BOOT ID2580 (`650cbb62…e8162bb`, `[1000,4000)`) 與 APP ID2966 (`0ee64183…632fb667`, `[8000,1ac00)`)。逐半字節位址檢查標準 RISC-V `LUI`，並尋找其後最多 16 bytes 間隔的 `LW`／`C.LW`：base register 相同、LUI 高位加載入位移數值為 `4004C`。輸出每項 raw bytes、兩個位址及暫存器；不是由反組譯文字搜尋。散列不符即拒絕，亦不填補缺失映像。

觀察：BOOT 有 4 個候選配對，APP 有 49 個。APP 在 `1432E` 的同一 LUI 配對兩次載入 `14332`、`14342`，後者中間跨越 16 bytes；APP `14950`、`14B12` 與既有 `experiments/tsl9-slot-4004c-callsite-audit/` 的兩處獨立呼叫視窗一致。這些是候選載入**配對數**，不是呼叫數或 ABI 清單。

這是整個兩檔範圍的**特定語法模式**搜尋，非所有 callsites 的證明：半字對齊可能落在資料或指令中間；間隔中的分支、暫存器覆寫與可達性未分析；一次 LUI 可被多次配對。其他位址形成方式、超過間距的載入、重用 base（例如 BOOT `1C6E` 的 fresh load）、間接別名、動態載入與其他映像均可能遺漏。不可將候選自動當作 slot 真實存取、間接呼叫或實際參數。對已知視窗 ABI 與限制，參見既有 callsite audit 和 `analysis/boot2580-uid-helper-2026-10-21/source/README.md`。

既有 `analysis/resident-copy-reference-2026-10-21/version-audit/README.md` 的 V1.31 公開候選描述 copy body，但未證明它是原機的 resident；原始 slot word、所有權與 ABI 仍未知。靜態模式與候選對照不能證明 provider 身分或記憶體語義。下一步需以控制流、暫存器來源和呼叫後用途逐一審核候選，並另尋同版 resident 身分證據。

負向測試覆蓋影像突變／截斷、錯誤 base/offset/opcode、截斷指令、超出間距，以及故意包含暫存器覆寫的假陽性；後者確認掃描器不虛稱資料流證明。無 REA 工具連接，本次為本地 Python 原始位元組分析，非 REA Evidence。不執行目標、不訪網、不操作硬體、不刷寫。
