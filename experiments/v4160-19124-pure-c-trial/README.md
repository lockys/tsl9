# 0x19124–0x19142 離線純 C 試驗（非 callback）

研究性獨立 object，**未整合、不可直接替代現有三個分裂 private regions**。不執行目標、模擬器或 MMIO；只討論成功存取，沒有驗證匯流排錯誤、非同步硬體或裝置行為。

## 重播

在 repo 根目錄，使用 Python 3 與腳本所列 NDK LLVM 路徑：

```sh
python -B experiments/v4160-19124-pure-c-trial/probe.py
python -O -B experiments/v4160-19124-pure-c-trial/probe.py
```

兩次均實際執行成功。所有編譯 object、link script、ELF、mutant 只存在系統 TemporaryDirectory，結束移除；stdout 為當次證據。來源快照分別複製到 temp。原 owner 與 origin 逐 byte 相同，SHA-256 `ee43f500395bb6bda6d76e11e0e384870dd890b7848ae2b3cc22ecb463729ccb`；BIN 長度 76800、基址 0x8000、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。候選 SHA-256 `bbdbd82acd2c6c9c4b39c500934b0c893826d07ce2f793eb391b06a8b081b5c4`，來源身分是觀測值而非腳本固定 pin。來源、BIN、工具在讀取時不受並行修改的假設下使用；本地雜湊不是外部認證。

取 `src/source-manifest.json` 中唯一實際 owner 紀錄，核對名稱、profile、curated/origin、來源 SHA、evidence、formal receipt 與唯一 files mapping；以該紀錄呼叫既有 flags helper，與 `experiments/tsl9-irq-initializer/spec-v1.json` 完整 C11/C++17 flags 比較，再分別編譯正式 owner 與候選。BIN SHA 硬編於 probe，獨立於 spec；工具 clang、objdump、ld 的 hash 核對 spec。正式 owner 使用既有 `build-v1.py` 的 `audit_object`：逐一核對 19 個 owner code sections、所有非空 allocated sections、10 個 relocation 的種類、位置、addend 與目標，並核對所有 original coordinate bytes。這個 audit 的 Python 模組和其依賴是本地信任依賴；本試驗沒有獨立 pin 那些模組。對實際編出的 ELF object 修改 `19126` section 的一個 byte 後重新 audit，C 與 C++ 均必須拒絕。

30-byte 原位比較是**合成 witness**：以 linker script 僅擺放原 owner 的三個 section 至 `0x19124`，`--no-relax` 解析 branch relocation，得到 `99c5371702401c4f5d8d08cf8280b7170240984f1345f5ff798d88cf8280`，與 BIN 原位完全相同。此 witness 不是完整韌體或正式整合；正式 owner 的其他 section 與 relocations 由 object audit 覆蓋，而非此 witness。

## 嚴格對照與限制

候選 checker 核對實際 ELF32 ET_REL、RISC-V、program headers、唯一非空 allocated section 的 type/flags/address/file offset/size/alignment、全部 symbol 精確 inventory（含 global FUNC `trial_19124` 的 offset 和 size）、全部 relocations 與 bytes。C11、C++17 均對真正 ELF 檔案測試 type、symbol missing/改名/offset、relocation、bytes mutations，並要求各自預期錯誤；另將重複 manifest、錯 origin 和改動 BIN 傳入同一檢查器，要求拒絕。這是針對所用工具輸出的嚴格檢查，不是通用 ELF 驗證器。

候選 C11/C++17 的唯一非空 allocated section 都是 22 bytes `37160240144e99c1558d21a01345f5ff758d08ce8280`，無 relocations；全 section bytes 強制精確核對。它不等於原 30 bytes。以下控制流、暫存器及語意比較是**人工解讀反組譯與來源，不是自動語意驗證**。原碼以 a1 分支，非零路徑 a4=0x40021000、a5=讀值；零路徑 a5=0x40021000、a4=讀值，各自寫回後 ret。候選用 a2 作 base、a3 存讀值，在條件分支之前先讀，非零 OR 後多一個 jump，兩條路徑合流共用 store/ret。兩者成功存取下皆對 0x40021018 做一次 32-bit volatile 讀與一次寫：非零寫入 `old | mask`，零寫入 `old & ~mask`，a0 為寫入值；但 a2–a5 和 branch 相對讀取的順序不同，不能宣稱私有 register/時序等價。候選為一般函式，不提供 19126/19132 對外 region symbols 或原有 relocation 介面，亦不證明呼叫端 private ABI。只驗證此工具版本及上述靜態情況。
