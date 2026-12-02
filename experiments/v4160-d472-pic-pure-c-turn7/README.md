# 0xd472：PIC 獨立 leaf 離線實驗

基於 `v4160-pure-c-neighbor-turn6`，驗證器 pin 上回 source、驗證器、README 與 formal source／caller 的 SHA-256，並核對本目錄安全快照及執行前後內容；不執行或寫入舊實驗。候選函式體為 ISO C，C11 和 C++17 用同一 clang 分別以 `-fpic -Oz` 編譯，section、visibility、noinline、used 屬性及 C linkage 屬工具鏈擴充。LLD `--no-relax` 獨立連結 `.leaf` 到 0xd472。`witness = 0x2000bf62` 僅為 linker diagnostic witness：依先前靜態判讀選取，不是 formal 符號來源、記憶體所有權或 provenance 證明。

## 重播

```
python -B experiments/v4160-d472-pic-pure-c-turn7/verify.py
python -OB experiments/v4160-d472-pic-pure-c-turn7/verify.py
```

兩次均得到 `local_matches: [true, true]`、`leaf_checks_passed: true`、`passed: false`，exit 1 是刻意表示全局完成未證明。C11 和 C++17 在原址完整 linked section 均為 10 bytes `17f5ff1f035505af8280`，等於固定 BIN base 0x8000 的 `[0xd472,0xd47c)`。ET_REL 輸出檢查 PC-relative HI20/LO12 relocation 與 witness；ET_EXEC 檢查無 relocation section、絕對 section address、唯一 RX 映射、symbol、mapping symbol、完整 bytes 和 bounds。兩個語言各以同一 object 真正連結 `witness + 2`，對 BIN 的完整指令 bytes 比對必須拒絕；另翻轉真實 linked section byte 並驗證拒絕。還測試 ELF placement、mapping、flags 和 load 等錯誤。輸出包括命令、工具版本與 hash、relocation、map、反組譯和各項負例。

僅證明此特定編譯器、選項、連結配置及 witness 下的局部位元組吻合；不能證明實際物件、有效型別、volatile 存取效果、caller ABI、函式邊界、所有呼叫點或完整映像 provenance。需要目標環境提供有效對齊且可讀的 16-bit 物件。工具 hash 是變動偵測而非來源認證；假設本機工具和檔案系統沒有惡意競態。使用時間戳獨立暫存目錄、乾淨子程序環境與 timeout，不覆寫歷史結果；Windows timeout 不保證清除子孫程序。無手寫組語、目標執行、模擬或硬體操作，沒有修改 `src`。
