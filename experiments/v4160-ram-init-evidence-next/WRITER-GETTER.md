# 離線 writer／getter 組合

`test_writer_getter_composition.py` 使用現有 `writer_af96.py`、`writer_b364.py`，及 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`。固定大小 76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；writer 與 getter 均檢查原始 BIN 身分。

獨立 getter 有限模型逐欄位解碼與檢查 AUIPC、LBU/LHU、壓縮 RET：

| getter | load | 合成 RAM 地址 | writer |
|---|---|---|---|
| `0xab72` | `lbu a0,885(a0)` | `0x2000bee7` | `0xaf96` slice |
| `0xb3da` | `lhu a0,-1252(a0)` | `0x2000bef6` | `0xb364` slice |

每例比較 writer 前、後 getter，以及 writer 和後續 getter 的有序存取；期望由原始輸入與位元公式獨立計算，不依賴 writer oracle。涵蓋相等及不等分支、來源與目標重疊、32-bit 來源地址換回、byte 值範圍、缺失資料及呼叫者 RAM 不變。RAM 為顯式提供的 byte map；封裝在執行前拒絕所有越界資料，LHU 小端讀取。所有 getter 指令每一位直接變造並測試 decoder 拒絕，另測整檔身分及指令截斷。

halfword 測試分別變化 source byte6 的高兩位四種組合及邊界、byte7 八個單 bit、byte8 的 bit0 與其他 bit，並對相等／不等分支明確斷言。各個 halfword alias 以全零構造相等，再只改不重疊來源構造不等；這些是符合重疊限制的特定配置，而非所有可能狀態。byte writer 的來源若恰為目標，舊值與來源同一 byte；相等僅可能在 byte 為零時成立，另以 16 覆蓋不等分支。

交錯例子人工假設兩組 writer／getter 依次作用於同一合成 byte map：先 byte writer/getter，再檢查 halfword getter，接著 halfword writer/getter，最後檢查 byte getter；逐項檢查有序存取及另一目標不變。這只證明所選無交叉別名配置下的模型結果，不推論真實排程或其他中間副作用。

執行（在本目錄）：

```text
python -B test_writer_getter_composition.py
python -B -O test_writer_getter_composition.py
```

這是人工安排的順序組合：writer 碰到現有模型邊界即停止，再對其輸出 RAM 呼叫 getter。特別是 `0xb364` 不等分支在跳往 `0x13c4e` 前停止；未執行 provider 或後續程式碼。此測試不證明實際呼叫鏈、可達性、初始化、硬體記憶體或實機行為。
