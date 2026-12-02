# V4.1.60 新 leaf 靜態嘗試：0xd468，未匹配

## 範圍及假設

優先檢視 0x1061c 以後：0x1061c 尾跳至 0x90b0，0x10630 的函式使用 GP 與呼叫，0x106c0 使用 GP 和外部跳轉；這些不是本次可獨立表示的 leaf。這不是窮盡搜尋。改選正式 `src/native/receive/state_leaf_reads.c` 中仍有 inline asm 的完整函式 `[0xd468,0xd472)`：BIN 的 `auipc a0,0x1ffff; lhu a0,-1288(a0); ret` 取位址 0x2000bf60 的 16-bit 值。下一個 0xd472 是另一函式。線性 BIN base 0x8000、標示的邊界與可直接讀取該地址均為假設；C 的整數轉指標、該物件存在、對齊、有效型別及 volatile 讀取行為依賴實作與環境。沒有推論硬體意義或完整 callers；沒有執行或模擬韌體。

`leaf.c` 函式體僅使用標準 C11/C++17 構造，section/noinline attribute 與 C++ linkage 是編譯器擴充，不是 ISO 語法。沒有 GP 或外部 witness。`NEGATIVE` 改讀另一地址，用於實際重新編譯語意突變。

## 重播及結果

```
python -B experiments/v4160-next-pure-c-turn2/verify.py
python -OB experiments/v4160-next-pure-c-turn2/verify.py
```

兩次 exit 1；`local_matches:[false,false]`、`leaf_checks_passed:false`、`passed:false`。兩個語言模式完整 section 均 10 bytes：

* 固定 BIN：`17f5ff1f035585af8280`
* 原址 linked 候選：`37c50020035505f68280`

前者 AUIPC 相對 PC，後者 LUI 絕對位址；兩者所讀地址相同是基於上述靜態解碼與指標假設，不是動態等價證明。語意 mutant 編譯和連結後被 `semantic bytes differ` 拒絕。

`verify.py` 為本目錄自含驗證器，改編自已閱讀的 `v4160-105ec-pure-c-turn/verify.py`，不執行或 import 舊 helper，因此不是獨立重寫的第二套 ELF 解析器。它固定 BIN 長度與 SHA-256、正式源文件和本地原文快照與候選 SHA-256；C11/C++17 各以 NDK clang 和 LLD 編譯 ET_REL 並原址連結，再檢查完整 section、ELF32/RV32 flags、mapping/function symbols、RX LOAD、地址、重疊及 linked relocation。實際 ELF 記憶體內容、位置、flags、RX/RWX、alignment、bounds、重疊和 mapping-symbol 突變，均測試指定拒絕原因；object relocations 列印供審閱，linked ELF 不許殘留 relocation。這是針對本案的 guard，不是通用對抗性 ELF 驗證器。

工具以固定 NDK 路徑、最小環境、30 秒 timeout 和本目錄唯一臨時目錄運行並清理；各工具本機 hash 前後比較，印出前值。固定來源快照為 `original-state_leaf_reads.c`；假設本機工具、檔案系統無並行惡意更動，hash 不認證工具來源；Windows timeout 不保證殺死子孫程序。未修改 `src` 或舊 runs，無整體 firmware / live ABI / 硬體證明。
