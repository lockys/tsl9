# 候選 RF_Tx 的 0x20003534 與 RF_Config

## 結論與界線

在固定候選指令中，RF_Tx **讀取** `[0x20003534]`，再透過讀出的值寫入或傳遞地址；這不等於把 pointer 寫入 `0x20003534`，也不證明其值是 `0x20003538`。已識別 APP 的 RF_Config 呼叫者可提供 32-byte 設定；候選 RF_Config 的直接設定複製目標是 `0x20003540..0x2000355f`，不是 `0x20003534`。因此**不能由這個設定複製推導呼叫者能直接設定該 pointer**。然而 helper、間接存取和其他路徑沒有封閉，不能宣稱呼叫者絕不可能間接影響它，或不存在其他初始化 writer。

## 固定來源與指令

候選 image、完整 SHA-256、header 與 TX alias 的前提見 [前次記錄](rf-3538-api-alias-followup.zh-TW.md)。此處另固定以下連續半開窗口 SHA-256；offset 0 映射 0x40000：

| 窗口 | SHA-256 |
|---|---|
| 401C4..401C8 | dc55dfbb2d2cbe1162d1469abf1e87506fc55a4b1b2cfb005508cdfd23fe64b0 |
| 64BAE..64CEC | 0e73a5cebf069a716f6967b386c8cc9de529e25608933422eda98997a0ec9bf4 |
| 64CEC..64F04 | ceaf41c2ab3fe78e13a20a79e19480c367c767395dc8f11ed6f02b7dce23a871 |

候選 slot 401C4 的 little-endian 值為 64BAE。APP constructor `175E8..17666` 設定 SP 上的 32 bytes、在 `1764C` 把 callback 存於 SP+16，並在 `17654..1765A` 透過 slot 401C4 以 A0=SP 呼叫；APP 原始指令及其來源固定見 [bridge](../experiments/tsl9-original-RF-bridge/README.md)。將該呼叫連結到候選實作仍以 resident 身分和 ABI 成立為條件。

RF_Config `64BAE` 讀 caller+16，為零時拒絕；成功路徑 `64BCE..64BF2` 分別將 A0 設為 `0x20003540`、A2 設為 32，先呼叫 zero helper 再以 caller 為來源呼叫 copy helper。這是呼叫參數與條件式 copy 關係，仍依 helper 契約、輸入有效及不重疊成立。其後 `64C44..64C78` 使用 `s1=0x20003560`，在 `64C60` 清零 `[s1+4]`，條件成立時於 `64C78` 存 allocator 返回值至 `[s1+4]`，即 **0x20003564，不是 0x20003534**；`64C70..64C74` 的 helper 效果沒有在此封閉。不能把 caller 某欄位或此 allocator 結果當成 `[0x20003534]` 的已證明初值。

RF_Tx `64D14/64D22` 建立 `s0=0x20003514`。`64E0E`、`64E28`、`64E5C` 分別 `lw` 自 `[s0+32] = [0x20003534]`；後兩次是重新讀取，不能假設與第一次相等。`64E14/64E18` 透過第一次讀出值寫 byte，`64EE0` 的另一分支寫 word；`64E28..64E2E` 將重新讀到的值存入另一個間接物件的 +112。`64E5C..64E6E` 以重新讀出的 pointer 加上長度衍生偏移作 byte stores。這些均有各自分支及有效地址前提；若當次 pointer 恰好別名 `0x20003538` 等位置，可能重疊，但沒有證明相等、可達性、容量或指標生命週期。間接目的地亦可能依數值別名 pointer word 本身；不可將此視為已發生的 pointer 初始化。

## 驗證與未解

`python scripts/check-rf-3534-config.py` 及 `python -m unittest discover -s tests -p test_rf_3534_config.py -v` 驗證完整來源身分、三個連續窗口與 slot；正例使用原始資料，負例在記憶體中分別翻轉每個窗口首尾並截斷，另測窗口外變異由全檔 hash 拒絕。窗口測試獨立於全檔 hash，避免只測全檔雜湊。它們驗證 bytes 身分而非指令語意、可達性或實際執行；APP 呼叫者證據依上引既有 bridge，並非在本次窗口重驗。尚未完整追查全 image writer、所有 caller、helper、副作用、interrupt、allocation 與別名。startup 清零的條件性證據另見 [初始化覆蓋](rf-3538-init-coverage.zh-TW.md)，不可混同非零初始化。未連接設備、執行目標或刷機；候選與 header 不證明設備 resident 身分。
