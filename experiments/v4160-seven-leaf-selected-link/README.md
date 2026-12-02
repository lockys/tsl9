# 七 leaf selected-link：保留的 fail-closed 診斷

**未完成，不能當作驗收結果。** 此腳本在暫存目錄真正連結既有六、七 leaf objects，但沒有在本實驗中重新編譯 aggregate，因此即使 linked-object 檢查通過也刻意非零退出，`passed` 仍為 false。它不繞過七 leaf aggregate 尚未完成的 fail-closed 來源審查；七 leaf audit 僅是部分 ET_REL audit。不是完整來源審查、整圖或可刷寫韌體，也未執行韌體、模擬器或硬體。

從 repo 根目錄重播，兩次都應以非零結束；只有 `linked_object_checks_passed: true` 且錯因是 `aggregate objects were not freshly compiled` 才表示這個有限診斷完成：

```sh
python -B experiments/v4160-seven-leaf-selected-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
python -O -B experiments/v4160-seven-leaf-selected-link/probe.py --linker 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/ld.lld.exe'
```

連結 C/C++ 各自四 PIC、兩舊 GP 及 D754，RELAX GP；六 leaf baseline 對七 leaf 比較全部 6266 個 selected output section 的 name、VMA、size、bytes，並核對 73672 bytes 的既定 digest。檢查七個 leaf 完整原址 bytes、11 個 JAL opcode/rd/target、無 PT_LOAD。strict no-relax 缺失集與 14 個 witness 名稱精確相等；分別去掉三個 GP witness 須有唯一指定 undefined；三者加一須由各自 leaf bytes 拒絕，gp 加一須由 gp symbol 拒絕。另有 JAL rd 與非 leaf bytes 定點突變。這些不是窮舉負例，不證明 live gp。

輸入邊界：逐一 pin 六、七 leaf C/C++ unplaced 和 aliases objects，亦 pin 四 leaf objects、直接使用的 audits/probes、mapping、reference BIN、parser 和 D754 源碼；linker 記錄 hash/version 而非認證。pins 只是身分而非來源信任根；間接 Python 依賴與原始來源 scripts 並未全部 pin，假設執行時沒有並行修改。結果不能從既有 object 反推完整編譯來源或轉換正確性。需在可信隔離複本重新編譯並審核完整來源/flags/轉換後才能擴展結論。
