# 0x105c4 formal profile：離線原址 link，仍未完成

## 本次具體結果

以 pinned candidate `experiments/v4160-new-leaf-turn/leaf.c`，依 pinned `src/source-build-manifest.json` 的 `queue-consumer-a0-a5` 原順序，C11 45 項、C++17 46 項，真正執行 clang 18.0.2，再用 ld.lld `--no-relax` 連結；兩個語言的 ET_REL、ET_EXEC leaf 全部 12 bytes 都是 `034535007115133515008280`，等於 pinned BIN `[0x105c4,0x105d0)`（線性 base `0x8000`）。另加 `-Dleaf=tsl9_feature_state_records_provider_105c4 -nostdinc`；名稱轉換只是此實驗，不證正式整合的轉換正確。

ET_EXEC 是 ELF32 little-endian RISC-V（machine 243、RVC/soft-float flags 1），entry 及 `.leaf` VMA `0x105c4`，section 為 12-byte PROGBITS、AX；唯一 GLOBAL DEFAULT FUNC 同址且 size 12。linker script 明確 `PHDRS { none PT_NULL; }`，這次有 PT_NULL 和 RISC-V attributes 共兩個 program headers、**沒有 PT_LOAD**。這不是可載入韌體映像，不證實地址的物理映射或 runtime 行為。所有 program header 檔案邊界及所有 section 的名稱、metadata、範圍及內容均被讀取／輸出；另外以本次觀測的完整 ELF SHA-256 固定整個 object 和 linked 檔，避免只看 leaf 而忽略其他 bytes。這是既定本機工具鏈下的嚴格回歸檢查，不代表其他等效工具鏈必須產生相同 ELF。

完整 object SHA-256 `4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c`，linked ELF `fe4b3f31080ee42012ff0ce963d7f5a8a75804ada7232c3b8718bf1d00976988`。object sections：空 section、`.strtab`、空 `.text`、`.leaf`、`.comment`、`.note.GNU-stack`、`.riscv.attributes`、`.llvm_addrsig`、`.symtab`。link 另有空 `.text`、`.comment`、`.riscv.attributes`、`.symtab`、`.shstrtab`、`.strtab`；沒有把它們當作與 leaf 同義或聲稱其屬完整 firmware。這是 ELF 實驗、不是 EFI/PE：沒有分析、生成或驗證 EFI 映像，不能推論 EFI 的 section 或行為。

## formal owner、symbol / relocation / addrsig

本次另外從 pinned `src/native/receive/feature_state_records.c` 原樣快照，以同一完整 C / C++ profile **fresh 編譯整個 owner**，沒有進行替換或整合。對兩語言分別檢查 ET_REL 身份、唯一目標 symbol 和所屬唯一 `.text.tsl9_feature_state_records_provider_105c4` section：PROGBITS、AX、address 0、size 12；symbol 為 GLOBAL DEFAULT FUNC、value 0、size 12，section 全部 12 bytes 等於 BIN，且目標 section 無 relocation。形式不是純 C：目標使用 `REGS`、`LIVE`、`PORT`；這些 macro 含 `__asm__`，包含顯式 `ret`。候選使用 `volatile` 指標，不證所有指標及硬體環境的 C 語意或實際 ABI。

兩語言本次觀察相同：owner 全物件有 255 個 symbols、115 條 relocations；candidate 全物件 6 symbols、0 條 relocation。owner target symbol index 145、section index 25；candidate symbol index 5、section index 3。owner target 自身 section 無 relocation，但 owner 的 `.rela.text.tsl9_feature_external_10944` offset `0x8` 和 `.rela.text.tsl9_feature_state_records_block_10bde` offset `0x6` 各有一條 type 23 指向該 symbol。candidate 單獨物件沒有上述呼叫者，不可把 0 與 115 當作可忽略的差異。owner `.llvm_addrsig` 有 112 個 symbol indices，包含 target；candidate 為 raw `05`、只指向 index 5 的 target。linked ELF 沒有 `.llvm_addrsig`。兩者**不等價**：這是全 owner 與單 leaf 物件 inventory 差異，不是同範圍 split 的完整差異證明，更不能證 ABI／重定位或正式整合等價。Probe stdout 含兩者所有解析出的 section、symbol、relocation、addrsig 原始觀察，非獨立歷史 provenance。

## 負例與重播

兩語言均真的編譯、連結 `==5`，產生 `034535006d15133515008280`，object 與 ELF 因 12-byte 差異被拒絕。另真的以錯誤 `0x105c6` placement 連結並拒絕；編譯錯誤 symbol 並連結，兩階段均拒絕；修改 object leaf 原始 byte，檢查前與實際連結後均拒絕；修改 object `.comment` 原始 byte 因完整 ELF hash 不符拒絕；另測量原始 section address 與 symbol table 污染。兩語言的 fresh owner ELF 另各自實際修改原始 target byte、section flags 和 symbol binding，分別以 `owner target bytes differ`、`owner target section metadata`、`owner target symbol metadata` 拒絕；獨立 tests 也在編譯後注入這三種修改，確認不能回報 checks_passed。獨立 tests 額外檢查 section type/size、symbol type/size、篡改 program header 為 PT_LOAD、測試截斷、section inventory 與 pin 污染。

在 repo 根目錄：

```text
python -B experiments/v4160-105c4-formal-profile-link-next/probe.py
python -OB experiments/v4160-105c4-formal-profile-link-next/probe.py
python -B experiments/v4160-105c4-formal-profile-link-next/test_probe.py
python -OB experiments/v4160-105c4-formal-profile-link-next/test_probe.py
```

Probe **永遠 exit 1**、`status=INCOMPLETE_FAIL_CLOSED`、`passed=false`；`checks_passed=true` 僅為此局部觀察。本次 normal 和 `-O` tests 各 4 項通過、無 skip；每次 tests 均重跑 probe 的兩種 Python 模式，另攔截所有 8 次實際 owner、candidate（含負例）compile argv，以獨立固定的完整 ordered profile、clang executable、所有額外 flags 和實際輸入快照 hash 比對，並檢查報告所列 argv；另以另一段 ELF 讀取程式核驗 fresh owner 及 candidate symbol、section、地址、bytes、machine 和無 PT_LOAD。測試前後另核驗所有輸入及兩個工具 executable hash。所有可執行 subprocess 僅有 clang/ld.lld 與測試 probe；不執行、模擬或安裝 target，也無 Git、網路、正式來源變更。

## 依賴和限制

`probe.py` 明列 candidate、owner、manifest、BIN、clang 及 ld.lld 的路徑與 SHA-256，前後核驗；BIN 76800 bytes。實驗只依賴這些既有路徑和本目錄檔案，不 import 其他實驗的程式。owner 的 `<stdint.h>` 使用 clang resource headers，這些 headers、工具載入依賴、Python/stdlib、OS 和檔案系統未固定；候選以 `-nostdinc` 編譯。工具 hash、BIN hash 只是本機身份 pin，不證可信來源、發布狀態或未被入侵；快照不是原子操作，假設無惡意並行變更。stdout 可能包含使用者路徑及臨時路徑，公開前需去識別。暫存物件只在新目錄內建立並清理。

Parser 是有邊界的特定 ELF32 觀察器，不是通用或對抗性驗證器。未構建完整 BIN / EFI，未執行完整 source build，也未驗證正式 split、全局 callers、ABI、物理映射或 live 行為；不得因此放寬現有 guard。結果不是全韌體重建成功。
