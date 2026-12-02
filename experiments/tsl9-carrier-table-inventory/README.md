# 31 個 explicit carrier：跳轉／指針表證據盤點

範圍是 `src/native/receive/opaque_allowed_gaps.c` 的 31 個宣告（121 bytes），不是完整 APP 原始資料盤點。`verify.py` 重用既有 manifest/initializer 檢查，逐段對固定原廠 decoded APP（76,800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）比對並輸出各半開區間。候選映像不作輸入、不寫入。

| carrier 起點 | 此次盤點結論 |
|---|---|
| `1a6a0` | 後 20 bytes `[1a6a4,1a6b8)` 有五項相對跳轉表的讀者及目標證據；前四 bytes 零，用途未知。 |
| `8446, 8496, 851e, 19ca6, 19d66, 19dd2, 19df9, 1a0db, 1a4e2, 1a516, 1a527, 1a537, 1a547, 1a5ac, 1a5b7, 1a5cb, 1a5d1, 1a5df, 1a5e5, 1a5ec, 1a5fd, 1a606, 1a610, 1a61a, 1a626, 1a62a, 1a635, 1ab31, 1ab44, 1abe0` | 此次未找到可支持重建為跳轉／指針表的目標及讀者證據；**不等於證明不是表**。大多全零；`1a5d1`、`1ab44` 和 `1abe0` 亦不能僅依位元組推定目標。 |

`1ab44` 前兩 bytes 有不同性質的候選 UUID 證據，參見 `experiments/tsl9-gatt-uuid-original-coordinate/README.md` 及 `analysis/v4160-residual-image-2026-10-21/registration-contract/README.md`；指向這個位置的候選指針不是證明此 carrier 自身是指針表。其他零值也不能自動當作空指針或 padding。

`analysis/carrier-1a6a0-address-scan.md` 記錄 `1451c` 的基址形成及索引、載入、加基址、跳轉，解出 `1452e, 1453e, 1454a, 1473e, 14748`；有界掃描不是全域引用或執行證明。已有獨立實驗 `experiments/tsl9-relative-table-1a6a4/` 以符號差值重建該 20-byte 部分，固定原廠 reference，C11/C++17 原位連結逐 byte 比對，每個目標各自偏移兩 bytes 的負向測試均須拒絕。實驗的絕對目標符號是定位替身，不證明目標內容。既然這是目前盤點中唯一有此證據的 carrier、且已重建，沒有為了湊數把第二段未知資料冒稱相對表；要做另一段需先取得獨立讀者、基址及目標證據。

離線重播（LLVM 路徑為 NDK 的 `bin`）：

```sh
python experiments/tsl9-carrier-table-inventory/verify.py
python experiments/tsl9-relative-table-1a6a4/verify.py --tool-dir <LLVM_BIN>
python -m unittest discover -s tests -p test_carrier_1a6a0_scan.py
python -m unittest discover -s tests -p test_explicit_carrier_audit.py
```

不改既有 candidate、不執行韌體、不刷機；不聲稱未知語意、完整引用、實機功能或刷機安全。
