# V4.1.60 0x105ec 離線純 C 嘗試：未匹配

## 範圍與靜態觀察

BIN 長 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；線性 base `0x8000` 是本實驗假設。以本機 `C:\Users\locky\Tools\radare2\bin\r2.exe`（SHA-256 `cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58`）只讀反組譯 `-q -a riscv -b 32 -m 0x8000 -c "s 0x105c4; pd 50"`。這是人工解讀，非完整自動函數識別。

* `[0x105c4,0x105d0)` 是前次已匹配的獨立 leaf；本次不重新聲稱其 callers 已完整分析。
* `[0x105d0,0x105ec)` 為完整相鄰分支函數：`105e4`、`105e8` 是共享尾部，不是獨立 leaf；`lhu` 需要額外對齊與物件模型前提。
* `[0x105ec,0x1061c)` 為 48-byte 候選完整函數，`10618` 與 `1061a` 是內部回傳路徑，不可視為獨立函數。`p[4]>14` 返回 0，否則讀取 `p[5]`，對 `0x10/0x30/0x20/0xf4` 返回 1。這不依賴 GP 或外部函數，故比相鄰需 GP/外部跳轉之程式更適合作純 C 嘗試，但不表示在全部相鄰函數中經窮舉證明最優。
* `0x10624` 的 AUIPC/ADDI 將 `0x1061c` 載入 a0，而非 0x105ec。既有來源標示 `0x10a1e` 與 `0x10b9c` 分別取 0x105ec 的 callback 位址；這是參考線索，不是已完整驗證的實際呼叫或窮盡 callers。間接呼叫、資料表及其他地址取得尚未全面掃描，呼叫來源與呼叫時有效指標均未知。

候選的指標必須指向足夠長且可讀的有效物件；volatile 表示存取順序，不證明 MMIO 或硬體語意。函數本體是 ISO C11/C++17 表達式，外層 `__attribute__` / `extern "C"` 僅供工具鏈的 section 與符號放置，並非純 ISO 語法。未執行或模擬 target。

## 重播及結果

```
python -B experiments/v4160-105ec-pure-c-turn/verify.py
python -OB experiments/v4160-105ec-pure-c-turn/verify.py
```

兩者均 exit 1、`passed:false`、`local_matches:[false,false]`。C11 與 C++17 使用 NDK 27.1 clang/LLD 18.0.2，`rv32imac_zicsr` / ILP32 / `-Oz` / `--no-relax` 原位 link；完整 linked section 對完整 48-byte reference **不匹配**：

```
reference 03474500b94763e3e702834755004147054593f6f70d638ce600130700026388e7009387c7f013b51700828001458280
candidate 8345450039466374b600014582808345550041460545638cc500138605fe01ca138605fd09c61385c5f0133515008280
```

候選 section 亦 48 bytes，但不同的暫存器分配、分支和條件展開意味相同長度不等於匹配；未聲稱所有合法輸入的動態等價。ET_REL 含編譯器產生的內部 branch relocation，因此不能直接比較其未重定位 bytes；linked ELF 禁止殘留 relocation。C11/C++17 均重編譯不同條件的 semantic negative 並確認其 linked bytes 不同於候選；actual ELF 的內容、地址、flags、RX/RWX、對齊、PH bounds 與重疊 load 等突變均被 guard 拒絕。測試不使用 `assert`。這些 guard 繼承並修改自 reviewed `v4160-new-leaf-turn/verify.py`，不是通用對抗性 ELF 驗證器；非 PT_LOAD 不視為載入映射。

子程序固定 NDK 路徑、最小環境、唯一清理的暫存目錄與 30 秒 timeout，工具於操作前後雜湊並列印，並對原始 `src/native/receive/feature_state_records.c` 及本目錄原始快照作 SHA-256 pin 和前後變更檢查；候選也 pin 並確認編譯使用的快照未改。未修改 src 或舊 runs。PIN 僅識別本地材料，並非原廠或工具可信來源；假設檔案系統及工具未遭並行竄改，Windows timeout 不保證殺死子孫程序。無完整 firmware、live ABI、callers 完整性或 source integration 證明。
