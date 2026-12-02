# 原 TX alternate 的 compiler dependency 實測

`scan-native-dependencies.py` 明確排除 original TX alternative、compiler/NDK headers。本次獨立稽核 `scripts/build-v4160-original-tx-alternative.py` 編譯的 `experiments/tsl9-tx-whole-inline/tx.c`，不改建置器及候選。使用相同 target、語言及 standard flags，實際 `clang -MD -MF … -MT unit.o -c`；暫存 object 和 depfile 均刪除。不注入 sysroot。project、clang resource、NDK sysroot 外的依賴拒絕；所有實際依賴記錄絕對路徑和 SHA-256，compiler 本身亦 pin hash 與版本。比較是完整 JSON 精確比較，包含路徑，因此換機／換路徑須建立新基準，不能當作同一收據重播。

本機 NDK 27.1、clang 18.0.2 的 [實測收據](original-tx-dependencies-local.json)：C11、C++17 的 depfile **各只有 tx.c**，沒有 compiler resource 或 NDK sysroot header；這是本次實測的負結果，不是所有 TX 或所有 native 單元都沒有這些依賴。收據不能憑版本號認證 toolchain，基準來自本機，非供應商簽章。依賴在收集後重新 hash；不能排除編譯期間瞬時變更後恢復的競態，環境變數和 compiler 間接讀取但未列入 depfile 的檔案也未涵蓋。

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
python scripts/audit-original-tx-dependencies.py --tool-dir $llvm > tx-deps.json
python scripts/audit-original-tx-dependencies.py --tool-dir $llvm --compare tx-deps.json
$env:TSL9_LLVM_DIR = $llvm
python -m unittest discover -s tests -p test_original_tx_dependency_audit.py
```

測試以模擬 compiler dependency 證明同版本下 header bytes 改變會改變 pin，缺失與越界依賴被拒絕；實際 compiler 測試重播兩種語言並拒絕篡改的 pin。這只證明指定 TU 的前處理依賴，不是整個 APP 或 firmware 的 source proof，也不證明硬體、刷寫或執行；未操作硬體。
