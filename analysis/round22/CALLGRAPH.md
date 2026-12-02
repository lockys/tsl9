# 免打擾資料流索引

此圖是已證明來源路徑的閱讀索引。條件、狀態值與各分支仍以連結中的指令證據為準，不表示每條箭頭都在同一次執行發生。

```mermaid
flowchart TD
 APK["APK 免打擾操作"] --> A1["BLE A1 →17048"]
 A1 --> CORE["准入81AA / 狀態gp364 / 回饋9770"]
 CORE --> TASK["ROM排程與170E2"]
 TASK --> MODE["A212 模式分派"]
 MODE --> P1["模式1 A128"]
 P1 --> PEND["BF0C 待處理值"]
 P1 --> REC["CEBA → BF34記錄"]
 PEND --> RX["B5BA原始觀察 → BC1A修改"]
 REC --> RX229["0x229 → CD3A /19D10查表"]
 RX --> TX["12864傳輸准入"]
 RX229 --> TX
 MODE --> PM["其他模式 BFB4 /1049A清理"]
 PM --> RXM["0x21C /189 /68C /3A1 等接收支路"]
 RXM --> TX
 EVT["E0AA與EA36事件"] --> DIS["1651A：所有匹配設定"]
 DIS --> ACT["15378：253葉節點"]
 ACT --> A1
 ACT --> SHARED["其他已證明動作／狀態依賴"]
 CFG["A3 /AB /B9 設定與DF44重設"] --> DIS
 CFG --> ACT
 SPEED["0x257 →1013A速度狀態"] --> EVT
 GATE["0x678、0x334及相關getter來源"] --> P1
 GATE --> RX
 TX --> EX["CAN/SPI與外部ROM/MMIO邊界"]
```

機器可核對的實際位址、來源與依賴在 [callgraph.json](callgraph.json)；事件完整分支在 [events ASM](events/DISASSEMBLY.asm.txt)，設定／回報在 [config-report ASM](config-report/DISASSEMBLY.asm.txt)，接收狀態來源在 [README](README.md) 的分批索引。
