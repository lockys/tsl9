# 105c4 fresh original / split 局部比較

本實驗只在本機暫存目錄中，分別以 C 和 C++ 模式重新預處理及編譯完整 original 和 split translation unit，再比較新產生的 ELF32 little-endian RISC-V ET_REL allocated sections；不是把舊 object 當成這次比較的一方。`observe.py` 的 CLI 執行 `run_split()`，並非同檔中較早的 `run()` 歷史 object 比較。

## 實際替換與編譯

讀取 `src/native/receive/feature_state_records.c`，要求與 `experiments/tsl9-feature-state-records/src/feature_state_records.v1.c` 完全相同並符合固定 SHA-256。只在暫存副本中要求以下原始 byte block 恰好出現一次，以 `extern void tsl9_feature_state_records_provider_105c4(void);` 替代整個定義，保留前後 byte 不變：

```c
REGION void tsl9_feature_state_records_provider_105c4(void)
{
    REGS;
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 + UINT32_C(0x00000003)); LIVE;
    a0 = a0 + UINT32_C(0xfffffffc); LIVE;
    a0 = (uint32_t)(a0 == UINT32_C(0)); LIVE;
    PORT(".option push\n.option rvc\nret\n.option pop\n");
    __builtin_unreachable();
}
```

本次輸出替換 offset 為 5968、block 為 325 bytes，block SHA-256 `d64b14d62e55d3cdf0dd2b8274a22bab8f882f8624f52b611332cf5f2b2af8de`；split SHA-256 `d7f29f5420dc209f206eb424a527b6c9ed8000eb392ee25a35e2be2b1b90aada`。這是唯一精確匹配的局部替換，不是對其他定義或呼叫的泛化。

編譯器是本機 Android NDK 27.1.12297006 的 `clang.exe`；腳本核對編譯器、`stdint.h`、source、baseline、curated manifest 和本地 `measurement.json` 的固定 SHA-256，並核對 manifest entry 與 receipt 中工具 hash。C/C++ flags 按 receipt 原順序取用，以 `-nostdinc -isystem` 指向暫存 header，重設輸入、依賴與輸出路徑。每個模式各自預處理並編譯 original 和 split；檢查 depfile 只有相應 source 與 header、include trace 和 preprocessor markers，及 freestanding、RV32 和 `UINT32_C` macros。這些 hash/receipt 是本機一致性與回歸檢查，不是外部來源或供應鏈證明。

## 本次觀察及界線

兩模式均報 `split_compile_succeeded: true`、`non_target_alloc_match: true`。各自比較結果為 missing 僅 `.text.tsl9_feature_state_records_provider_105c4`、added 為空、changed 為空；original 的該非空 PROGBITS section 原始 bytes 為 `034535007115133515008280`。比較條件要求 original 有這個非空 target，split 恰少此 section，且所有其餘 allocated section 的名稱集合、type、flags、addr、size、align 和原始 bytes 一致。`SHT_NOBITS` 沒有原始 bytes，記錄的 `raw_sha256` 是 null，不是空 bytes 的 hash；其餘支援的 allocated type 為 PROGBITS。比較的是實際 bytes 而非僅 hash。

兩模式內建負控制分別修改 split 的非 target `.text.tsl9_feature_external_10870` 一個 byte 或 flags，均只報出相應 `raw_bytes` 或 `flags` 差異並使比較不相等。這是局部 section 條件，不是完整 object、符號、relocation、source-to-image、連結或執行等價性證明。特別是 target symbol 狀態仍為 `unresolved: symbol table parser not audited`；source 中 `1094c`、`10be4` 的 inline assembler `.reloc` 靜態引用 target，不能由 `extern` 宣告或 section 相等推論符號及 relocation 已正確解析或等價。

輸出 `passed` 初始化為 `false`，`run_split()` 沒有將它設為 true；即使上述局部條件成立，CLI 仍輸出 `passed: false` 並以 exit 1 結束。例外時清除 modes 並保留錯誤；不能將 exit 1 誤讀為局部比較必然失敗。

## 重播與信任限制

在 repository root 執行：

```sh
python experiments/v4160-105c4-fresh-split-compare-turn/observe.py
python -m unittest discover -s experiments/v4160-105c4-fresh-split-compare-turn -v
python -O -m unittest discover -s experiments/v4160-105c4-fresh-split-compare-turn -v
```

本次 CLI 如上 exit 1；兩次 unittest 各 6 tests 通過，包括正常及 `-O` CLI 重播、真實新編譯 ELF 的 section presence、byte/flags mutation、額外及缺失 section、差異和失敗處理。實際重播需腳本指定路徑上的固定 NDK 工具及所有 pinned inputs。

腳本以受限環境、暫存副本和前後 hash/暫存內容檢查降低意外變動，但讀取與檢查不是原子操作；暫存檔案、作業系統、Python、編譯器及執行環境仍須信任，不能排除競態或惡意系統干預。沒有修改 formal source，也沒有執行 target runtime 或硬體測試。
