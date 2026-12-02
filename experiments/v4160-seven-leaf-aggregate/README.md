# 七 leaf aggregate（部分成果，非 final）

離線實驗；不修改正式 `src` 或其他實驗。`probe.py` 沿用六 leaf 的隔離複製、pin、manifest、source inventory 與負例；在複本中以唯一的 D754/DEE2 邊界移除原 asm，驗證 `v4160-d754-pure-c/leaf.c` 的 SHA-256 後改名 leaf、witness 和 section，加入 manifest。新 leaf 與六 leaf 的兩個 GP leaf 採 `-fno-pic -Oz -mrelax`；既有四 leaf 保持 PIC 以沿用其 guards，故**不是七個 leaf 全部 static**。所有源、生成 manifest 與工具記錄位於各 run；pins 僅固定身分，不是外部信任根。

`run-normal`、`run-optimized` 分別以 Python 正常和 `-O` 模式 fresh 建置：C11 和 C++17 各 147 objects、72 aliases、15 undefined，unplaced 與 alias aggregate 均建立。`attempt.json` 記錄構建成功，`guard-checks.json` 所有項通過；probe 故意以非零退出並留下 `failure.json`，因完整驗證尚未實作。未執行韌體或硬體，輸出不可刷寫。

`audit.py` 在兩個 run 的 C/C++ unplaced/alias object 通過既有六 leaf 的檢查，另檢查 D754 section、完整 object bytes、唯一 hidden undefined witness、HI20/LO12 和 null RELAX、symbol identity、alias、精確 caller inventory 以及 JAL opcode/rd。caller 為 `.text.tsl9_events_139d6+6` 指向 `tsl9_events_external_d754`。`test_audit.py` 針對 D754 witness、alias、relocation、identity、caller 與 leaf size 作指定記憶體負例；正常及 `-O` 均通過。這些負例不窮舉。

D754 audit 現檢查 relocation section 的名稱、sh_info、sh_link、所連 symtab 的 witness 與 null identity、RELA 大小及 bounds；測試對解析後的 section 欄位做指定錯誤負例。第二個 symtab 負例僅在解析後的記憶體模型中複製 section 與 symbol table，改變 relocation 的 sh_link；既有 symbol inventory 和 relocation 物件不重新解析。這些尚非實際 ELF 位元組突變測試。

**未完成**：未驗證全 section 轉換 delta、完整編譯 flags inventory、來源轉換及 provenance，亦未驗證最終放置/relaxation 或完整映像；也未在此重跑六 leaf 全部 mutation tests。probe 仍刻意失敗，audit 不可視為完整驗證或原址/執行期證明。原六 leaf probe 的 PIC 設定與要求全部 static 的解讀仍需處理。

## 重播

從 repo 根目錄執行，每次使用不存在的 direct-child work；不覆寫已有輸出。probe 預期以非零結束。

```sh
python -B experiments/v4160-seven-leaf-aggregate/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-seven-leaf-aggregate/run-NEW
python -B experiments/v4160-seven-leaf-aggregate/audit.py --work experiments/v4160-seven-leaf-aggregate/run-NEW
python -B experiments/v4160-seven-leaf-aggregate/test_audit.py
python -O -B experiments/v4160-seven-leaf-aggregate/test_audit.py
```

測試固定讀已保存的 `run-normal` 與 `run-optimized`，只變更記憶體。可用 `python -O` 重播 probe/audit；run 必須另取新名稱。
