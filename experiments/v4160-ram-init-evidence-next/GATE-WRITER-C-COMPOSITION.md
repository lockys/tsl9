# Gate → writer：C 組合證據

`test_gate_writer_c_composition.py` 在臨時目錄實際以 C11、C++17 編譯現有 `gate_b2fe.c`、`writer_b364.c` 和組合層；正常組合層僅當 gate 終點為 `0xb340` 且 site 為零（非 return）時，以相同 callback、context、a0 和 ra 呼叫 writer，兩者共用合成 byte RAM。輸入 map 保持不變。

參考側先以兩個 `inspect` 驗證原 BIN 長度、SHA-256 和指令欄位，並確認截短與末 byte 變更均遭拒絕；再比較 `test_gate_writer_composition.py` 的實際指令投影與獨立公式 oracle。C 結果比較完整最終記憶體、有序事件、停止 PC、gate ret site、原 ra 及 writer 是否執行與其終點。參考 trace 中 halfword 事件依 little-endian 展開成兩個依序 byte callback 事件；這是抽象事件映射，不代表實體匯流排交易。

測試涵蓋 key 0–7、state 0/3/4/255、拒絕和兩種可達分支、writer 相等返回與不等寫入、奇偶 ra；另分別令 `gp+352` 別名 `a0+6/7/8`，對照相同輸入的非別名控制，涵蓋 flag 為 0 和 1、32 位地址 wrap。編譯的負向組合層包括無條件呼叫 writer、只檢查 PC，以及把 writer 接至獨立 RAM：無條件呼叫以拒絕分支見證多出的呼叫；只檢查 PC 的 mutant 以 key 1、state 3、ra 分別為 `0xb340` 和 `0xb341` 的兩個拒絕見證捕捉，兩者 return PC 均為 `0xb340`，但 site 為 `0xb370`，不應呼叫 writer；獨立 RAM 以 `a0+7` 別名見證 writer 錯讀 `0x55` 而非 gate 寫入的 `0`。兩種語言均驗證見證。

執行（在本目錄）：

```text
python -m unittest test_gate_writer_c_composition
python -O -m unittest test_gate_writer_c_composition
```

兩次均通過（各 3 個測試；Windows MSVC，編譯時環境提示找不到 `vswhere.exe`，但編譯成功）。這只是有限合成、假設存取成功的離線投影，不是實機、記憶體故障、實際可達性或正式 ABI 的證明；沒有連接設備。
