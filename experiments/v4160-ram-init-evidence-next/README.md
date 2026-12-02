# v4.1.60 APP reset RAM 初始化：局部靜態證據

**結論：可能涵蓋，條件是這段 APP reset 指令實際從名目位址執行且正常完成。** 在下列固定映射與無中斷／故障等假設下，清零迴圈寫入 `[0x20004080, 0x2000c958)`，包含 `0x2000bee7` 和 `0x2000bef6..0x2000bef7`。前者在字組 `[0x2000bee4,0x2000bee8)`，後兩者在 `[0x2000bef4,0x2000bef8)`。這不是實機觀察，也不是全域 writer 分析或最終值保證。

## 原始證據與位址

原始 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。僅假設 file offset 0 映射至 APP `0x8000`，不是證明硬體開機映射。`check.py` 驗證整個 BIN 的 hash 和完整的 `[0x186aa,0x186f8)` 原始指令 bytes，並解碼 entry 與 PC-relative 位址對；語意對照既有原始反組譯 `analysis/v4160-reset-memory-2026-10-21/source-review/readme.zh-TW.md`。

- `0x8000` 的 JAL x0 → `0x186aa`；`0x186aa` AUIPC/ADDI → GP `0x20004000`，`0x186b2` AUIPC/ADDI → SP `0x20010000`。此為 APP 入口／軟體設置，不證明硬體 reset vector 或實際 stack 使用範圍。
- `0x186ba..0x186de`：來源 `0x1ab60`，目的 GP 到 GP+128；unsigned guard、LW `0x186ce`、SW `0x186d2`、每次加 4、branch `0x186da`。正常執行的複製區間為來源 `[0x1ab60,0x1abe0)`，目的 `[0x20004000,0x20004080)`，不包含所問地址。
- `0x186de` 設 A0=GP+128；`0x186e2`/`0x186e6` 設 A1=`0x2000c958`；`0x186ea` unsigned A0>=A1 則跳過。否則 `0x186ee` SW x0,0(A0)，`0x186f2` A0+=4，`0x186f4` unsigned A0<A1 返回 `0x186ee`。以上述 GP 不被改變、寫入成功且流程不被干擾計算，區間對齊且終點排除。

此結果不涵蓋 reset 前的 boot／resident、真實記憶體映射、硬體是否接受每筆寫入、例外或非同步修改、後續程式的覆寫；亦未追查全系統其他 writer。即使進入 `0x8000`，也不能僅憑靜態 bytes 證明實際跑完全程。

## 重現

在本目錄執行 Python 3：

```
python check.py
python -m unittest -v
python -O -m unittest -v
```

測試分離驗證：無關末尾 byte 與截斷資料由原本的整 BIN pin 拒絕；其他負向測試只在測試作用域臨時配對修改後的 hash，檢查 entry 和 prefix 每一 byte 的 witness 拒絕。四組 AUIPC/ADDI 各自對 opcode／operand 和立即數作修改，並僅在測試作用域配對修改後 prefix，以獨立檢驗解碼器的 operand 與計算位址拒絕。正常 `inspect` 的 pin 沒有更改。這不是處理任意 BIN 的完整 RISC-V 模擬器。沒有執行固件或連接設備。
