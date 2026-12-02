# init-mask 靜態依賴 subset（未閉合）

`audit.py` 以 SHA-256 固定 reviewed pilot，透過其固定 tree-delta proof 一次載入 inventory 驗證的 snapshot、模型及 unit mapping，再從同一 candidate snapshot 檢查 source、header、manifest 的 C/C++ flags、直接 macro 選項及 literal includes。該 pilot 固定 source/header bytes；inventory 驗證其餘 tree。輸出含 bytes hash、flags 和 edges，不執行 source-prep、build script、compiler、target 或硬體，也不產生 target executable / firmware / object。

`native_io.h` 實際為 `#if defined(TSL9_IRQ_REGISTERS_HOST_TEST)`：profile 直接選項均未指定，但 compiler 預設、環境和完整 argv 未固定；兩個 branch 均不能排除，`test_io.h` 為條件依賴，不能宣稱不存在或不可達。這不是前處理器；參考 pilot 對宏旗標政策及限制的說明。

本機 observation 從舊 receipt 指出的 NDK 27.1 clang 18 resource `stdint.h` 開始，讀取 bytes/hash，先按 C phase 2 拼接反斜線加 LF 或 CRLF，再以 regex 遞迴觀察 include/include_next operand 的本機 resource/sysroot 字面候選，包含所有條件分支、缺失和非字面 operand；候選不是編譯器搜尋結果。這不是完整前處理器：不處理宏展開、註解或三字符；註解內的指令亦可能被誤報。對 resource `stdint.h` 的 `include_next` 特別從 sysroot 尋找；其他 include_next 保守列所有目錄。檔案數設上限。另記本機 `clang.exe` hash 和 NDK source.properties；**不是歷史認證**，也不是完整 toolchain pin。這些路徑僅作可選 local observation，不影響 snapshot 的固定身分；其他機器缺檔會明確報錯。讀取不具原子性，不防併發替換。沒有呼叫 clang，故無法取得 `clang --version` 輸出 hash：明確輸出 null，不把 executable hash 或 NDK 版本冒充 CLANG version hash。

目前尚未正式固定 compiler、完整 source/include sandbox、環境及預處理 argv，因此不呼叫 `-E -M`；字面解析亦不處理宏展開、條件求值、完整 include 搜尋、內建巨集或隱含依賴，不能自稱完整 closure。未來只有在具體依賴 snapshot frozen、隔離受控環境、禁止不安全旗標、設 timeout 後才可考慮只 preprocess；也不能據此自稱完整 toolchain。整體恆為 `passed:false` / exit 1。

```
python -B experiments/v4160-init-mask-preprocess-proof/audit.py
python -B experiments/v4160-init-mask-preprocess-proof/test_audit.py
python -O -B experiments/v4160-init-mask-preprocess-proof/test_audit.py
python -B experiments/v4160-nine-leaf-fresh-object-pilot/test_audit.py
python -O -B experiments/v4160-nine-leaf-fresh-object-pilot/test_audit.py
```

負例包含 pilot pin mutation、缺失 resource、file limit、未解析的 macro include 和缺失 literal include；pilot 自身測試另覆蓋 source/header、macro flags、unit mapping mutation。測試不涉及編譯或產生 target artifacts。
