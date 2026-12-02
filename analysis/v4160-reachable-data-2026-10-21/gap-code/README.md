# ID2966 V4.1.60：原始缺口中的條件程式碼

本報告只分析原始映像與既有 651 個配置的 ELF，不執行、模擬、編譯或修改目標。`proposal.json` 是可重算的機器提案，不是整合結果或可刷寫映像。

原始來源為 `exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800B，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。沿用已有原始啟動證據所採用的分析基址 `0x8000`。實體安裝與 resident ABI 未由此證明。

| 條件入口 | 實際選取區間（右端不含） | bytes | 指令 | 原始控制流的可觀察用途 |
|---|---|---:|---:|---|
| `10CE0` | `[10CE0,10D2E)` | 78 | 26 | 讀入參數所指 record 的 byte-length/pointer，逐項比較 type，將匹配的位置與長度寫回 a2/a3 指向處；不推定完整外部格式。 |
| `11266` | `[11266,11356)` | 240 | 88 | 依原 RAM 狀態與條件分支調整參數，保留 opaque slot 呼叫；末端 `11352` 真 tail 到已捕獲 `11252`。 |
| `114E2` | `[114E2,11544)` | 98 | 30 | 非零 a0 路徑保存 pointer/a1/a2、設 flag，呼叫已捕獲 `11356`；兩路最後都尾跳經 nominal `40058` slot 取得的值。 |
| `11544` | `[11544,119C8)` | 1156 | 374 | `LBU payload[2]`，無號範圍 `0..16`，以 17 項 relative32 表分派；保留 case 中狀態存取、callee 與 epilogue。 |

合計 **1572B、518 條指令、4 個不重疊實體區間**。最大的原缺口 `[114E2,119C8)` 的 1254B 全部是從上述兩個條件入口與已證表分支走訪到的指令，沒有內嵌資料或 padding 的證據。兩個必要 callee 共補 318B；`10D2E` 的額外 RET 與 `10D30` 的另一 prologue 未從 `10CE0` 達到，故其後 50B 不選取，也不稱為 padding。

## 可達性與界線

掃描目前 651 配置中的 **24025 條原始 code 指令**，沒有指向主缺口的 direct call/branch，也沒有相鄰、同暫存器 AUIPC/LOW 直接取主缺口位址。這個負面結果只涵蓋已捕獲程式碼及上述形式，沒有關閉任意間接別名。

原檔唯一完整 LE32 `0x11544` 位於 `0x1A678`。既有已捕獲 `12372/12376` 將其鄰近 base `1A674` 放入 a2，`12382` 透過 nominal `401B0` slot 間接呼叫。這證明資料位址作為參數傳遞，**沒有證明未知 callee 讀取 +4 或呼叫該值**。所以 `11544` 應保存為條件 entry fragment；不能把這段靜態圖稱為已觀察到的 resident callback 或賦予原始 C 函式簽章。原 23 個 canonical UND 不因本提案而自動閉合。

## 新引用與舊儲存體

機器提案逐條列出 **88 個 direct control relocation** 與 **36 組 own-HI/LOW**（34 RAM、1 既有表 RO、1 已有 `9508` code pointer），共預期 **160 個新語意 RELA**。每個控制位址都與原始指令 bits 獨立核對。19 個間接 call、1 個未知 slot tail 保留原指令及未知契約；另有 1 個已證有限表 JR、5 個 RET。normal-return 後續路徑屬條件 CFG，沒有執行證據。

新 direct 呼叫的 `110F8` 已在真 `.text.tsl9v4160.gatt_ingress_110f8` 366B 中；其 entry 只有 LOCAL label。選用同一 section 真 GLOBAL `__tsl9v4160_gatt_code_11252`（NOTYPE/size0，offset346）加 signed addend **−346** 精確回到 offset0 的已驗指令起點。不新增 alias、code view 或 bytes，也不把該 NOTYPE 改稱 FUNC。

`1156E` 的 17 項表位於 `[1A548,1A58C)`，68B，7 個不同目標。完整 index guard/raw/table delta/target 起點均在 `existing_fixed_table`；所有目標都落在本提案的新 code 指令起點。

表已在 **既有** `.rodata.tsl9v4160.observed_fragment_1a547` `[1A547,1A606)` 191B 中，原 OBJECT191、bytes、metadata、RELA 均保留。表 offset1，前綴1B、後綴122B；本輪不另配 RO、不改成零初值，不增加 ADD32/SUB32 或任何 table RELA。這是明示的 **原位址固定表契約**：表 base 與七個 case 必須維持各自 original VA，逐 word 驗 `(base + signed_delta) mod 2^32`。它不是 symbolic table closure，不能據此任意重排後輸出 BIN。

## 重播

從原 W 工作目錄執行：

```powershell
python -B apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py --check
```

`--check` 只讀原始映像、既有 actual ELF、已封存來源與三份 r2 靜態反組譯快照，重新導出提案並要求 `proposal.json` byte-exact；不呼叫 r2/編譯器/連結器或執行目標。原始第一次反組譯使用既有 radare2 的 `-n -a riscv -b32 -m0x8000` 與有界 `pdj/pDj`；快照內所有選定指令的位址、寬度及 raw bytes 均再與固定原檔核合。

沒有變更 native、D、原始映像或舊 seal，沒有產生 BIN。整合與平台依賴仍須由後續 actual artifact 審查處理。
