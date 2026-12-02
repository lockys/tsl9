# RF TX completion：slot 0x4005c 的條件式 ABI

此處只選 [九個 indirect calls](../experiments/tsl9-original-RF-tx-path/indirect-targets.zh-TW.md) 中的 `0x17406`，不是把整個 resident 綁到 APP。原始 APP 與公開 SDK 是不同來源，**不是裝置擷取**。

## 固定來源與呼叫

檢查器固定 APP（基址 `0x8000`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）及 V1.31 SDK carrier（基址 `0x40000`，191078 bytes，SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`），路徑見檢查器。APP 原始 `0x173ee..0x17442`、SDK slot `0x4005c..0x40060`、候選 `0x439a8..0x43a14` 及其 clear-event helper `0x4358a..0x435ce` 均逐 byte 固定。

APP `173ee` 的 `lui a5,0x40` 與 `173f2` 的 `lw a5,92(a5)` 讀取當時 `[0x4005c]`；在 `17406` 的 `c.jalr a5` 之前不改寫 a5。`173fa` 保存進入時 a0 到 s0，`173fc` 設 a1=2，`173fe/17402` 從 `[0x2000c7a0]` 做 LBU 到 a0。因此呼叫參數是當時 byte 的零擴展值與 event mask 2，並非固定 task ID。link 為 `0x17408`。

SDK slot 的小端 bytes `a8 39 04 00` 值為 `0x439a8`，指向同一 carrier 的候選 `tmos_stop_task`。只有**假設**執行時 slot、body、ISA 和所需 RAM/其他相依與候選一致，才可將此呼叫解釋為 stop-task(task ID, event 2)。[既有候選分析](../experiments/tsl9-resident-message-queue/README.md) 指出其查詢 task/event timer，找到則清節點 event，之後呼叫 clear-event；lookup 找到/未找到分別返回 0/6，並忽略 clear-event 的回值。這依賴合法且穩定、可終止的 timer 鏈表及 helper 狀態；檢查器不證明這些或執行語意。timer lookup 位於條件式 RAM，並非由本次視窗獨立驗證其映射。

## 返回流與限制

若該候選及其 helper 正常返回、保存 link、s0、stack 等所需 ABI 狀態，控制才回到 `17408`。APP 從這裡繼續執行狀態寫入；它沒有讀取候選 a0 回值來分支。後續可能進入另一個 RAM callback tail，其目的和是否返回仍未解。反之即便 SDK slot 本身固定，也不能推論已安裝 slot、呼叫一定返回、實機事件狀態或 callback。這不是完整 CFG／路徑可行性證明，未變更 CFG 的 fail-closed 政策，未運行目標、模擬 ISA 或使用硬體。

## 重現與範圍

```
python scripts/verify-rf-tx-slot-4005c.py
python -m unittest discover -s tests -p test_rf_tx_slot_4005c.py -v
```

檢查器固定兩份完整檔案的長度、hash 和所列原始 bytes；它不是反組譯器或語意／綁定證明。負向測試獨立於整檔 hash 對每個所選 byte 翻轉一個 bit，並測截短和視窗外 hash 變更；不涵蓋所有 bit 或所有可能變異。
