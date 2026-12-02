# V4.1.60 鄰近 leaf 0xd4e0：離線純 C 嘗試

選擇 formal `src/native/receive/state_leaf_reads.c` 的 `[0xd4e0,0xd4ea)`：它是 0xd472 附近另一個完整的小型 entry；未找到以此 entry 為對象的先前純 C 實驗，不保證已窮盡所有歷史紀錄。固定 base 0x8000 的 reference BIN 對應 10 bytes `17f5ff1f034545a88280`。formal source 的 AUIPC 和 unsigned byte load 靜態指向 `0x2000bf64`，隨後返回；這是靜態判讀，不是 runtime 證據。

`leaf.c` 的函式體是 ISO C11/C++17，沒有 asm、opcode 或 witness；section、used、noinline 與 C++ linkage 是工具鏈擴充。整數轉指標、可讀 volatile byte 物件及目標 ABI 是環境假設；並未證明 RAM 實際配置、所有 caller 或硬體效果。

## 重播

需要 Python 3 與腳本指定的 Android NDK 27.1 LLVM 路徑。從 repo 根目錄：

```
python -B experiments/v4160-neighbor-leaf-pure-c-turn8/verify.py
python -OB experiments/v4160-neighbor-leaf-pure-c-turn8/verify.py
```

本機兩次均 exit 1，C11 與 C++17 各自完整編譯及原址 `--no-relax` 連結，`local_matches: [false, false]`、頂層 `passed: false`。兩者完整 section 均為 `37c50020034545f68280`，與參考不同；不聲稱純 C 原碼匹配或語意等價。這不是全韌體證明。程式會輸出編譯／連結命令、工具完整版本及 hash、環境、Python、輸入和 verifier hash；編譯使用候選來源的暫存快照，並在結束檢查來源、BIN、工具未變。上述輸出是本機快照而非可信認證；假定檔案與工具未遭惡意並行修改。

驗證器改編自 `v4160-pure-c-neighbor-turn6/verify.py`，不執行舊 helper。解析實際 ET_REL/ET_EXEC section 與 mapping symbols，核對完整 section、原址唯一 RX LOAD、檔案與記憶體映射、無重疊和無額外 allocated section、symbol，以及 linked relocation 的缺席。實際 ELF 複本進行 mapping、flags、placement、RX、bounds 和內容 mutation；來源負例實際重編譯、原址連結，改讀 `0x2000bf65` 並確認產出的 ELF bytes 不同。測試失敗會以 exit 1 回報，不依賴 Python assert；兩次 top-level false 本身不能區分預期不匹配與意外錯誤，須檢查 JSON 和診斷。

只執行主機編譯工具與 parser，不執行目標、模擬器或硬體；不修改 formal source 或舊實驗。暫存檔放在本實驗並自動清理；Windows timeout 不保證清除子程序。受檢 ELF 是本機工具輸出，parser 並非通用對抗性 ELF 驗證器。
