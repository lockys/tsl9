# 原廠 APP 的 1A6A0 carrier：有界靜態追查

## 身分及重播

固定 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，檔案 offset 0 對應 APP PC 0x8000。離線重播：

```sh
python scripts/scan-carrier-1a6a0.py
python -m unittest discover -s tests -p test_carrier_1a6a0_scan.py
```

掃描每個半字對齊位置的相鄰 32-bit AUIPC/LUI + ADDI 或標準整數 load，以相同非零暫存器相接、含 signed immediate，篩出計算位址落在 `[0x1a6a0,0x1a6b8)` 的候選；另逐 byte 搜尋該區間 32-bit little-endian 絕對位址。不是反組譯器或指令邊界證明，也未覆蓋 compressed、跨指令、間接、索引、其他映像或動態引用。掃描涵蓋所有 APP bytes，包括資料，故候選須獨立驗證。

## 結果與交叉證據

唯一相鄰配對候選為 `0x1451c` AUIPC / `0x14520` ADDI，計算出 `0x1a6a4`；無匹配絕對位址 literal。原廠 bytes `1767000013078718` 與既有 `src/native/receive/ota_dispatch_144f8.inc` 的反組譯一致：先讀 index、與 4 比較並對大於 4 分支，之後形成基址、index 乘 4、讀 word、加基址並跳轉。因此靜態上它是五個相對跳轉表項的讀者（不是執行證明）。原廠五個 signed LE32 值相對 `0x1a6a4` 指向 `0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748`；測試核對原廠指令與表。表只覆蓋 carrier 後 20 bytes，前四 bytes `[0x1a6a0,0x1a6a4)` 在原廠是零，未證明其用途或歸屬。

另見 `experiments/tsl9-APP-residual-access-audit/verify-v1.py`：`0xcf4e` 基址 `0x1a078`，`0xcf5a` 讀取 `base + 16*mode + nibble`；其保守範圍 `[0x1a078,0x1b078)` 包含本 carrier，但 mode 的實際可達性未證明，不能宣稱實際讀取 carrier。該間接讀不會被本次相鄰配對掃描找到。

`analysis/round22/events/native-evidence.json` 另有不同 table 例項將這些地址視為條目；其載列 bytes 與上述固定原廠 APP 在此位置的 bytes 不符，不能用它推導此處表內容或讀者。

未因相鄰零字節與完整使用範圍尚不明而重命名或修改 carrier，未輸出重建映像，未執行目標、刷寫或接觸硬體。要安全具名重建，仍須處理前四 bytes 的來源／使用及其他間接讀者、表項鏈結與完整映像比對；不能把有界掃描零結果視為全域無引用。
