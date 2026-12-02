# Seven-leaf 離線 linked-image 診斷

```powershell
python -B experiments/v4160-seven-leaf-image/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

本次 fresh normal / `-O` 收據為 `result-stderr-normal.json` 和 `result-stderr-optimized.json`，C/C++ 各 14 個缺失符號負例及完整 linked-image 檢查完成；整體仍因 provenance 與 incomplete flags 未解決而 fail-closed、exit 1。舊收據未覆蓋，均非獨立證明。測試：`python -B experiments/v4160-seven-leaf-image/test_diagnostics.py`（亦加 `-O`）。

僅逐一 missing undefined diagnostic 負例使用 `--no-relax --no-check-sections`（LLD `--help` 確認後者為不檢查 section overlap）：未 relax 的 10-byte leaf 自然與鄰近位置重疊。此負例只驗符號缺失，**不驗 section overlap，也不證明負測可刷寫**。baseline、actual final 的 placement、overlap 和其餘 guard 均未放寬。

每個負例嚴格要求 exit 1、空 stdout、唯一指定 undefined error、逐 mode/name 固定 caller 和 reference 數量；固定表由先前本地 `result-p3-receipt-normal.json` 逐項觀測轉錄，並以該收據的 C/C++ 全 28 個實例回歸核對。這是本地固定身份，不是外部來源證明；C++ TX caller 含完整參數，其餘模式同名，三個雙 reference case 精確要求兩個。僅兩個已知缺失符號可選擇出現固定的 `>>> did you mean: <指定符號>` 和緊接的 `>>> defined in: <同一 aggregate object>` 兩行 note，不接受其他 suggestion、error 或 warning。收據記錄各 case stderr；synthetic tests 涵蓋混合 errors/warnings、陌生 suggestion 等。

所有預期成功的直接 subprocess 均經同一 helper 檢查 exit 0 及完整 stderr，並在收據 `subprocess_checks` 記錄命令、實際和預期 stderr。LLD 正向 selected link 及 TX link 實際固定輸出 `ld.lld: warning: cannot find entry symbol _start; not setting start address\n`：僅這些 link 精確允許這一整段警告（未指定 entry 的離線 ELF），多出或變更任何內容均拒絕；其餘命令要求精確空 stderr。fake warning 測試核對各調用類別的完整錯誤；缺失符號負例仍使用專用完整 diagnostic parser。三個 Python child（six/seven audit、TX proof）透過 probe 內嵌 wrapper 以父程序 `sys.flags.optimize` 數量的 `-O` 啟動；wrapper 在暫存 side-channel 寫出實際 optimize，父程序校對後記錄。wrapper 設定腳本 argv、script directory 和 `__main__`，再以 `runpy.run_path` 執行；TX proof 腳本新增 hash pin。wrapper 是 probe 的一部分而非獨立信任根；Python、child 腳本及其依賴仍須信任，side-channel 並非對抗惡意 child 的證明。此方式只確認直接 child，完整 review 的更深層 subprocess optimize mode 尚未驗證或修復，不可聲稱全子程序皆繼承 `-O`。

每次執行對固定身分的六及七 leaf C/C++ aggregate objects 實際連結；對七 leaf 執行 strict undefined 清單及 14 個逐一缺失 witness，並 relaxed link 比較六 leaf baseline 的全部 6266 sections 名稱、VMA、長度及 bytes、固定 digest；檢查七 leaf 原址與 11 個 JAL opcode/rd/target、無 PT_LOAD。另實際執行七 leaf witness 偏移、gp、JAL rd、section、兩個 opaque payload、TX 和 coverage 等定點負例，核對指定錯因。

只從此次七 leaf ELF sections 及兩個各自獨立 hash pin 的 opaque payload 建立零初始化 buffer，不用 reference bytes 填充；另以 C/C++ 編譯原 TX builder 並提取，覆寫 TX 範圍、驗證 coverage，最後逐 byte 比較完整 76800 bytes 的 pinned reference。暫存 ELF 自動刪除，image 僅在記憶體內。

本實驗不重新編譯 aggregate；七 leaf audit 僅部分審查，來源 provenance 與 incomplete flags 未解決。hash pins 識別輸入而非外部信任根；Python、LLVM、部分 audit/proof/branch scripts 及其間接依賴均為信任邊界，linker hash/version 僅記錄，不認證工具。假設執行期間無並行修改。定點負例並非窮舉；這不是純來源 image、執行行為或硬體驗證，也不代表可刷寫。未執行韌體、模擬器或硬體。
