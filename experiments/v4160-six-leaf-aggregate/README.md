# 六 leaf 隔離 aggregate（部分完成；非 final）

`probe.py` 基於四 leaf probe，在全新 direct-child work 內複製來源，hash 驗證 GP 原 `leaf.c`，拆成各含一個原 C 函式的 translation unit；在 C++ 模式使用 extern C，witness hidden。僅兩個 GP unit 追加 `-fno-pic -Oz -mrelax`，四個既有 leaf 仍 PIC，其餘 flags 不變。原始碼、原實驗不修改。只有離線編譯／連結，未執行韌體或硬體，不可刷寫。

## 實測與 guard

`run-01/attempt.json`：C11、C++17 均重建成功，各 146 objects、72 aliases、14 exact undefined；reference 長度與 SHA-256 通過。`run-01/guard-checks.json`：複製及更新後 manifest/source guard；對原來源、六 leaf、manifest 分別改動及新增 source 的負例均被拒絕，還原後通過。原 probe 中 generator、manifest pin 與 inventory 檢查保留；工具版本與 hashes 在 `tools.json`。probe 仍刻意以非零結束，`failure.json` 記載未完成完整驗證，非 aggregate 編譯失敗。

重新執行 audit：C/C++ 的 unplaced 和 alias-linked ET_REL object 通過既有四 leaf audit；兩 GP leaf 檢查唯一 global function、section、bounds、完整 10 bytes、唯一 hidden undefined witness、HI20/LO12_I 和 RELAX 的 offset/type/addend/owner 與 symbol identity（RELAX 為 null symbol），以及 alias 和完整 caller relocation 清單、identity、JAL opcode/rd；witness 包含 size 0。額外檢查四 leaf 中 b3e4/b3ee/b3f8 的 witness size 0、alias size 0（entry size 10 由既有 audit 檢查），以及涵蓋 alias 和 leaf entry 的 caller relocation 精確集合與 identity；這些 size 均依四個實際輸入量測，未假設 alias 和 entry size 相同。section 名稱必須唯一。這是 aggregate object 靜態檢查，不證明最終映像或執行期 gp；既有 `run-01/audit.json` 是舊版輸出，未改寫。

## 未完成與限制

* `test_audit.py` 對 C/C++ 各 unplaced/linked、兩 GP leaf 獨立記憶體變造：逐筆 relocation 的 owner/offset/type/addend/target/identity，witness、alias、leaf symbol/section/每個 byte、重複 symbol/section、ET_REL，以及逐 caller 的增刪、欄位、target/identity、opcode/rd；每項必須以預期的精確 ValueError 訊息拒絕，包含 witness size 變造；另對 b3e4/b3ee/b3f8 將 witness 或 alias size 改為 7、複製 caller symbol identity、加入額外 entry relocation，逐一檢查精確拒絕訊息。這些 mutation tests 只覆蓋指定負例，並非窮舉。`run-01` 的 audit 和 mutation tests 在正常及 `-O` 模式均通過。未驗證全 source 中所有定義或所有機器碼語義，亦未獨立驗證編譯命令的 flags inventory。既有四 leaf audit 已執行，但本次未重跑其 mutation tests。
* 未將 witness 置於原址、未做 aggregate strict link、selected bytes／完整映像比較或 relocation relaxation 對照。原 GP 單 leaf probe 的結果不能代替本實驗。generator 變造、undefined inventory 變造等額外負例未在本次實測。
* hash 是身分 pin 而非外部信任根；假設無並行輸入改變。輸出是中間證據，不是可部署韌體。

## 重播

```sh
python -B experiments/v4160-six-leaf-aggregate/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-six-leaf-aggregate/run-NEW
python -B experiments/v4160-six-leaf-aggregate/audit.py --work experiments/v4160-six-leaf-aggregate/run-NEW
python -B experiments/v4160-six-leaf-aggregate/test_audit.py
python -O -B experiments/v4160-six-leaf-aggregate/test_audit.py
```

mutation tests 固定讀取 `run-01`，只改記憶體，不寫入 run。

work 必須全新且位於本目錄下一層；probe 不覆蓋舊輸出。audit 將 JSON 輸出到 stdout，失敗即非零。
