# 五段組合差分：有限指令投影

`full_composition_test.py` 以原 BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 為條件，重用 bank、next、branch、tail、pack 既有的指令欄位 decoder 合約與 `interpret`，按執行順序串接；對照實際編譯的五個 C 模型。各段分別驗證 17、7、13、10、27 條指令，並非重新實作完整 CPU。

每一側各自有相同初始內容的共享小端 byte 記憶體；比較 bank 及每段交接投影、完整有序讀寫 trace、最終記憶體及出口投影。bank 階段每次讀取由獨立 status 序列供值並記錄在同一 trace；這是合成 callback，不是後續共享記憶體的讀取或設備 MMIO。bank 不改動記憶體。選中 0/1/2 傳作 a3，next 輸出 a5/a4/a2/a0，連同入口 a1/a6 交 branch；branch 輸出交 tail；pack 使用原 bank a3 並返回 a0。bank 返回 4 時只比較返回 a0、讀取及記憶體，立即停止，不呼叫後續段。正常返回投影為 a0/a1/a2/a3/a4/a5/a6；並非全寄存器狀態或真實返回 PC 的驗證。

## 覆蓋和獨立見證

每個建置 11 組：bank 0/1/2/未選，每項搭配來源 byte 為 0/1（未選時不進 branch）；另有三組 alias 見證。測試獨立檢查 status 次數、位址及每次值，包含先讀 0、後讀新值而選中 bank 1 或 2；檢查返回值、no-bank 只讀三次即早退、零分支保留 a6 與非零分支的 a6 交接。

Alias 見證固定 base `0x1000`、source `0x1178`、bank 0，初始 `0x1180..0x1183` 均為 `ff`。除了雙側差分，測試直接要求 trace 為讀 word `ffffffff`、寫 word `1`、再讀同址 byte `1`、讀下一 byte `0`，並要求 next 的 a2/a0 為 1/0。這見證先前 store 影響後續讀取，不僅依靠兩側相同結果。

另外兩組同時涵蓋 32-bit wrap 和跨段 alias：

- `wrap-zero`：base `fffffe80`、source `fffffff8`，next 的 word 位址與 source+8 均繞回 `00000000`。
- `wrap-word`：base `fffffe7f`、source `fffffff7`，word 起於 `ffffffff`，四個 byte 跨越至 `00000000..00000002`。

兩組的初始 word 均為 `ffffffff`，直接檢查 next 讀 `ffffffff`、寫 `1`，隨後 byte 讀到 `1,0`；branch 再從該 word 讀到 `1`，tail 寫回同一 word，pack 隨後讀到 tail 寫入的值。原 `alias-next` 也有同樣跨段見證。這些是具體案例，並非系統性 wrap/alias 覆蓋。

## 整合 mutant 見證

每個 C11/C++17 × `/Od`、`/O2` 建置皆在暫存目錄產生並實際編譯各自的錯誤 C 副本，一次只替換五段中的一段，經相同 `execute` 五段串接、與原指令投影的完整結果比較；指定案例必須不相等，否則直接失敗。正常版本先通過所有案例。沒有依賴單段測試或隨機命中。

| 段 | 錯誤 | 必中案例 |
|---|---|---|
| bank | 快取第一次 status 而非重新讀 | `bank1-branch0` |
| next | word 遮罩由 1 改 0 | `alias-next` |
| branch | 零分支兩次讀取重排 | `bank0-branch0` |
| tail | 省略第二次 word 讀取 | `bank0-branch0` |
| pack | 最後 OR 2 而非 OR 1 | `bank0-branch0` |

branch 和 tail 可僅因有序 trace 不同而被檢出；不宣稱這些 mutant 都改變最終記憶體。mutant 僅驗證指定錯誤和案例，並非完整錯誤模型。

## 執行

```powershell
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B experiments/v4160-peripheral-bank-next/full_composition_test.py
& 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe' -B -O experiments/v4160-peripheral-bank-next/full_composition_test.py
```

兩次各通過 11 組及 5 個指定 mutant × C11/C++17 × `/Od`、`/O2`；使用明確例外而非 Python `assert`。MSVC `vcvars64.bat` 警告找不到 `vswhere.exe`，但編譯、連結與執行成功。產物在系統暫存目錄，Windows 可能鎖住目錄使清理失敗，腳本容許清理錯誤，可能留下暫存目錄。

## 限制與未完成項目

這是五個既有有限 interpreter 的寄存器投影串接，而非單一逐指令完整 CPU；每段只保留接口需要的寄存器。僅測上述 11 組及五個指定 mutant，沒有系統性 wrap、alias 或 fresh 值覆蓋；不能把單段既有測試的覆蓋算成整合覆蓋。合成共享記憶體的讀寫一律成功、未初始化 byte 讀作零，允許未對齊及 32-bit 位址逐 byte 繞回；這不證明真實 CPU 或匯流排會允許該操作。bank status 是獨立序列，不從共享記憶體讀取、也不反映後續寫入，即使位址相同亦如此；不模擬真實 MMIO、故障、例外、並發或硬體，程式 bytes 與資料分離。未執行韌體、連接設備或修改 BIN、正式 source。
