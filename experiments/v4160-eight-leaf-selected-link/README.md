# 八 leaf selected-link：離線、fail-closed

本實驗真正連結保存的七 leaf 與八 leaf C11/C++17 aliases objects；八 leaf 是 `v4160-eight-leaf-aggregate/build_attempt.py` 的**探索性**產物，原 aggregate audit 尚未完成。unplaced 和 aliases 皆以 SHA-256 固定；相關 mapping、reference、parser 和既有 audit/probe 亦沿用七 leaf 腳本的 pins。linker 的 hash/version 僅記錄，不是認證。seven audit 實際載入的 `run-normal/tree/src/native/tx_candidate/postpass/elf32.py` 與其直接本地 audit 依賴皆比對固定 SHA-256；這些 pin 是本機信任，不是來源認證。標準庫及間接依賴不全受 pin 保護，假設沒有並行修改。**seven audit 只證 seven objects；eight ET_REL NOT AUDITED**，不聲稱八 leaf 繼承 seven audit。audit 子程序繼承 `-O` 等級，記錄並檢查子程序 `sys.flags.optimize`、完整 returncode/stdout/stderr；成功但 stderr 非空即拒絕。

正常與 `-O` 分別執行，皆必須 exit 1、`passed: false`。`linked_object_checks_passed: true` 僅表示以下有限物件連結檢查完成；**不代表 aggregate provenance、flags 或 audit 已完成，不是完整 C、整圖或可刷寫韌體證明**。未執行韌體、模擬器或硬體。

```sh
python -B experiments/v4160-eight-leaf-selected-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
python -O -B experiments/v4160-eight-leaf-selected-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

`result-normal.json`、`result-opt.json` 是本機重播收據。兩種語言 strict no-relax 的 undefined 集必須精確等於原 14 個加 `tsl9_witness_10408`；final 使用原 witness 值與 `tsl9_witness_10408=0x20004052`、gp `0x20004000`，啟用 relax/gp。七→八比較全部 6266 selected sections 的輸出名稱、VA、大小與完整 bytes；73672 bytes 的固定 SHA-256 為 `ef9d3be753f02d5802a2c2feda99aa94b9b3c3acc2b55d32f8f480719d658a54`。另查八個 leaf 原址完整 bytes、12 個 JAL opcode/rd/target、無 PT_LOAD。

負例逐一去除四個 GP witness 時，僅該負例使用 `--no-relax --no-check-sections`（未 relax 的 layout 可能 overlap）；逐字核對完整 LLD undefined diagnostic、兩筆固定引用、exit code 與空 stdout，不容額外錯誤。此負例不證 layout 或 overlap；positive/final 未放寬。逐一將其加一時，要求由對應 `GP leaf bytes` 錯因拒絕（10408 為 `GP leaf bytes 0x10408`）。gp 加一只證第一個 guard 錯因為 `gp symbol`，不聲稱後續檢查也正確；非 leaf bytes 定點變造須由 `baseline section mismatch` 拒絕；JAL rd 定點變造須由指定 `JAL rd` 拒絕。這些負例並非對所有 witness 或全部可能變造的窮舉。相同 bytes 亦不能證明 live gp 或執行時 RAM。
