# RF_Tx alias：C/Python 有限合成差分

本次沒有足夠的指令 interpreter，故沒有宣稱執行候選 machine code。以既有 `experiments/tsl9-resident-copy-reference/src/reference_copy.c` 的 effect model 與 `scripts/rf_tx_copy_model.py` 比較，並沿用 `analysis/rf-copy-helper-provenance.zh-TW.md` 的固定 bytes 靜態來源；兩者均是人寫模型，不是彼此獨立的硬體驗證。C probe 人工實作 RF_Tx 的載入與前兩次 store，只有 helper 由既有 C model 執行；所以 callsite machine ordering 仍依靜態解碼，不是指令動態證明。

固定 64-byte 合成 RAM、六組 length 0/2/4：P 自覆寫、來源與 header 別名、正反向 overlap、獨立來源。每組建立小端 `[W]=P`，先固定已載 P，寫 type/length，再調用 C helper；比對完整 RAM、每次 READ8/WRITE8 的 PC、地址和動態讀值，以及 Python 模型結果。P=W-2、source=W-1、length=4 的 word 成為 0x04040404，因 length store 先覆寫來源，forward copy 傳播該值；P=W 時目的地仍為原 P+2。它們不代表實際可達或成功初始化。

C provider 把 `0x4002420c` 明確當作獨立假 word，初值 0x12345678，檢查 read、寫零、FENCE.I、逐 byte 讀寫、恢復和 return 的順序，包含 length 0；未賦予 MMIO 硬體語義，也未測 MMIO alias、fault、中斷、其他 calls 或後續 64e5c reload。地址、長度皆為有限非環繞有效 RAM，不推論其他輸入。

Windows MSVC 重現（從 repo 根目錄，需 VS 2022 BuildTools 與 Python）：

```powershell
$vs='C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools'
Import-Module "$vs/Common7/Tools/Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$d=Join-Path $env:TEMP 'rf-copy-probe'; New-Item -ItemType Directory -Force $d | Out-Null
cl /nologo /TC /std:c11 /Iexperiments/tsl9-resident-copy-reference/src /Iexperiments/tsl9-boot2580-uid-helper/src /Iexperiments/tsl9-boot2580-command-adapter/src /Fo"$d/" experiments/tsl9-resident-copy-reference/src/reference_copy.c tests/rf_copy_reference_probe.c /Fe"$d/probe.exe"
$env:RF_COPY_PROBE="$d/probe.exe"
python -B -m unittest discover -s tests -p test_rf_copy_reference_diff.py -v
python -B scripts/check-rf-copy-provenance.py
```

差分測試未設定 `RF_COPY_PROBE` 時會明示 skip，不應將 skip 當成通過。未連接硬體，未修改產品。
