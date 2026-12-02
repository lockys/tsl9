# TX `0x8b14` payload：原始映像靜態追查

## 結論與限制

**尚未證實可達，也未證實不可達。** 上輪反例要求正常進入 `0x8a56` 時 payload `a2=0x8b14`、長度 `a3=1`，並通過 admission；且目標須能把該程式位址作資料讀取。原始指令將 `a2` 存入 `s1`（`0x8a72: b2 84`），`a3` 存入 `s0`（`0x8a70: 36 84`），`0x8b08` 將索引清零，`0x8b52` 使用 `s1+a1`。入口只對 `a3 > 0x40f` 直接返回，**沒有在此入口檢查 payload 位址**。這不是 admission 必然成功或 code flash 可讀的證明。

直接 tail 路徑 `0x13e98..0x13eac` 具有更強的局部限制：保存參數後，`0x13ea0` 在 `a2==0` 時到 `0x13ea4`，否則 `0x13ea2` 僅在 `a3!=0` 時轉往 `0x13b4c`；落到 `0x13eac` 的條件是 `a2==0 || a3==0`，然後原值恢復並跳往 `0x8a56`。因此此**特定直接邊**不能同時傳入 `0x8b14` 和長度 1；這不是對所有邊或所有內部入口的證明。

`0x13b4c` 的另一條路徑先以長度呼叫 `0x40070` 指向的動態函式，非零返回值存入 `s0`；`0x13b76` 呼叫 `0x4004c` 指向的動態函式後，`0x13b7c` 將 `s0` 傳作 `a2`，`0x13b80` 呼叫 TX。`0x9b8e` 同樣從 `0x40070` 請求 `0x402` bytes，非零結果存入 `s0`，在 `0x9bd8` 傳給 TX，長度為 `0x402`。這兩個 callsite 的 pointer 是動態返回值，**並未由本次證據限制到 RAM 或排除 0x8b14**；即便一般名稱暗示 allocator 也不能代替範圍證據。中途動態呼叫、ABI、別名及可達性皆需另證。

另外固定 bytes 顯示 `0x8368` 傳入 `a2=sp+4`，`0x841c` 傳入 `a2=sp`，`0x135a8` 傳入 `a2=sp+20`；各自是否排除 `0x8b14` 仍依賴實際 SP 的可證範圍和完整前序，而不能只因它們是 stack-relative 就宣稱排除。其餘 `0x13b30`、`0x13c2e`、`0x14738` 目前僅列為直接邊，pointer 來源和長度範圍未閉合。前述相鄰指令語意亦可對照 `analysis/v4160-ota-handler-layout-2026-10-22/reply-review/consumer-llvm.txt`；該歷史 listing 是 address-witness ELF，並非此次原始檔反組譯。腳本輸出的原始 bytes 和全檔雜湊用於核對，不能把歷史 listing 獨立性誇大。

## 固定映像與直接邊搜尋

使用 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長度 76800，基址 `0x8000`，完整 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；這識別本機標示的 decoded 檔，不單獨認證取得來源。全檔每個半字偏移解碼 RV32 C.J/C.JAL 及 JAL 的立即數，落在 `0x8a56` 的原始編碼共九筆：

| PC | 類型 | pointer 證據 |
|---|---|---|
| `8368`, `841c` | C.JAL | 分別 SP+4、SP |
| `9be0` | JAL ra | `0x40070` 動態返回值 |
| `135a8` | JAL ra | SP+20 |
| `13b30` | JAL ra | 未閉合 |
| `13b80` | JAL ra | `0x40070` 動態返回值 |
| `13c2e` | JAL ra | 未閉合 |
| `13eac` | JAL x0 | 原 a2；本直接邊 a2 或 a3 為零 |
| `14738` | JAL ra | 未閉合 |

這是 raw sweep：包含資料與重疊指令的可能假陽性，不是控制流可達性；不涵蓋 JALR、AUIPC/JALR、指標表、resident、其他映像或直接跳入函式中間。九筆與先前獨立記錄的已知邊一致，不表示不存在其他動態入口。內部指令與 caller 均受相同整檔雜湊固定；腳本輸出各邊前 16 bytes 供複查。

## 重現及突變控制

```sh
python scripts/audit-tx-pointer.py firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
python -m unittest discover -s tests -p test_tx_pointer_audit.py -v
```

測試對九個實際轉移各翻轉一個 immediate bit，確認原始檔雜湊拒絕且 raw 掃描不再把該 PC 列為目標；另突變入口、pointer 保存、索引清零、讀取及兩個來源指令，確認整檔雜湊拒絕，並測試截短。這是實際 byte 的**靜態**突變，不是修改影像後執行，也不是以更新後 hash 驗證語意分析器可識別所有錯誤。未涵蓋所有突變。

下一步需對未閉合 callsites 反向追蹤與動態 slot 實際實作者／返回值、startup SP 範圍、admission 前提及 memory map；同時核查間接／中途入口。未執行韌體、OTA 或刷寫，沒有硬體相容性或可刷寫聲明。
