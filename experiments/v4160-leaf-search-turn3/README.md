# V4.1.60 leaf 搜尋 turn 3：局部篩選，尚未選出候選

本次不是全域完成的 leaf 搜尋，也沒有編譯或連結證明。重播：

```
python -B experiments/v4160-leaf-search-turn3/survey.py
python -OB experiments/v4160-leaf-search-turn3/survey.py
```

兩次均輸出 `passed:false` 並 exit 1；失敗亦 exit 1。只讀 BIN 和 `src/native/**/*.c`，無 target/ISA/hardware 執行，不寫入 src 或舊 run。BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；線性 base `0x8000` 為假設，hash 是身分釘選而非原廠認證。

腳本掃描符合精確 `/* Original start..end */ REGION void symbol` 格式的 437 條標註；只保留 BIN 範圍內、長 4–16 bytes、結尾為 `8280`，開頭是 compressed li a0 或 32-bit lbu a0,imm(a0) 的區塊。這是前綴篩選，沒有解碼中間指令，也不涵蓋其他註解格式、未標註來源、其他 load 暫存器、一般 32-bit 常量指令或其他函式長度；因此空 shortlist 不證明不存在合格 leaf，也不證明任何命中未重建。源文件本身沒有 pin，變動會反映在結果。此階段未編譯、無 ELF、relocation、symbol、mutation 或語意負例驗證。

唯一命中 `[0x175e4,0x175e8)`，完整 bytes `05458280`，靜態解碼為 `li a0,1; ret`。但 `src/native/receive/resident_providers.c` 明確把它標為 `block`，前面的 entry `0x1753a` 於 `0x17544` 條件跳轉至此；它是較大函式的早退路徑，不是已建立的獨立 leaf 邊界，因此排除。以索引中的 `C:\Users\locky\Tools\radare2\bin\r2.exe` 唯讀反組譯 `0x1753a` 和 `0x175d8` 周邊，確認該跳轉與兩端指令；r2 SHA-256 為 `cf307a66636960527e1511d00d2be6484b3b45929bf49f3d0923b24b13e17e58`，固定路徑、最小環境、30 秒 timeout，未執行 helper。這只支持靜態控制流，非 caller 完整性或執行證據。

**後續未完成**：擴大掃描以找到可獨立證實完整邊界、尚未重建且 GP-free 的候選，確認 source/ABI/caller 假設，再按要求做兩種語言的 object/原址 link 完整 bytes、scoped ELF guard 與真實語意突變。不能把現有空 shortlist 當成這些驗證已通過。
