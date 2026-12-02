# v4.1.60 callback match codegen（離線）

範圍是原 BIN 映射基址 0x8000 的 **[0x90cc, 0x9110)**，68 bytes；非整個 0x90b0 函式。原 BIN 全檔長度 76800、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，逐條指令長度及固定 bytes 均檢查。未修改 BIN、正式 source、manifest，也未連設備。

`candidate.c` 僅為一種普通純 C 效果表達：選取表項 payload、條件呼叫、清除兩 word、呼叫尾端 provider。它把狀態和 provider 當成參數，並非宣稱能精確描述原始現場。原入口位於 0x90b0 的既有 frame **內部，並非 ABI 函式入口**；live s0 為索引、s1 為表基址，sp 指向已建立的 frame，gp 用於讀取旗標。原碼從 0x40068 讀取間接呼叫目標，從 0x4005c 讀取尾跳目標；其實際 provider、可呼叫性、行為及暫存器保存 ABI 均未證，故本候選不證 ABI 等價或整合成功。

`probe.py` 直接讀取正式 `src/source-build-manifest.json` 的 `code_profiles.standard` C11/C++17 flags，以本機索引的 NDK clang 編譯真正 ELF object，並強制檢查 ET_REL。`report.json` 記錄 manifest/compiler 雜湊、完整 flags、ELF sections、候選符號、所有 relocations 和 machine bytes，不記錄本機使用者路徑。`raw_byte_equal` 單純比較 68 bytes；`relocation_free_byte_identical` 同時要求相等及函式範圍沒有重疊或無法判斷的 relocation。ET_REL offset 相對 section，已知寬度按區間交集判斷，包括從函式之前開始而跨入的 relocation；未知類型在同一 section 一律保守阻擋。這仍只比較未連結 object，無定位連結或內部 frame 相容性驗證。

本次 C11、C++17 均產生 74 bytes，機器碼相同，無函式範圍 relocation；與固定 68 bytes 第一 byte 即不同。因此這個具體表達在此 profile **不相同，未達原位可替換證據**；不代表其他純 C 表達語意不可能。完整 bytes 見 `report.json`。

執行（目錄內）：`python -B probe.py`、`python -B -m unittest -v`、`python -B -O -m unittest -v`。測試真實編譯兩種語言；另用 clang assembler 產生真 ET_REL fixture，放入原始 68 bytes 作為正例（不是純 C 編譯結果），逐 byte 變造、變更符號長度及 ELF type。帶真 relocation 的 fixture 驗證 bytes 相等但結論必須為否，含函式前後跨界、函式外、未知類型及非法 offset；另測缺 object、改 BIN、指令身份及長度。這些為離線靜態實驗，不是實機或 provider 驗證。報告只代表所記錄的工具與輸入；ELF reader 為既有 `experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py`。
