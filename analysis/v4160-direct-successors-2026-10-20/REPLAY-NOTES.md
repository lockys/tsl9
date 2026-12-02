# 最新目的地重播入口

```powershell
python C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/verify-table-extension.py --spec C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup/evidence/direct-successors-integration.json
```

必須給本輪spec；verifier不給spec仍驗舊table-cases，原generic與舊spec保持原階段。此入口以D的原BIN、sealed C／H／plan／CFG與本機NDK重新編譯C11／C++17，核新舊bytes、4636筆semantic RELA、275個relative expressions、四literal原值及真正UND；不執行RV32。Strict必須拒絕116個UND，numeric witness只供原位數字／bytes核對。

來源必須是76800B ID2966，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。W原BIN在exports，重播需另給`--firmware <固定decoded BIN絕對路徑>`；D預設讀firmware-downloads封存。

analysis裡的原W絕對路徑、producer／reviewer scripts與receipts是歷史取證資料，部分依賴W其他sealed scopes；不宣稱整份analysis任意搬移後可獨立重播。上列D實驗CLI是交付時fresh驗證入口，finalizer另回讀actual objects／witness與已獨立審過W的SHA，及所有source／舊檔／README備份hash。

新relative表的初值為0，四literal為原bytes，兩者不能互換。原五個跨section fallthrough相鄰契約保留，沒有新增storage補洞或任意搬移安全的主張。C/C++ object／numeric witness不證原機、ROM、IRQ或BLE OTA接受；不做網路／硬體／模擬或刷寫。
