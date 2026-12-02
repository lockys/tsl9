# BD64 真實 caller 離線受限連結

**INCOMPLETE_FAIL_CLOSED；正式 profile bytes 失配，並非整合通過。** 此測試新編原始 `src/native/receive/action_dispatch.c`、未修改的 `experiments/v4160-bd64-symbolic-c/candidate.c`，在系統暫存目錄以 `queue-consumer-a0-a5` 的原始 C11 與 C++17 flags 分別編譯。核對既有 probe 的輸入及工具 hash，且將 build manifest profile 與 spec 比對。暫存目錄結束清除，不改正式 source 或 BIN，不連設備、不提交。

以 `--gc-sections` 選取真實 caller `.text.tsl9_record_dispatch_block_15e5a`，於原址 `0x15e5a` 保留四 bytes；候選 `.leaf` 置於 `0xbd64`；`record_flag_bd64 = 0x2000bf13` 是明確命名的數值 witness，不代表實際 RAM owner 或內容。`--defsym` 將 caller 原 provider 名綁到候選 `tsl9_get_bd64`，不是正式 source alias。連結使用 `--no-relax`；不是完整 firmware 連結。以 pinned 本地 ELF reader 讀取所選 sections、符號及 relocation。

兩個語言實測結果相同：

- caller object 的唯一選定 relocation 是 offset 0、R_RISCV_JAL (17)、addend 0，指向 `tsl9_record_dispatch_provider_bd64`。沒有 provider 時 lld 非零且診斷含此預期 undefined symbol；加入候選及明確 alias 可連結。
- 連結後真實 caller bytes `ef50bff0`，等於 BIN 原址四 bytes；直接解碼 JAL ra 的目標為 `0xbd64`，且候選 symbol 實際位於該址。
- candidate bytes `37c50020034535f18280`，BIN 原址參考 `170500200345f51a8280`：**FAIL**。直接解碼兩者分別為 LUI/LBU 與 AUIPC/LBU，數值 data target 均為 `0x2000bf13`，不等於 bytes 相同或 runtime 等價。
- 把真實 caller 的 alias 改到 `0xbd68`，實際連結後由 JAL 目標檢查拒絕；以錯名 `wrong_provider` 指向候選，仍以預期 provider undefined 失敗；另新編明確命名的 `duplicate_owner_witness.c`，與候選同時定義 `tsl9_get_bd64`，lld 以該重複 symbol 拒絕。

未使用替代 profile，也沒有把其他 profile 結果當成正式結果。僅驗證選中 caller/leaf，未完成整體 section/symbol/relocation/addrsig 投影、所有 caller、可載入 ELF、實際 RAM、ABI、硬體或 firmware 行為。原文件所列未完成項仍然成立。

## 重播

```text
python -B experiments/v4160-bd64-integration-next/independent_caller_probe.py
python -B -O experiments/v4160-bd64-integration-next/independent_caller_probe.py
python -B experiments/v4160-bd64-integration-next/test_independent_caller.py
python -B -O experiments/v4160-bd64-integration-next/test_independent_caller.py
```

probe 正常及 `-O` 均按設計 exit 1；unit tests 各 4 tests、exit 0，其中各自重新執行兩種 probe。`-O` 僅 Python 最佳化，不改 C flags。公開 JSON 不包含原 argv、工具輸出或本機路徑；工具錯誤及頂層例外只輸出固定遮罩。這是保守遮罩，故不公開原始 lld 診斷；預期 symbol 和 duplicate 診斷均在記憶體中檢查。hash 不驗證工具動態依賴、環境與同時修改隔離。
