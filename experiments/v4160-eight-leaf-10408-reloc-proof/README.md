# 10408 aggregate leaf：有界 ET_REL relocation/symbol audit

僅讀 `v4160-eight-leaf-aggregate/run-work-01/aggregate` 四個先前建置的 unplaced / candidate-aliases C、C++ 物件；完整 bytes 分別以 `proof.py` 的 SHA-256 pin 固定。此為離線觀察，不重編譯、不修改既有 run、src 或硬體。`passed` 恆為 false、程式恆 exit 1；nonleaf 未 audit，來源與工具鏈 provenance 未獲批准。hash 只固定輸入，不構成獨立認證。

先驗期待值來自 `v4160-10408-split-proof`：其 leaf 是 unsigned volatile、hidden undefined witness，10 bytes `37050000034505008280`（`lui a0,0`; `lbu a0,0(a0)`; `ret`），global FUNC size 10；HI20/LO12_I 和各一個 RELAX、offset 0/4、addend 0。該實驗 witness 名為 `witness`；八 leaf 來源使用 `tsl9_witness_10408`，並同樣宣告 hidden（見 `v4160-eight-leaf-aggregate/probe.py`）。不是從本次觀察動態批准 visibility。ET_REL 的 immediate 尚待 relocation，不等於最終執行位址或已 relaxation 的 reference 指令。

每個物件檢查唯一 leaf section 及完整 metadata/bytes；唯一同名 function 為 global FUNC、size 10、offset 0、非特殊且有效的該 section index；唯一 witness 為 global NOTYPE、hidden、undefined、value/size 0；symbol 0 全零。唯一命名 RELA section 的 `sh_info` 指 leaf、`sh_link` 指唯一 `.symtab`；不允許其他 REL/RELA 指向 leaf。完整四筆 relocation 逐項精確比對，包括 symbol index、offset、type、addend，RELAX 必須引用真正 index 0；無重複或多餘記錄。四種 object 的有界結果相等。

四個物件此 leaf 的 witness symbol 相同；這不證明 caller alias mapping。**caller alias mapping 未檢查**，新 target 的身分及 caller alias 的正確性均不在此 proof 宣稱範圍。此處不比較其他 symbols、其他 sections 或其他 relocation；不是全 aggregate 差異證明。parser 僅支援此固定 ELF32 小端 RISC-V ET_REL 形狀，並非惡意 ELF 的完整驗證器；假設讀取期間檔案不被並行替換。

## 重播

```
python -B experiments/v4160-eight-leaf-10408-reloc-proof/proof.py
python -B experiments/v4160-eight-leaf-10408-reloc-proof/test_proof.py
python -O -B experiments/v4160-eight-leaf-10408-reloc-proof/test_proof.py
```

只接受一個 SHT_SYMTAB，且必須是唯一名為 `.symtab` 的 section；不允許任何 SHT_DYNSYM，無論名稱或 link。先檢查 header 和 section table bounds，再檢查 symbol table type/count；名稱與 identity 隨後檢查，symbol constraints 又先於 relocation owner guard。

兩種模式測試四個真實 ELF bytes 的記憶體 mutation，直接呼叫 observational guard，避免 pin 先遮蔽：ELF identification、machine、兩個 version、bounds/截斷、額外 symbol table、symidx、offset、addend、type、完整 12-byte 重複 relocation、owner、link、null symbol、witness visibility/section、function section、重複 target symbol、leaf bytes；逐一核對完整錯因，同時驗證 mutation 被完整 input pin 拒絕。額外 RELA 的 owner 是在原始 ELF 上單欄變更；REL 測試先把非 leaf RELA type 改為 REL 並確認 baseline 可通過，再單獨變更 owner，並非聲稱原始 ELF 有 REL。subprocess 核對 exit 1、`passed:false` 和 Python optimization 模式。測試不是所有可能變造的窮舉。
