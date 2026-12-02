# V4.1.60 `0x105d0`：離線純 C 嘗試（未達 byte match）

## 範圍與 ABI

線性 base `0x8000`、長 76800 的 pinned BIN SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。靜態讀取的完整候選範圍是 **[0x105d0, 0x105ec)**（28 bytes），而非源碼單個 region 的六 bytes：

```
105d0 lbu a5,7(a0)    105d4 bnez a5,105e8
105d6 lhu a4,8(a0)    105da bnez a4,105e4
105dc lbu a5,10(a0)   105e0 seqz a5,a5
105e4 mv a0,a5        105e6 ret
105e8 li a5,0         105ea j 105e4
105ec ... 下一個 provider
```

第一個非零走 105e8；第二個非零時 a5 仍為第一個讀得的零，走共用 return；都為零才讀第十 byte，結果為其是否為零。沒有 call、stack、GP 或外部跳轉。105ec 的新入口與 105e8 的向後跳轉支持排除它，但不是全映像所有可能間接入口的證明。原始 bytes `8347750091eb0357850009e78347a50093b717003e8582808147edbf`。

局部 ABI 推斷：a0 輸入可讀記錄指標、a0 輸出 0/1，ra 返回；a4/a5 為 caller-saved。源碼靜態引用 `109cc` 將其作 callback 傳給 `1083c`，`10c0a` 又將地址放 a3 供 `107c6` 的 `jalr a3`；後者把原 a4 放 a0。這些是靜態資料流，不證明全部 caller、執行時記錄類型、來源或物理意義。

候選的有效 C 語意要求 p 指向足夠的可讀儲存，p+8 對 unsigned short 正確對齊且存有可依 C/C++ 型別規則讀取的物件；僅有 byte array 不自動滿足 effective type / C++ object lifetime。原機器碼條件性 halfword load 的未對齊行為依平台而定，不能由此證明硬體支援。volatile 是候選為保留條件式讀取順序所作假設，原指令不能證明記憶體為 volatile、MMIO、原子性或併發行為。未執行或模擬 target、硬體。

## 重播與結果

```
python -B experiments/v4160-105d0-pure-c-turn/verify.py
python -OB experiments/v4160-105d0-pure-c-turn/verify.py
```

兩種模式皆 exit 1，`leaf_checks_passed:false, passed:false`。NDK clang/LLD 18.0.2、C11 和 C++17、RV32IMAC_Zicsr ILP32、Oz、no-relax 實際編譯並原位連結，兩者同為 26 bytes，linked bytes `8345750081e58355850099c1014582800345a500133515008280`，對 28 bytes 參考首次差異 offset 1（VA 0x105d1；參考 47、候選 45）。這是局部合理 C 嘗試，不是精確重建；兩種語言均測過，不把語義相近宣稱為 byte match。

前次 reviewed verifier 複製於本目錄並適配，原始檔 SHA-256 `07b62b9ece6df64d0d49d8d4d5252244bddfcfcbab46a8229ec04356ac627f5d`；此本機 hash 是回歸識別而非信任根，沒有動態 exec 或載入其他專案 helper。此版本允許 ET_REL 的 local RVC branch relocation（readelf 列印並篩選類型/名稱），linked ELF 禁止 relocation section，故 object 與 link bytes 不必相等。這個篩選不是通用對抗性 ELF parser 或完整 relocation 閉合證明。

實際兩種語言均通過原 verifier 的 section/符號/placement/map、嚴格 RX 映射和重疊檢查；真 ELF byte、symbol size、placement、relocation section、flags、load alignment、非 RX/RWX、重疊 load、截斷及非 load bounds 負例遭拒。反轉末 byte 語義的兩種真 ELF 均與相應 candidate 不同並遭拒；這是 candidate 回歸而非證明 candidate 與原 binary 語義等價。所有子程序使用唯一暫存目錄、最小環境、30 秒 timeout，檔案結束清理；工具使用前後算 hash。信任本機 Python、檔案系統與工具，假設期間無並行修改；timeout 不保證 Windows 子孫程序完全清除。

工具 SHA-256：
- clang.exe `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`
- ld.lld.exe `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`
- llvm-readelf.exe `5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39`
- llvm-objdump.exe `de40d1188fe63ff373e1a5dd83a12e2cb4545ca3b314da16a476ecf072e5a0fa`

工具 hash 不是來源認證；未修改正式 src 或舊 run，亦未整合完整韌體。
