# b2fe 離線 C 投影

`gate_b2fe.c` 是獨立診斷實作，不是正式整合或硬體模型。以成功的合成 byte-memory callbacks 為前提；讀取和寫入按呼叫順序發生，callback 可在同一共享位址空間觀察 alias。地址以 uint32 模數回繞。先讀 `a0+3`、`gp+199`，再寫 `gp+352`；後續分支使用兩次讀取時的值，即使旗標寫入與輸入 alias 亦然。`ret_site` 為零表示停止於切片外 `0xb340`，否則是 `0xb320`、`0xb334` 或 `0xb370`，返回 PC 為 `ra & ~1`。不模擬 b340 後續指令、callback 失敗、硬體或非同步變動。

`test_gate_b2fe_c.py` 先以 `gate_b2fe.inspect` 驗證原 BIN 長度、SHA-256 和固定指令，再將 C 實編為 C11 與 C++17 動態庫，比較有限指令執行器 `gate_b2fe.run` 的完整記憶體、讀寫順序與值、出口 PC、ret site 和 ra。非 alias、wrap、輸入 alias 旗標各窮舉 256×256；兩輸入 alias 時只測物理可能的 256 個相等值。包含奇數及偶數 ra、狀態 255 的 byte 回繞。

四個獨立 C 來源 mutant 在臨時目錄中實編，兩種語言均以明確見證偵測：

| mutant | raw | state | ra | 差異 |
|---|---:|---:|---:|---|
| 旗標反轉 | 0 | 4 | 0x1234 | 首次寫入值 |
| 遞增 2 | 5 | 255 | 0x1234 | 狀態寫入值 |
| 返回不清 bit 0 | 5 | 4 | 0x1235 | 返回 PC |
| k=4 分支反轉 | 4 | 4 | 0x1234 | b340 與 ret 出口 |

在本目錄執行：

```text
python -B -m unittest -v test_gate_b2fe_c
python -B -O -m unittest -v test_gate_b2fe_c
```

本機兩次各 2 tests 通過；MSVC 分別以 `/std:c11` 和 `/std:c++17`、`/W4 /WX` 編譯。vcvars 啟動時曾輸出找不到 `vswhere.exe` 的警告，但編譯、連結及執行成功。測試檔亦支援非 Windows 的 `cc`/`c++`，此處未實測。測試不連設備、不改 BIN；mutants 和編譯產物僅存臨時目錄。
