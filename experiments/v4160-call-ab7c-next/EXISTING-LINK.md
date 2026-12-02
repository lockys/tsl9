# 0xab7c 正式來源原址連結診斷

離線、非設備測試；此為診斷連結，不是韌體映像。以 `src/source-build-manifest.json` 的 `selector-transitions` / `queue-consumer-a0-a5` profile，分別將正式 `src/native/receive/selector_transitions.c` 原檔編成 C11 與 C++17 RV32 object。檢查其來源 SHA-256 與 manifest 一致；manifest 與 ELF parser 本身未做獨立 pin。clang 18.0.2 與 ld.lld 使用本機 Android NDK 27.1.12297006 的絕對路徑，見腳本。所有 object、linker script 與 ELF 都在臨時目錄。

以 linker script 選取十個獨立 function section，依 0xab7c、0xab90、0xab96、0xab98、0xaba0、0xaba4、0xaba8、0xabac、0xabb6、0xabc0 原址放置；逐一檢查 section 的位置與長度，拼接完整 0xab7c..0xabc4 的 72 bytes。ELF 沒有 PT_LOAD，丟棄其他 section；非可部署物。原 BIN 長度及 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 均校驗，假設 BIN offset = 地址 - 0x8000，逐 byte 比較：兩個 profile 均 72/72 相同。

原 object 的七個 relocation 精確核對位置、類型、目標名稱及零 addend；外部 JAL 是來源 inline assembly 的 `.reloc R_RISCV_JAL`，並非 C 呼叫產生的 CALL pair。診斷用 `--defsym` 將 `tsl9_state_leaf_entry_8202`、`tsl9_state_controls_provider_167a6` 假定為 0x8202、0x167a6；`--no-relax` 連結後解碼 JAL 指令，0xab92 → 0x8202、0xaba8 → 0x167a6。這些外部位址只是 witness，未連結或驗證外部 provider 的實作。

另以 manifest 指定 profile 實際編譯正式來源 `src/native/receive/input_state_decoders.c` 與 `src/native/receive/settings_state_inputs.c`。核對 caller section 唯一 relocation：0xaffc 的 R_RISCV_JAL (17) 及 0xabde 的 R_RISCV_RVC_JUMP (45)，均以零 addend 指向正式 ab7c symbol；兩 caller section 也原址連結，整段 bytes 分別與 BIN 比對相同（`034544007d89eff01fb8`、`03454500411106c67d897d151375f50f793f`）。此處使用 source 中明確的 `.reloc`，不將其誤稱為普通 C 呼叫。caller 全段匹配與 relocation 目標結合證明本診斷中指向 ab7c，不證明執行時可達性。

## 重現及負向控制

```text
python -B experiments/v4160-call-ab7c-next/existing_link_probe.py
python -B experiments/v4160-call-ab7c-next/test_existing_link_probe.py
python -B -O experiments/v4160-call-ab7c-next/test_existing_link_probe.py
```

上述命令在本機成功；正常及 Python `-O` 各 2 個 unittest 通過。兩 profile 均測試：對實際連結所得候選 bytes 翻轉一 bit 後比較須失敗；將 0x8202 witness 偏移 2 須失敗；省略外部 witnesses 與省略一個 region 須失敗。比較另拒絕不足 72 bytes。測試不修改正式來源或 BIN。

此結果僅支持指定工具、profiles、來源、布局及 witness 下的靜態位元組一致性；不是整體建置、原始編譯器還原、執行語義、ABI、provider 實作或硬體行為的證明。
