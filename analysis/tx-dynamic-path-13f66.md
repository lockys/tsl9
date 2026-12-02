# TX 動態 pointer：`13f66 → 13b4c → 8a56` 的局部證據

## 固定檔案與範圍

原始輸入為 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，基址 `0x8000`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。下列 bytes 直接取自此檔；解碼可對照歷史 address-witness listing `analysis/v4160-ota-handler-layout-2026-10-22/reply-review/consumer-llvm.txt`，但後者不是獨立原始映像反組譯。這是一條靜態控制流，不是實際執行或全程可達證明。

## 指令與條件推導

- `13f68: a3 07 c1 00` 將入口 `a2` 的低 byte 寫到 `sp+15`；`13f6c: 85 46` 設 `a3=1`；`13f6e: 13 06 f1 00` 設 `a2=sp+15`；`13f74: ef f0 9f bd` 呼叫 `13b4c`。因此此路徑的**輸入來源**是該 stack byte，不是 TX 最終 pointer。
- `13b50: b7 04 04 00`、`13b54: bc 58` 讀取 `[0x40070]`；`13b60: 36 85` 把長度送入 `a0`，`13b64/66` 將來源與長度存於 frame，`13b68: 82 97` 間接呼叫。從上述入口，正常抵達時請求參數為 1。`13b6a: 1d c5` 在返回 `a0=0` 時跳至 `13b98` 返回，不會沿此邊呼叫 TX。
- 非零返回後 `13b6c..76` 恢復長度及來源、讀 `[0x4004c]`，以 `a0=返回值, a1=原 stack byte 位址, a2=1` 呼叫；`13b74: 2a 84` 把返回值保存在 `s0`。`13b78: a2 46` 重讀 frame 的長度，`13b7c: 22 86` 將當下 `s0` 放入 `a2`，`13b80: ef 40 7f ed` 呼叫 `8a56`。
- **條件式結果**：若兩個間接 provider 正常返回、遵守相應呼叫慣例並保留 `s0`、`sp` 和已保存的 frame，且控制流未受其他寫入干擾，則 TX 收到的長度為 1，pointer 為 `[0x40070]` 所呼叫函式的非零返回值。`[0x4004c]` 的名稱或預期 copy 行為不構成它確實複製、保留 frame 或不改變記憶體的證明。

## 能否排除 `0x8b14`？

**不能。** 此局部程式只檢查返回值非零，並未對其範圍做檢查；`0x8b14` 非零。這不代表 provider 實際能返回該值，更不代表目標映像可寫、可讀、admission 成功或實際到達 TX。兩個 slot 實際綁定、返回範圍、RAM 配置與呼叫效果未在本條證據中確立。`experiments/tsl9-resident-heap-core/README.md` 及 `experiments/tsl9-resident-heap-initialization/README.md` 只描述公開 SDK 的條件式候選，明確未確認實機 ROM；不能將其 heap 範圍套到此 slot。未知其他 caller、間接／中途入口亦不排除。特別注意：此路徑長度 1，故不能像另一個 `9be0` 固定長度 `0x402` 路徑那樣以長度排除此反例。

## 重現及負向測試

```sh
python scripts/verify-tx-dynamic-path.py firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
python -m unittest discover -s tests -p test_tx_dynamic_path.py -v
```

驗證器固定整檔 hash 及兩個完整指令視窗；測試獨立呼叫視窗檢查，逐 byte 翻轉每個視窗內一 bit，確認不依賴 hash 也會拒絕；另測 hash 與截短拒絕。這是固定 bytes 的回歸檢查，不是自動語意證明，也未測所有 bit、所有 caller 或 provider。未執行韌體、連接裝置、OTA 或刷寫。
