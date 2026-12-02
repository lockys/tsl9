# v4.1.60 緊接 AUIPC/store 有限語法掃描

離線讀取 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，要求長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，不符即失敗。假設檔案 offset 0 映射至 PC `0x8000`，不證明實際映射。掃描每個 16-bit 對齊 offset，只讀完整 8 bytes；little-endian 解碼 AUIPC，後面緊接 32-bit RV32 SB/SH/SW，store rs1 必須等於非零 AUIPC rd（x0 不保存結果）。S-immediate 的兩段合併後作 12-bit sign extension；AUIPC upper 與 PC、store immediate 相加依 32-bit wrap。byte 範圍以半開區間表示，跨 2^32 時拆段。比對 `[0x2000bee7,0x2000bee8)`、`[0x2000bef6,0x2000bef8)`；即使只有部分 byte 重疊也報告。未要求自然對齊或推論硬體是否接受 misaligned store。

固定 BIN 掃描結果（指令字為 little-endian 解碼後數值）：

| offset | AUIPC PC | AUIPC bytes | store PC | store bytes | 操作 | store 半開範圍 | 交集 |
|---|---|---|---|---|---|---|---|
| 0x2f96 | 0xaf96 | `97 17 00 20` | 0xaf9a | `a3 88 c7 f4` | sb x12, -175(x15) | [0x2000bee7,0x2000bee8) | [0x2000bee7,0x2000bee8) |
| 0x3364 | 0xb364 | `17 17 00 20` | 0xb368 | `23 19 f7 b8` | sh x15, -1134(x14) | [0x2000bef6,0x2000bef8) | [0x2000bef6,0x2000bef8) |

先前列出的 offset `0x33c4` store 從 `0x2000bef8` 開始，恰為排除端點，因此不再命中。

這是語法命中，不證明指令邊界、可達性、執行、寫入值或全 writer：資料和其他指令中間的半字可能誤當指令。非緊接配對、GP 多指令、壓縮 store、間接定址及其他寫入方式都不涵蓋；沒有命中也不能排除它們。

在此目錄執行（Python 3 標準庫；避免產生額外檔案）：

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_store_pair_scan
PYTHONDONTWRITEBYTECODE=1 python -O -m unittest -v test_store_pair_scan
PYTHONDONTWRITEBYTECODE=1 python store_pair_scan.py
```

測試包含合成正負例、立即數極值、半字對齊、資料假陽性、非緊接不涵蓋、端點排除與跨端點 byte 交集、32-bit wrap 與 pin 失敗。未連接設備。
