# BD5A / BD64 GC link：未完成、fail closed

`probe.py` 固定以 **exit 1** 結束，JSON 為 `INCOMPLETE_FAIL_CLOSED`，不是四 section 驗收或完整重播器。這次補上實際 full caller → LLD GC object 和局部 final link 的觀察；尚未完成所要求的完整 provenance、驗收及測試。未修改其他實驗、正式 source 或 Git；未連網、安裝、執行、模擬或燒錄 target。

## 實測

`final-normal.json`、`final-optimized.json` 是兩次獨立執行；`-O` 是 Python 選項。兩次 C11 和 C++17 均實際從已驗的 source bytes 編譯 full caller，再用固定 LLD 執行 `-r --no-relax --gc-sections -u tsl9_record_dispatch_block_15e5a -u tsl9_record_dispatch_block_15e5e`。full caller 有 517 sections；GC object 有 12 sections，兩個 alloc caller sections、兩個 RELA，以及 `.comment`、`.riscv.attributes`、`.llvm_addrsig`、`.note.GNU-stack` 和 tables。未選原 unit **並未保留**。GC 的 addrsig 為 524 bytes、`sh_link=0`；JSON 保留 raw hex，但這不是對 addrsig 重映射、ICF 或 linker 語義的證明。

兩 caller section 的每個未重定位 byte、section 主要 metadata、FUNC、undefined target 和各自 type 17/addend 0 relocation 經檢查；source 到 GC 的 non-section symbols 亦有比較，但 section-symbol 例外和 RELA section/其他 metadata 尚未完整限制。setter/getter 由兩份候選的原始 verified bytes 建立 source 快照，僅以 `-D` 映射函式與共同 undefined `record_flag_bf13`，並檢查各自 10-byte section、FUNC、HI20 type 23 與 LO12_S type 25／LO12_I type 24 的 offset/index/anchor。未修改候選。完整 object 和中間快照由 temporary directory 清除；報告保留命令、相關 records 和 object hash，不是完整 object 保存。

final `--no-relax` 實驗使用 PT_NULL layout，setter、getter、callers 分別放 `0xbd5a`、`0xbd64`、`0x15e5a`、`0x15e5e`，人工 ABS data 為 `0x2000bf13`。輸入 candidate 的 `.text` 必須為空，layout 才 discard 此空 section；其餘 alloc section 不可額外出現。每種語言正例四 section 共 46 bytes 與 pinned BIN 的四個窗口精確相同；檢查了 section 位置/大小、FUNC/global names、ABS、無 undefined、無 remaining RELA、無 PT_LOAD。錯 data `0x2000cf13` 時兩 caller sections 保持不變，setter 精確為 `97170020a38ca71a8280`、getter 為 `171500200345f51a8280`，二者均與正例不等。每種語言各有缺 BD5A provider 的真實 linker 失敗，以及記憶體中 caller RELA addend 變異被拒；這不是 raw ELF mutation 的完整測試。

caller 使用 spec 的 `queue-consumer-a0-a5`：`-Oz -mno-relax -ffunction-sections` 並固定 x1–x9、x16–x31；BD64 使用普通 medany，BD5A 另固定 x11–x14，兩者 `-mno-relax -fno-pic -Oz`。精確完整 flags 和命令見 JSON。這些 **不同 profiles** 的局部機器碼匹配不建立 private ABI 互通性：caller 的 JAL/尾跳、保存暫存器與 live state 均未做跨邊界 runtime 證明。人工 ABS 亦不證實 data owner 或記憶體內容。

## 實際障礙和缺口

- 本地 `src/source-manifest.json` 本來即為已修改工作樹檔；本 probe pin 它的目前 hash 並檢查 source 對應記錄，但**尚未證明這是已發布 main 的 manifest bytes**。candidate 已有提交紀錄與 hash，但本 probe 未完成出版鏈閉合。
- GC full/selected provenance 對 mapping 和 section symbol、RELA section 全 metadata、其他 nonalloc metadata 的允許差異及 addrsig 語義未完整建模；不能稱嚴格四 section provenance 已通過。
- final ELF 尚未完整檢查所有 file/alloc extent 交疊及 parser 的所有畸形情況。此實驗內 `elf.py` 為有界 reader，並非任意 ELF 安全驗證器。沒有 `+2` 地址負例（此項原要求為可選）。
- 測試仍非完整驗收套件：欠缺 leaf、final ELF、GC metadata 等 raw mutation 的充分拒絕測試；synthetic mutation 是解析後 record。不可將小型測試的通過當成完整 verifier 通過。

以上是**實作／證據鏈尚未完成**，不是已確認的工具或 linker 故障。故即使觀察到所列 bytes 相符，仍保持 fail closed，不推論完整 unit linker、ABI、硬體或完整純 C firmware。

## 重播

使用 tool-index 所列的 Python、NDK Clang/LLD 路徑，離線執行：

```text
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd5a-bd64-toggle-gc-link/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd5a-bd64-toggle-gc-link/probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B experiments/v4160-bd5a-bd64-toggle-gc-link/test_probe.py
C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe -B -O experiments/v4160-bd5a-bd64-toggle-gc-link/test_probe.py
```

兩次 probe 都按設計 exit 1；兩次測試各 9 項、無 skip、exit 0。空／不完整／重複 matrix 會拒絕。來源、spec、當前 manifest、候選、BIN、Clang、LLD、stdint 和本實驗 reader 的 SHA-256 固定於 `probe.py`；不執行或 fallback 到其他舊的未追蹤腳本。假設檔案與工具在檢查和使用期間未被並行替換；Python、OS、DLL 未 pin，hash 不是供應鏈認證或安全 sandbox。
