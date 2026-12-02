# Six-leaf selected link（離線、不可刷寫）

從 repo 根目錄執行：

```sh
python -B experiments/v4160-six-leaf-link-real/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

`result.json` 是本機實測收據。腳本先 pin 六 leaf、四 leaf 的 C/C++ alias/unplaced objects、mapping、reference、直接使用的 audit/parser/probe，再執行 aggregate audit；pin 是身分校驗，不是外部信任根，且假設沒有並行修改。audit 的間接 Python 依賴並未全部 pin，不應將其視為不可信輸入的沙盒。

C/C++ 實測 strict `--no-undefined --no-relax` 缺失清單恰為原 11 加 `address_witness`、`load_witness`。以同一 LLD 真實連結 four-leaf baseline 和 six-leaf final（`--relax --relax-gp`、gp `0x20004000`），比較全部 6266 sections 的 output name、VMA、size、bytes；73672 bytes SHA-256 為 `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`，符合 mapping pin。兩個 GP leaf 各 6 bytes 及先前四 leaf 全部 bytes 與 reference 相同，10 個 sites 明確檢查 JAL opcode、rd 為 x1（ra）及預期 target；兩個 ELF 均無 PT_LOAD。

兩新增 witness 缺失時以真實 strict link 確認唯一預期 undefined；各加一後執行真實 relaxed link，要求特定 GP leaf bytes guard 拒絕。另在每個 final ELF 臨時副本將一個 JAL 的 rd 從 x1 改為 x0（僅改 rd），先獨立檢查 JAL，再透過完整 verifier，均要求指定 JAL rd guard 拒絕。錯 gp 亦真實 link，由 ELF gp symbol guard 精確拒絕；nonleaf mutation 是 final ELF 私有副本上改一 byte，由全 section baseline comparator 拒絕。這些是定點負例，不證明所有錯值、所有變造或執行時 gp 正確；亦未驗證完整 firmware image。ELF 僅存於臨時目錄，沒有執行韌體或硬體。
