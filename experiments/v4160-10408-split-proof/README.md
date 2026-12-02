# 10408 單一 unit split proof（離線）

只測接入 aggregate 前的單一 translation unit；不修改 `src`、caller、既有實驗，不執行目標。`proof.py` 將完整 SHA-256 固定為 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487` 的 `src/native/receive/state_leaf_reads.c` 讀一次，要求完整 10408 定義的精確文字恰好一次，原位替換為 `ENTRY int tsl9_state_leaf_entry_10408(void);`；其他 bytes 不動。獨立 leaf 以 `extern volatile unsigned char witness` 的純 C 定義，C++ 模式使用 C linkage。leaf 的完整文字亦有 hash pin，防止 volatile 或 signedness 靜默變更。

固定 reference BIN 長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，檢查 `0x10408` 為 `03c521058280`，並固定 reference caller `0x139aa` 為 `efc0ffa5`。caller 不在本 unit，沒有對 caller 做 transformation；reference bytes 檢查不是對 caller source 或整體呼叫圖的比較。既有 `v4160-10408-pure-c` 的 JAL、gp、relaxation/link 結果只是先前獨立實驗事實，此處不把其 receipt 當作本次重編譯證明。

## 結果與允許差異

既有 `run-final-review-normal/receipt.json` 和 `run-final-review-optimized/receipt.json` 為舊版留存，包含實際命令、clang 版本和 input/script/parser hashes，但未記載 Python optimization mode，不能據此驗證執行模式，也不是目前 script 的收據。新 receipt 記錄 `python_optimize`（`sys.flags.optimize`）、`proof_sha256` 與 `source_sha256`。每種語言分別 fresh 編譯原 unit、衍生 unit 和 leaf（`rv32imac_zicsr`, `ilp32`, `-Oz`, `-fno-pic`, function/data sections）。

* 唯一允許原 unit 消失的是 `.text.tsl9_state_leaf_entry_10408`：6 bytes `03c521058280`，以及其 global FUNC symbol（size 6）。原/derived 其他所有 45 個 alloc sections 的名稱、type、flags、address、size、alignment、entry-size 與完整 bytes 相等（NOBITS 無 bytes）；所有其他 function symbols 相等。兩側 20 筆 relocations 的 owner、offset、type、addend 與 target symbol 的名稱、value、size、binding/type、visibility/other、section identity 都相等；原 leaf 沒有 relocation。這涵蓋 unit 中的任何 caller，不能擅自改變。
* 獨立 leaf 的 `.text` 必須唯一，type PROGBITS、flags 6、address 0、size 0、alignment 2、entry-size 0、bytes 空；同名 leaf section 必須是完整 10 bytes `37050000034505008280`，global FUNC size 10；其唯一非空 alloc section 為該 section。四筆 relocation 嚴格為 offset 0 HI20 witness、0 RELAX null、4 LO12_I witness、4 RELAX null，addend 均 0；witness 是 global hidden undefined，null 是 null symbol。這是 relocatable object，不是已 relaxed 的六 bytes。
* 比較採 section 名稱（要求全 object section 名唯一）與 symbol 屬性正規化 section index，不假設 symbol table index 跨 object 穩定。每個被 relocation 引用的正規化 target 屬性在該 object 全部 symbol tables 中必須恰好出現一次；同屬性重複 symbol 即使沒有被直接引用也會拒絕。relocation 保留多重集數量，且各 mode 固定恰為 45 個 nonleaf alloc sections 和 20 筆 relocations。symbol 的 SHN_UNDEF、SHN_ABS、SHN_COMMON 保留各自特殊身分，一般 section index 必須在界內；SHN_XINDEX 和其餘 reserved index 均拒絕，不支援 extended index。其他非 function symbol 不作完整比較；非 alloc section bytes、section file offset 和 ELF header 亦不在比較範圍，不能由此推出完整 object byte-identical。parser 驗證 relocation 的 symbol index 可用及 owner/link，未對惡意 ELF 作完整形式驗證。

## 重播及負例

Windows 本機 Python 3、Android NDK 27.1.12297006 LLVM；可用 `--ndk-bin` 指定其他位置，結果取決於工具鏈。輸出必須在此實驗內且不存在，失敗可能留下部分輸出。

```
python -B experiments/v4160-10408-split-proof/proof.py --out experiments/v4160-10408-split-proof/my-run
python -B experiments/v4160-10408-split-proof/test_proof.py
python -O -B experiments/v4160-10408-split-proof/test_proof.py
```

測試在實驗目錄的暫存目錄各自 fresh subprocess 編譯，不覆蓋既有 run；subprocess 明確傳入與測試程序 `sys.flags.optimize` 等量的 `-O`，並精確核對 receipt 的模式、proof hash 和目前 source hash。所有驗證使用明確檢查而非依賴 `assert`。測試逐 mode 對真實 objects 在記憶體測試 nonleaf flags/name、function binding/type/remove/duplicate、relocation addend/owner/type/target/duplicate/remove、相同屬性 target 重複，以及兩側同步減少 section 或 relocation 的 count guard；逐例要求完整預期錯因。另測來源 lbu、offset、重複 block、signed、volatile、非 leaf text、leaf 指令及 HI/LO relocation type。另以 mock 測試 local section-defined 和 undefined target 的重複身分（包含模擬不同 symbol table 扁平化後的重複）、特殊 index、超界及大型 section list 下 reserved index；這是 inventory 層 mock，並非多 symbol table ELF 的 parser 整合測試。測試 leaf `.text` 的非零 size、type、flags、alignment 與重複名稱。signed/volatile 測試驗證來源身分而非宣稱機器碼必定不同；沒有窮舉所有 mutation。

工具和 parser 是本機信任依賴：parser 為先前 tree 中的 `elf32.py`，以 SHA-256 `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141` 固定；hash/receipt 不是外部認證或可信時間戳，也不構成自行核准。假設輸入和工具在執行期間不被並行修改。此處沒有 link、aggregate、image、placement、runtime、實際 gp 或硬體行為的驗證或主張。
