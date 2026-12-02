# Dependency closure：未閉合；單一 branch 原型

**結論：不能啟用八 image 入口。** 本目錄只證明固定本地 `scripts/verify-tx-branch-images.py` 的 `check_branches` 可從已驗證的記憶體 bytes 載入並檢查兩個固定指令；不是 image 驗證、韌體執行或硬體測試。PIN 是舊 probe 的本地觀察而非外部信任根。固定 branch bytes 是測試向量，並未從 image 取得。舊 image 入口仍停用；整體 `passed: false`，branch 原型成功不表示 image 通過。

## 靜態已知依賴（歷史不可達程式碼，不代表執行證據）

相對於 repo，除非另註。`experiments/v4160-eight-leaf-image/probe.py` 在任何工作前無條件 raise。以下為其後靜態路徑及其已檢視子節點，**不是遞迴完整清單**：

* Python child：`experiments/v4160-six-leaf-aggregate/audit.py` → runpy `experiments/v4160-four-leaf-pic-aggregate/audit.py` → runpy `experiments/v4160-a968-b3e4-pic-aggregate/audit.py`；各自從對應 run/work tree 載入 `tree/src/native/tx_candidate/postpass/elf32.py`。`experiments/v4160-seven-leaf-aggregate/audit.py` → six audit 和 seven work tree parser。這些 audit 讀取各 run 的 `aggregate/NOT-FLASHABLE-{unplaced,candidate-aliases}-{c,cpp}.o` 等資料。
* Python child：`experiments/tsl9-tx-whole-inline/verify.py` 讀相鄰 `tx.c`，以 `clang`、`llvm-readelf`、`ld.lld`、`llvm-objcopy` 編譯 C/C++、鏈結和反例；產生臨時 `tx.c`, `tx.o`, `link.ld`, `tx.elf`, `tx.bin`，讀取傳入 reference。
* 直接 runpy：`experiments/v4160-four-leaf-pic-link/probe.py`；`experiments/v4160-four-leaf-relax-ab/probe.py` 在模組頂層再 runpy 前者；執行其 main 時前者啟動 four audit 及 LLD，後者啟動前者和 LLD。兩者使用 four run parser、mapping、reference、objects。直接 runpy four run parser 和 `scripts/verify-tx-branch-images.py`。runpy 與 main 的分支需區分：僅載入並不等於執行 main。
* image 本身直接呼叫 `ld.lld`, `clang`, `llvm-readelf`, `llvm-objcopy`，其工具目錄、Python interpreter/stdlib、工具 loader/DLL 未 pin；其 C source `experiments/tsl9-tx-whole-inline/tx.c` 未被該入口 pin。四組 run 的 16 個物件名稱與 pin 由舊 probe `OBJECTS` 或相鄰 snapshot-feasibility 的 `expected-manifest.json` 列出；主要 link 使用 seven/eight candidate-aliases C/C++，選區讀 four candidate-aliases。此處未重新聲稱物件來源已驗證。
* 其他已知資料：four `tree/src/compact-layout.json`、four/six `reference.bin`、`src/native/tx_candidate/full-image-payload.json`；臨時 linker scripts、ELF、TX 物件與 binary；舊 probe 的 `PINS` 亦列 seven `probe.py`、`v4160-d754-pure-c/leaf.c`，這是 pin 清單，不等同可達執行。可能有更多 runpy、動態 import、讀寫和 compiler include；未完成遞迴求值，不把這份表當完整閉包。

## 證據分類與 plan

本輪無舊程式 instrumented execution。鄰近 `v4160-eight-leaf-image-snapshot-feasibility/README.md` 記載 16 個 ET_REL 的先前受控 LLD 測試，屬其程序級記錄，不是 OS process/read trace，也不建立工具可信度或本輪閉包。不可用 monkeypatch 宣稱監控所有 descendants。

最低限度的 branch 計畫：data、ref、candidate 均在執行前要求確切 `bytes` 型別（拒絕子類）；實際 `verify` 將 bytes image 切片傳給 checker，因此 candidate 也是 bytes。只允許固定 SHA 的完整 script bytes；讀取時拒絕明顯 symlink/reparse，hash 後直接 compile bytes，`__name__` 非 main，僅調用 `check_branches`，不執行其 CLI 或重讀 path。固定程式使用 Python stdlib 的 argparse/hashlib/json/pathlib；信任 interpreter、stdlib、OS 和執行環境，本方案不是惡意 Python 沙箱。`lstat` 與讀取之間仍有競態，hardlink、祖先置換及惡意 OS 不防；hash 綁定的是實際執行的 bytes，不認證來源。若欲擴展 image，必須先以不可變隔離檔案樹、handle-based no-follow、工具和 loader/stdlib pin、限制環境與完整遞迴 dependency/寫入策略閉合，並以可信 OS isolation/monitoring 分別驗證；未完成前繼續 fail-closed。

## 驗證

`python -B experiments/v4160-eight-leaf-image-dependency-closure/test_probe.py` 與 `python -O -B experiments/v4160-eight-leaf-image-dependency-closure/test_probe.py` 各 9 tests，Windows 本機檔案及祖先目錄 symlink 建立權限不足各 skip；合成 `lstat` 對檔案及祖先 reparse attribute 的 guard 測過，不是實際 junction 實測。惡意 bytes 子類及自訂物件在三個參數位置均於執行前拒絕且未觸發方法；以測試專用 mock PIN 接受隔離 script bytes，確認缺失 checker symbol 明確拒絕，而非先被 hash 阻擋。測試將原檔 copy pin 後改寫，證明呼叫使用記憶體舊 bytes，並拒絕再 pin；加入 nested import、exec、額外 subprocess 的改版皆在 compile 前以 exact `script pin mismatch` 拒絕。這些僅證明修改後的程式整體不符 pin，**不是**對任意已 pin 惡意程式的 import/subprocess 沙箱或完整 process trace。錯誤 branch 以 exact `not BLTU/BGEU` 拒絕。正常及 `-O` 原型各輸出 `branch check passed`。未執行八 image、舊 audit、工具鏈、固件或硬體；不寫舊 run 或 src。
