# V4.1.60 d468 witness provenance：離線、有界調查

本次只讀本機檔案、分析 bytes，未執行韌體、模擬器或硬體；未改 `src/` 或舊實驗。`verify.py` 將 BIN、正式 source、兩份 manifest、alias map 及原始 source 一次讀入記憶體，依固定 SHA-256 拒絕不符的快照；假設線性映射 BIN file offset = VA - 0x8000。這不是可信來源認證或完整 CFG。

## 指令與物件來源

固定參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`（76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）：

* `0xd468: 17 f5 ff 1f` = `auipc a0,0x1ffff`；`0xd46c: 03 55 85 af` = `lhu a0,-1288(a0)`；`0xd470: 82 80` = `ret`。AUIPC 使用自身 PC，`0xd468 + 0x1ffff000 - 0x508 = 0x2000bf60`。LHU 讀兩個 little-endian bytes，零擴展；數值地址偶數對齊。這些是指令語意，不代表實體記憶體存在或 volatile C 物件合法。
* `src/native/receive/state_leaf_reads.c:311` 是 inline-assembly/register 承載的正式重建，並非原始製造商 C 型別證據。`src/source-manifest.json` 記錄其來源 `experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c`，兩者固定 hash 相同；`src/source-build-manifest.json` 亦列出 curated unit。`src/compact-layout.json:42` 僅有 candidate alias `tsl9_events_external_d468` → `tsl9_state_leaf_entry_d468`，不建立 RAM 物件或其所有權。
* `experiments/v4160-d468-pic-feasibility-turn/leaf.c` 的 hidden extern `live_halfword` 與該實驗 linker 絕對符號是診斷 witness，非正式 source 的定義，也不是證明記憶體可用或授權作 guard。

## 局部引用和呼叫

整個 BIN 每兩 bytes 為候選起點，直接解碼 32-bit JAL（含 rd，不宣稱該起點確為指令）指向 d468：僅 `0x13a82: ef 90 7f 9e`，rd=ra。這個候選另有正式 `src/native/receive/state_events.c:1161` relocation 與 `experiments/tsl9-state-events/source-map-v1.json` 對照，因此是直接 call 的靜態證據。後續 `0x13a86: 83 47 91 02; 0x13a8a: 23 04 a1 02; 0x13a8e: 21 81` 分別讀 stack byte、將回傳低 byte 放入 `40(sp)`、將回傳右移 8；不推斷整個上層資料流。間接呼叫／函式指標未被排除，亦未證明執行可達或所有 callers。

同一 BIN 對每個半字起點只掃描相鄰 32-bit AUIPC/LUI + 同基址暫存器的標準 32-bit load/store，數值訪問範圍與 `[0x2000bf60,0x2000bf62)` 重疊者：

| PC | 原始 bytes | 候選存取 |
|---|---|---|
| 0xd450 | `17 f7 ff 1f 03 57 07 b1` | `auipc a4,0x1ffff; lhu a4,-1264(a4)`，讀 2 bytes |
| 0xd45c | `17 f7 ff 1f 23 12 f7 b0` | `auipc a4,0x1ffff; sh a5,-1276(a4)`，寫 2 bytes |
| 0xd468 | `17 f5 ff 1f 03 55 85 af` | `auipc a0,0x1ffff; lhu a0,-1288(a0)`，讀 2 bytes |

`src/native/receive/record_field_transitions.c:2622` 的重建顯示 d42a 根據輸入欄位算出 a5、與 d450 的半字比較；不同則 d45c 寫入 a5 低半字並跳轉，等同則到 d466 return。這是局部條件控制流，不代表該值在系統中永遠由此唯一寫入。每兩 bytes 的小端 32-bit literal 值 `0x2000bf60` 無候選；不含跨指令運算、GP-relative、壓縮 load/store、register 傳遞、間接指標、外部 ROM、其他映像或動態寫入。掃描可能將資料誤判指令，沒有完整 CFG／所有內部引用的保證。

## Reset 的數值初始化

同一 BIN `0x186aa..0x186f8` 的原 bytes 在 verifier 中完整固定。`0x186aa: 97 c1 fe 1f; 0x186ae: 93 81 61 95` 形成 GP `0x20004000`；`0x186de: 13 85 01 08` 設零起點 GP+128=`0x20004080`；`0x186e2: 97 45 ff 1f; 0x186e6: 93 85 65 27` 形成終點 `0x2000c958`；`0x186ee: 23 20 05 00` 是 `sw zero,0(a0)`，循環以 4 遞增。故假設 reset 路徑實際執行且記憶體模型成立，半字數值範圍位於其零初始化區間。詳見 `experiments/tsl9-v4160-startup/src/startup.c` 和其 README；不能由此證明實體 RAM、後續狀態、啟動必然完成或 C provenance。

## 重播與限制

```
python -B experiments/v4160-d468-witness-provenance-turn/verify.py
python -OB experiments/v4160-d468-witness-provenance-turn/verify.py
```

兩者均印 `passed: false`、exit 1，因實體物件與完整控制／資料流未成立；不是測試崩潰。leaf 的 opcode、目的暫存器、位移及 ret 和 reset bytes 均有真正的 in-memory bit flip，要求確切對應 guard 拒絕；guard 使用顯式例外而非 `assert`，故 `-O` 仍生效。掃描結果可由程式完整印出。這些有限負例不是通用對抗測試，不建立可安全讀取的 volatile 物件，也不授權 guard。
