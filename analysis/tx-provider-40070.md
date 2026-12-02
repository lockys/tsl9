# TX provider `[0x40070]`：原 APP 與公開 resident 候選交叉核對

## 結論與邊界

原 APP 的使用方式強烈呈現配置器形狀；保存的公開 SDK 候選 slot 15 是 `tmos_msg_allocate`，但**沒有證明 TSL9 安裝的 slot 內容、候選 ROM 版本或執行時 RAM 映射與之相同**。因此仍不能由現有證據排除返回 `0x8b14`，也不能宣稱它實際可能由已安裝 provider 返回。這是兩者之間缺失證據，不是硬體觀測。沒有刷寫、運行韌體或連接裝置。

## 固定輸入及交叉證據

- 原 APP：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，基址 `0x8000`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
- **不同來源、非裝置擷取**：`analysis/wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin`，基址 `0x40000`，191078 bytes，SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`。其中 `0x40070` 四 byte 為 `36 02 00 20`，小端值 `0x20000236`；候選配置本體 86 bytes 位於 carrier `0x404a6..0x404fc`，依保存的條件式複製映射對應 RAM `0x20000236..0x2000028c`。映射本身不是裝置 resident 證明。參照 `experiments/tsl9-resident-message-api/evidence-v1.json` 及 `analysis/resident-copy-reference-2026-10-21/source/contract.json`。
- `13f66 → 13b4c`：固定入口送出長度 1；`13b68` 間接呼叫後，零返回走退出，非零值保存在 `s0`，傳給 `[0x4004c]` 後在 `13b80` 傳入 TX。此結論依賴後續 provider 正常返回、保留 `s0`/frame 等條件，詳見 `analysis/tx-dynamic-path-13f66.md`。
- `9b8e..9c0a`：請求 `0x402`，零返回退出，非零返回供寫入頁號及 copy，`9be0` 呼叫 TX，之後經 `[0x40068]`；見 `analysis/ota-replies-2026-10-24/README.md`。此路徑的長度與前者不同；不能把其額外 TX 條件直接移植到長度 1 的路徑。
- 另見原 APP `9410..9454`：先對舊非零指標呼叫 `[0x40068]`，清狀態後以 `6 ×` 當時 S0 尾跳 `[0x40070]`（`analysis/record-program-2026-10-23/README.md`）。這些使用形狀支持候選語義，但不是身份證明，也不證明跨 opaque 呼叫的暫存器保存。

## 候選能否限定返回範圍？

公開候選的非零長度路徑使用 heap helper，成功時對底層返回加 8；其他細節及零長度分支見 `experiments/tsl9-resident-message-api/README.md`。候選 heap 初始化使用設定中的 `MEMAddr`/`MEMLen`，且本身不驗證物理 RAM 或所有權（`experiments/tsl9-resident-heap-initialization/README.md`）。因此即使**假設**候選就是實際 provider，仍需證明實際設定、初始化、heap 串列及呼叫期間完整性才能推導有效返回範圍。`0x7000` 長度單獨不提供基址或有效配置證明。provider 的副作用、copy、可寫性及 TX admission 均未證明。

要收窄缺口，需要同一裝置／版本可驗證的 resident slot 和本體、RAM copy 與設定來源及初始化狀態，或適當授權下可歸屬的執行時觀測；僅有 SDK 名稱或相似 bytes 不夠。

## 唯讀重現

```sh
python scripts/verify-tx-provider-40070.py
python -m unittest discover -s tests -p test_tx_provider_40070.py -v
```

檢查器固定兩個完整檔案雜湊、三個 APP 視窗及候選 slot/body 原始 bytes。測試逐 byte 翻轉所選視窗中一個 bit，獨立於整檔 hash 檢查拒絕；也測整檔 hash 和截短。它固定資料，**不自行反組譯、證明語意、驗證映射、搜尋所有 caller 或測試所有 bit**。原本體語意採已保存分析；不存在 REA 工具連線，本次未產生 REA Evidence ID。
