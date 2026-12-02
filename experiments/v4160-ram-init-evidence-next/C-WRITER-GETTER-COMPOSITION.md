# C writer / candidate getter 合成寫後讀

這是有限的主機合成測試，不是韌體 ABI、真硬體、MMIO 交易或實際呼叫鏈的證據。writer 是既有的 C 局部投影；getter 是兩個 offline C candidate，不是執行 BIN。測試自行依序呼叫 writer 和兩個 getter，不聲稱 BIN 中存在這樣的呼叫順序。

## 構建與映射

`v4160-ab72-offline/candidate.c` 和 `v4160-b3da-offline/candidate.c` 使用的是 `extern volatile` 符號，並非硬編裸位址，故無須改寫候選來源。測試將兩者複製至暫存目錄並驗證文字相同，與原始 `writer_af96.c`、`writer_b364.c` 一起編譯；wrapper 定義這兩個符號，getter 實際讀取它們。Python callback 的合成 RAM 將 `0x2000bee7` 映射到 byte 符號，`0x2000bef6`、`0x2000bef7` 分別映射到 halfword 符號的低、高位元組，其他位址放在同一邏輯記憶體字典。writer callback 與 getter 因而共享目標值；輸入位址重疊時亦透過相同映射讀取。halfword 是主機 `unsigned short` 的數值，由 wrapper 明確拆組小端位元組，並非宣稱硬體的匯流排行為。

此符號綁定是測試 mapping，不是將主機符號放在韌體位址，也不測試 linker script、RISC-V relocation、記憶體權限或實際周邊。getter 直接讀符號，沒有 callback 可觀察其讀取交易；僅比對其回傳值，writer 的 byte callback 事件則和參考投影比對。完整記憶體指 fixture 中所有已供應的鍵及三個目標 byte，不是整個 4 GiB 空間；缺少的 writer 輸入會報錯。測試不涵蓋並行、volatile 硬體副作用或其他未提供狀態。

## 對照與範圍

參考 `test_writer_getter_composition.py` 的固定 BIN SHA-256 驗證和指令解碼器，以及兩個固定 BIN writer 局部直譯器。模型與 C 使用相同 fixture 和操作順序：每次 writer、getter A、getter B 後各收集一份完整 fixture 快照並比較；另比較 writer PC、byte 事件及 getter 值。快照是操作完成後的狀態，不能觀察單一呼叫內先改寫再還原的瞬間。測例含相等與改變、byte/halfword 輸入與目的重疊、32 位址回繞、兩個 writer 交錯並重複呼叫，以及旁觀 sentinel。別名 fixture 依寫入順序建立，故其實際相等與否以重疊後的值為準。

負控在暫存 b3da 副本唯一的 `return tsl9_b3da_data;` 改成 `return tsl9_b3da_data ^ 1u;`，檢查替換可逆後實際編譯並執行；確認 writer 事件及快照不變，而 getter 值不同。另一個可編譯暫存 ab72 mutant 在讀到 11 時回傳 11 但將目標改成 10：序列先用 `0xb0` 輸入寫出 11，再用 `0xc0` 寫出 12，故最終記憶體和 getter 回傳值均與基線相同，但第一次 getter 後的快照為 10 而非 11。第二次 writer 的讀取事件亦不同，因此此 witness 不宣稱原有事件比對無法偵測，只展示最終記憶體比對的盲點及快照能抓到該差異。這些 witness 不保證涵蓋所有錯誤。

## 重現及本機結果

在本目錄執行：

```text
python -B -m unittest -v test_c_writer_getter_composition
```

Windows 使用已安裝 NDK Clang 18、MSVC link 與 vcvars；其他平台使用 `cc`/`c++`。測試以 C11、C++17，各自 `-O0`、`-O2` 編譯基線及兩種負控，共十二個動態庫；warnings 視為錯誤。Windows 使用 `/noentry` 的測試 DLL，無 CRT 初始化需求。本機執行四個測試均通過（四組語言/最佳化、八個實編負控），並不擴大上述證據範圍。
