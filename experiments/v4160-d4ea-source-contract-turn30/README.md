# D4EA 正式來源契約：靜態局部證據（不批准 split）

本目錄只讀取既有檔案；無 target、模擬、硬體執行，也無 compiler 或外部逆向工具。`probe.py` 固定完整正式 source、origin、參考 BIN、manifest、guard、spec、兩個使用位置、layout 和歷史 C object 的 SHA-256；輸出每個前後 hash。前後兩次讀取相同並非原子快照，仍假設期間無並行改動。hash 只防本地漂移，非外部認證。

## 發現

* `src/native/receive/state_leaf_reads.c:342` 定義 `tsl9_state_leaf_entry_d4ea`；完整 definition 正規化 LF 後 251 bytes、SHA-256 `a9ab4bc22bb35c5735517e999b329d71be3a3209d86c96e51a340cecd067f08c`。它使用 `REGS`、`CALL_PORT`、`LIVE`，以 inline asm 的 `auipc`、固定 a0–a5 register ports、memory clobber、顯式 `ret` 與 `__builtin_unreachable` 表達；volatile 16-bit 讀取偏移 -1412。`REGION` 含 used/noinline/noreturn/aligned(2)。這不是已證明可獨立呼叫的普通 C 函數。
* BIN 映射基址 **假設** 0x8000：0xd4ea..0xd4f4 對應 file offset 0x54ea、10 bytes `17f5ff1f0355c5a78280`，SHA-256 `e515d357ecd9533d07b17bd526d2fe91f4c9c9c8d427bd30b4056a5dbd818ed7`。BIN 整體 hash `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。
* 固定的歷史 `experiments/tsl9-state-callbacks/build/native-v1/c/unit.o` 是 ELF32 little-endian；符號 d4ea 在 `.text.tsl9_state_leaf_entry_d4ea` section index 40、offset 0、size 10，內容與 BIN window 完全相同。相同 object 中 d4e0 在自身 section index 39，d468 在 index 37；各 size 10，bytes 分別 `17f5ff1f034545a88280`、`17f5ff1f035585af8280`。這是歷史 object 的靜態觀察，並非本次 fresh build、原始 ELF 的絕對 section 地址或 linker 放置證據。source 中正規式列出 45 個 REGION symbols，詳見 probe 輸出；含 fallthrough blocks，並非均為普通函數。
* `src/native/receive/state_events.c:1191` 使用 `R_RISCV_JAL` 指向 `tsl9_events_external_d4ea`；`src/compact-layout.json` 的 **candidate_aliases** 映射到此 symbol。`src/native/receive/ota_dispatch_1467a.inc:28` 另使用 `tsl9_dispatch20_leaf_d4ea`；本次未證明該符號最終連結關係或可達性。使用位置是局部靜態文字證據，不是完整 call graph。

## ordinary per-unit guard 邊界

`src/source-manifest.json` 的 `state-leaf-reads` 原 unit 和 curated unit 綁定同一完整 bytes，origin SHA 和 destination SHA 均為 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`，replacements 為空，profile 為 `queue-consumer-a0-a5`。`scripts/verify-curated-source.py:45` 對每個 file 比較完整 destination 與 origin 加記錄的 adaptations；AST 局部確認此條件。該 verifier 另核對原 unit hash，object audit 對每個 unit、C/C++ 的 origin/curated 比較 functions、allocated sections、relocations 等。單純把 d4ea 從 destination 移出既違反現有 source hash，也違反 exact adaptation；僅更新 destination hash 仍不能滿足原 adaptation。拆分後的新 unit/新 object 不自動受原 per-unit 比對所批准。此處沒有執行 formal verifier，也未建模其完整控制流或證明所有變更政策。

歷史 spec 列出的 `-ffunction-sections`、fixed-register profile 和原來源的 asm 屬於原編譯契約，不能推論新編譯器或新 C 寫法可生成相同 bytes；PC-relative AUIPC、live registers、memory ownership、ABI、link layout/relaxation、全部 caller 和 runtime 均未證明。故不批准 simple split；不代表任何 split 都不可能。

## 測試與重播

使用 tool-index 的 Python：`C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`。分別以 `-B`、`-O -B` 執行 `probe.py` 和 `test_probe.py`。probe 在兩模式均 `passed:false`、`model_complete:false`、exit 1，即使局部證據成功也不升格為全域成功。test 對真正 source definition 的 offset、load type 和 return asm 分別做記憶體變異，要求 definition check 與完整 source pin 各自拒絕；另變異 BIN window 要求 window 和完整 BIN pin 拒絕。測試並重讀全部 inputs 比較前後 bytes，兩模式皆通過；不是所有變異均被此局部語義檢查識別的宣稱。
