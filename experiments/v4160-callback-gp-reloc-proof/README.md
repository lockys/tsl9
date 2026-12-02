# Callback GP ET_REL relocation observation — 未完成，fail closed

離線編譯固定 SHA-256 的 `experiments/v4160-callback-gp-c-probe/leaves.c` 暫存快照，C11 / C++17、RV32、`-Oz -fno-pic -mrelax`；不執行目標碼、不連結、不產出韌體。預設 Android NDK clang，可用 `--ndk-bin` 指定。`probe.py` 即使檢查通過仍以 1 結束。

直接解析 ET_REL bytes，檢查四個 section 名稱唯一、flags、bytes，目標 FUNC 與 hidden undefined witness 名稱唯一及屬性、null symbol、local/global 分界；每個唯一 RELA section 的 owner、symtab index、精確四筆 relocation（HI20、RELAX、LO12_I、RELAX）、offset、symbol index 與 addend，RELAX 必須引用全零 symbol 0；拒絕其他 REL/RELA section。

`test_probe.py` 編譯真實 C/C++ object，逐 leaf、逐筆修改 relocation type/offset/symbol/addend、重複/缺失（含 RELAX symbol index），測 section table 的 offset/count 越界、symtab/strtab 的 offset/size 越界、截斷而未以 NUL 結尾的 symbol 字串、section flags/link/info/entsize、symtab link/entsize/length/local boundary、無效 symbol name、null symbol 各欄位及 leaf bytes/symbol 屬性；每項要求精確 `ValueError` 訊息。主流程測試使用暫存 source，以 mock wrapper 攔截並記錄 argv 後呼叫真實 compiler，核對解析後的 clang 路徑、暫存路徑及呼叫真實 verifier，並破壞 compiler 輸出確認主流程拒絕、修改 source 確認編譯前 pin 拒絕。另以子行程確認正常及 `-O` 的完整成功檢查後仍 exit 1。測試只寫入暫存目錄，不修改舊實驗。一般及 Python `-O` 可執行：

```
python -B experiments/v4160-callback-gp-reloc-proof/test_probe.py
python -B -O experiments/v4160-callback-gp-reloc-proof/test_probe.py
python -B experiments/v4160-callback-gp-reloc-proof/probe.py
python -B -O experiments/v4160-callback-gp-reloc-proof/probe.py
```

## 不可信邊界與缺項

object 和 compiler 都不可信；此檢查不驗證 compiler 身分、診斷、完整 ELF 一般合法性、各 section 的檔案範圍互不重疊、所有非目標 symbol 的精確表內容或所有名稱/section 重複與惡意別名。測試並非完整 adversarial mutation 矩陣；主流程 argv 測試的 subprocess wrapper 是受控測試，不是獨立工具身分驗證。常數政策亦未獨立審核。此結果不證明原始韌體等價、linker relaxation、GP 值、執行行為或硬體安全；不可作核准或發布依據。
