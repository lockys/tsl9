# V4.1.60 鄰近 leaf 0xd472：離線純 C 嘗試

選擇前次 0xd468 的鄰居 `[0xd472,0xd47c)`；未見前幾次純 C 嘗試以它為對象，並非窮盡搜尋。固定 BIN base 0x8000 與 formal `state_leaf_reads.c` 指出它讀取 0x2000bf62 的 16-bit 值並返回；無 GP、外部 witness 或呼叫。此判讀及函式邊界是靜態假設，不是執行證明。

候選函式體為 ISO C11／C++17；section、used、noinline 屬性及 C++ linkage 為編譯器擴充。整數轉指標、存在可讀且二位元組對齊之 volatile uint16_t 物件、有效型別及讀取副作用均依賴實作和環境。caller ABI 假設 RV32 ILP32：無參數、a0 返回零擴展值、保留 callee-saved 暫存器和正常返回。固定 formal caller `ota_dispatch_146ac.inc` 在呼叫後使用 a0，並讀寫原有 stack frame 的 sp+68 和 sp+72；這些位置必須有效、對齊、可讀寫，整個 dispatcher 原有 frame、RA 和其他 live register 的契約不由本 leaf 證明。未證明所有 caller 或實際記憶體配置。

## 重播與結果

```
python -B experiments/v4160-pure-c-neighbor-turn6/verify.py
python -OB experiments/v4160-pure-c-neighbor-turn6/verify.py
```

均正常 exit 1，`local_matches: [false]`、`passed: false`。僅 C11 編譯並以 LLD `--no-relax` 原址連結；C++17 只作 freestanding 語法檢查，未產生目標碼。完整 section 比較：BIN 10 bytes `17f5ff1f035505af8280`；候選 10 bytes `37c50020035525f68280`。兩者的靜態讀取地址相同但編碼不同，不宣稱語意等價。

驗證器改編自 `v4160-next-pure-c-turn2/verify.py`，不執行舊 helper。固定 BIN、formal source、caller 及候選 SHA-256；工具固定 NDK 路徑，前後 hash，最小環境、獨立暫存目錄及 30 秒 timeout。檢查 ELF section、symbol、mapping、無額外非空 allocated section、原址唯一 RX LOAD、重疊及 linked relocation，完整 section 比對。以真正重新編譯的讀取地址突變檢查 bytes 差異，並在真實 ELF 副本翻轉 section bit，確認比較拒絕；另有位置、mapping、flags、RX、bounds 等負測試。假設本機工具與檔案系統無惡意並行更動；工具 hash 不認證來源，Windows timeout 不保證清除子孫程序。無目標執行、ISA 模擬或硬體操作；無 formal 或舊實驗寫入，沒有全域完成宣稱。
