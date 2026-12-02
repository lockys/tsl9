# 未映射 BIN 的 ELF 候選搜尋

執行 `python scripts/search_unmapped_elf.py`，唯讀搜尋既有 gap discovery 中的未映射 BIN 與 Git 可見 `.elf`，另搜尋固定 generated roots `build/`、`candidate-bin/` 下被忽略的 `.elf`。結果記錄每個實際讀取 BIN 和 ELF 的 SHA-256，BIN 重新讀取時比對 discovery 的長度及 hash。輸出是候選證據，不修改既有 gap 掃描映射或任何輸入。`analysis/v131-unmapped-elf-scan.json` 是舊範圍的歷史結果，重跑時工作樹清單可能不同。

僅接受完整 BIN 出現在單一 ELF32 little-endian RISC-V executable/shared-object 的 PT_LOAD file-backed bytes，段內 offset 可以非零；不填補 BSS 或跨段 holes。每個 file offset 和 segment 計為不同 mapping，存在多個則拒絕唯一候選；若任何搜尋範圍內 ELF 被拒絕或不可讀，亦不宣稱唯一。PT_LOAD 的 virtual/physical 數值是 ELF link coordinates，不是原機的載入或執行地址；不推測實機，也不證明 BIN 與 ELF 來源關係。範圍內沒有 ELF 的 missing 不是全域不存在的證據。

每個 ELF 上限 8 MiB、256 個 program headers、256 個 ELF、總讀取 128 MiB、比較工作上限 256 MiB；超預算中止，截斷或非法段拒絕。只接受普通檔，不跟隨符號連結；跳過的符號連結目錄會標為搜尋不完整。固定 roots 以外的 Git ignored 檔與 repo 外均未搜尋。結果不含 firmware bytes。

本機新範圍執行：39 個未映射 BIN、4 個 ELF、0 個拒絕；4 個 unique candidate、35 個 missing。數量只代表該次本機工作樹與固定 roots，並非全域結論。沒有硬體、目標執行、燒錄或網路。測試：`python -m unittest discover -s tests -p test_search_unmapped_elf.py -v`。
