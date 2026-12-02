# V4.1.60 d472 靜態 provenance（turn 8）

只讀本地 pinned 參考 BIN 和 formal source；沒有執行目標、連接硬體、推論 RAM 實際值或初始化。參考檔是本地證據，不是外部來源或獨立真實性認證。

* BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
* 假設檔案 offset 0 線性對應 RV32 位址 `0x8000`，範圍 `[0x8000,0x1ac00)`；這是分析座標假設，不證明載入映射。位址計算採 32-bit wrap。
* `probe.py` 也固定三個讀取的 formal source SHA-256，記錄在 `SOURCES`；identity 不符即失敗。來源不是機器碼的獨立證明。

## 解碼證據

小端 RV32 指令欄位直接從 BIN 提取；以下是靜態位址而非動態訪問紀錄。

| PC / bytes | 解碼及推論 |
|---|---|
| d468 `17f5ff1f 035585af 8280` | AUIPC a0,0x1ffff；LHU a0,-1288(a0)；C.JR ra。有效位址 `0x2000bf60`。 |
| d472 `17f5ff1f 035505af 8280` | AUIPC a0,0x1ffff；LHU a0,-1296(a0)；C.JR ra。有效位址 `(0xd472+0x1ffff000-1296) mod 2^32 = 0x2000bf62`；若這段被執行，指令要求讀無號半字並返回 a0，並不證明讀取成功或內容。 |
| d412 `17f7ff1f 035707b5` | AUIPC a4；LHU a4,-1200(a4)，有效位址 bf62。 |
| d41e `17f7ff1f 2312f7b4` | AUIPC a4；SH a5,-1212(a4)，有效位址 bf62。 |
| 13a54 `ef90ffa1` | JAL ra 的 signed immediate 解析到 d472；返回位址 13a58。 |
| 146c2 `ef801fdb` | JAL ra 的 signed immediate 解析到 d472；返回位址 146c6。 |

在 d406 起的固定窗口，LBU 從 a0+6、a0+5 取值，相加並右移一位；d412 讀 bf62，d41a 比較，d41e 的寫入在不相等分支的落空路徑上，之後 d426 JAL x0 指向 13c4e。這是局部靜態控制流，不證明入口、可達性、輸入或指標有效，也不宣稱完整函式邊界。d468、d472 的形式 source 是 `src/native/receive/state_leaf_reads.c` 的相應命名片段；`src/native/receive/state_events.c` 在 13a54 處有對 d472 的 relocation；`src/native/receive/ota_dispatch_146ac.inc` 有呼叫 d472 的 dispatcher continuation。這些 source 表達的是重建意圖，實際呼叫目標以上述 BIN 位元解碼為依據，不是 runtime caller 證明。

## 有限掃描與邊界

全映射範圍以每半字偏移嘗試相鄰 AUIPC + load/store/OP-IMM/JALR（同一非零 base register）計算 bf62，命中 d412、d41e、d472；另掃描相鄰 LUI + LHU/SH（LUI.rd 非零且等於 consumer.rs1），命中零筆。LUI 的 upper 及 consumer 的 12-bit offset 均按有號值計算，與 PC 無關並作 32-bit wrap。以每半字嘗試 JAL 到 d472，命中 13a54、146c2；以每 byte 嘗試 little-endian literal `0x2000bf62`，零命中。二／四／八 byte 候選必須完全落在範圍中。掃描結果可包含資料或非指令邊界，亦不涵蓋非相鄰序列、其他地址形成方式、壓縮跳轉、間接呼叫、其他映射、其他 image 或 runtime 修改；零命中絕非全程完整。JSON 分別以 `auipc_consumer`、`lui_halfword` 報告；每個 xref 條目為 `[PC, opcode, funct3, upper.rd, bits11_7, bits24_20]`；最後兩欄對 store/load 可是 immediate bits，不一律是寄存器。

## 驗證

```
python experiments/v4160-d472-static-provenance-turn8/probe.py
python -O experiments/v4160-d472-static-provenance-turn8/probe.py
python experiments/v4160-d472-static-provenance-turn8/test_probe.py
python -O experiments/v4160-d472-static-provenance-turn8/test_probe.py
```

測試真實參考位元組每個固定窗口 byte mutation、每個 source 的 byte mutation 與精確 identity guard，新增直接構造的 LUI 正負 immediate、load/store、register mismatch、截斷、錯誤 opcode/funct、wrap 與掃描命中，另檢查 AUIPC、literal mutation、mapping、PC、target 和 subprocess 失敗訊息與 exit 1。guard 使用明確例外而非 assert，因此 `-O` 不取消；掃描檢查成功時 JSON 為 `bounded_scan_checks_passed: true`、`passed: false`，並附限制說明，CLI 仍 exit 1。輸入或檢查錯誤時 JSON 的兩個欄位均為 false，CLI exit 1。測試只在記憶體改副本，不改 BIN、src 或舊檔。
