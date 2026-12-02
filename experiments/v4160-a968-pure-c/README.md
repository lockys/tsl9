# V4.1.60：a968 純 C leaf 原位址比較

## 選取與界線

`src/native/receive/state_leaf_reads.c` 的 `tsl9_state_leaf_entry_a968` 是混合 C 與裸 asm 的完整 leaf，原範圍 `[0xa968, 0xa976)`；`experiments/tsl9-callback-flow` 已記錄呼叫者，其他原配置實驗亦有此位址，但那些不是此純 C 原位址編譯實驗。此處不修改或替換原 source，獨立以 `leaf.c` 表達「讀一個 volatile byte、回傳是否非零」。用途與並發行為未推定。

原 asm 的 `auipc a0,0x20001` 以 PC `0xa968` 為基準，後續讀取偏移 1385，故讀取位址為 `0x2000bed1`。linker script 將外部符號設為此位址；hidden 符號、PIC、RV32IMAC、no-relax 及原始 PC 對產碼很重要。這是對既有指令的位址重建，並未宣稱能在其他佈局直接使用。

## 重現與結果

需要 Python 3、本機 Android NDK 27.1.12297006 的 clang 18.0.2 / ld.lld，與 repository 的官方 decoded BIN。執行：

```
python -B experiments/v4160-a968-pure-c/verify.py
```

預設工具路徑是 Windows x86-64 的 NDK 安裝路徑；其他系統須以 `--ndk-bin` 指定相應主機平台的 LLVM bin 目錄，Windows 使用 `.exe`，其他系統使用無副檔名工具。已驗證的組合是 Windows 與上述 NDK，其他平台及工具版本未保證相同產碼。腳本驗證完整 decoded BIN 的 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，基址 `0x8000`，比較 offset `0x2968` 起 14 bytes。使用暫存目錄，實際編譯 C、link ELF 至 `0xa968`，僅接受 ELF32 little-endian RISC-V executable，要求位址為 `0xa968` 的唯一 section 為非空 `SHT_PROGBITS` 且具有 `SHF_ALLOC|SHF_EXECINSTR`，完整資料在檔案內。另檢查完整 program/section header table 與 PT_LOAD 檔案範圍、記憶體範圍；該 section 的整個檔案及虛擬位址範圍必須由同一個可執行 PT_LOAD 以一致的 offset 對應。這是對 linker 輸出 ELF 的靜態檢查，不證明硬體載入器或韌體的實際映射。BIN 的 `0x8000` 基址是本實驗的既定線性映射假設，SHA-256 僅確認與固定摘要一致，並非獨立來源認證。最後比較 section 長度及每 byte：

```
官方 / 編譯結果：17150020034595563335a0008280
差異：0 / 14 bytes
```

負例將 `!= 0` 改為 `== 0` 並重新編譯連結，差異為 `0xa970: 33→13`、`0xa972: a0→15`；另在完整參考 BIN 副本翻轉視窗首 byte，必須經正常 SHA-256 身分驗證拒絕；也獨立將該突變視窗送入與正例相同的比較函式並確認拒絕。ELF 負例包含缺少配置或執行旗標、NOBITS、截斷及不一致的 section／segment 資料與表格、非執行或非 LOAD segment。正常與 `PYTHONOPTIMIZE=1` 均可驗證；工具版本不同可能產生不同結果，腳本會拒絕非完全相同的正例。

此結果只證明此配置下的單一 leaf 位元組相同，不代表整個 BIN 從純 C 生成、原程式 source 已替換、整合、完整呼叫路徑或硬體行為已驗證。沒有執行韌體、模擬器或硬體。
