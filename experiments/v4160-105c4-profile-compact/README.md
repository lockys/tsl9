# 0x105c4：離線 profile 局部重播

從 repo 根目錄（Windows；不需要網路、Git、安裝或 target 執行）：

```text
python -B experiments/v4160-105c4-profile-compact/probe.py
python -B experiments/v4160-105c4-profile-compact/test_probe.py
python -OB experiments/v4160-105c4-profile-compact/test_probe.py
```

Probe 不接受參數。成功僅表示 `LOCAL_EVIDENCE_SUCCESS`：exit 0、stdout JSON、stderr 空；錯誤 exit 1、stdout 空、stderr 診斷。JSON 中 argv 含本機及臨時目錄路徑，公開前需去識別。臨時檔自動清理。測試從 source bytes 載入 probe，不信任 pyc；normal 和 `-O` 均運行所有負例，亦各自啟動兩種 probe 模式。無 Python `assert` 語句。

## 依賴及 SHA-256

下列檔案為執行必要輸入（前三項及 clang 均強制 pin，前後重讀；缺失或錯 hash 即失敗）：

* `src/source-build-manifest.json`: `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`
* `experiments/v4160-new-leaf-turn/leaf.c`: `e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff`
* `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`: `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`（76800 bytes）
* `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe`: `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`（NDK clang 18.0.2）
* 本目錄 `probe.py`: `da968eac66fb899322f04901174b54161a56cd7f4db9a5f059f22f806d59895f`；`test_probe.py`: `04dc0e74723bc1eaef3513e987f39e390b08b985d1fdb9c4aaff1e616b3d360d`。兩者為記錄，不是自驗 pin。

另需 Python 3 和標準庫（本次 3.11.15）、Windows／檔案系統／暫存／subprocess，以及 clang 的動態載入依賴；這些未 pin hash，屬信任邊界。不需要第三方套件、其他 experiment 或 `formal-transform-proof/leaf.c`、linker、ELF 外部工具。hash 固定身份而非證明來源或已發布；假設無惡意並行修改。

## 方法與結果

單次讀入並 pin candidate bytes，寫入臨時 `leaf.c`，每次編譯後檢查快照，結束再驗原始三項及 clang。實際照 manifest `queue-consumer-a0-a5` 的完整有序 C11/C++17 profile（45/46 項）執行 clang，加 `-Dleaf=tsl9_feature_state_records_provider_105c4 -nostdinc`；真負例另加 `-DNEGATIVE`（source 的 `==5`）。限定環境、stdin DEVNULL、60 秒 timeout；compiler 必須 exit 0 且 stdout/stderr 均空。

以小型標準庫解析器檢查 ELF32 little-endian RISC-V ET_REL、sections 邊界及 inventory、symbol table 的 `1 <= sh_info <= symbol 數`、全零 symbol 0、`sh_info` 前皆 LOCAL 且之後皆非 LOCAL、`.leaf` 的 executable/alloc metadata、唯一 GLOBAL FUNC 大小及位置、其他 globals/allocatable contamination、無 relocation section、addrsig 指向該符號。這不是通用對抗性 ELF 驗證器。以 BIN base `0x8000` 取 `[0x105c4,0x105d0)`，C11/C++17 的 12 bytes 均為 `034535007115133515008280`；object SHA-256 均為 `4be6126f10b851cc7729d4579fccb9c66330b5fa604b861881e48e863a8e440c`。同 compiler 的兩個 `==5` 負例為 `034535006d15133515008280`，結構檢查通過但因 bytes 不同拒絕；object hash 均為 `c3228feb82d54369ddca5bd0eba0aa8acc07de5de386aa8cada9004b035ad074`。

測試攔截**真正 subprocess argv**，獨立讀取及 pin manifest/source/BIN、以另一最小解析段抽取實際 object `.leaf`，逐項對照 ordered flags、額外參數、snapshot 和 BIN；另測每個輸入及 clang 缺失／錯 hash、截斷 object、錯 section／symbol／relocation／bytes、snapshot 污染、CLI 錯參數、子行程失敗／stdout／stderr／timeout。四個真實 object 亦逐一 raw mutation 測試 `sh_info` 越界及偏移、symbol 0 各欄位和 local/non-local 分區兩側；normal 與 `-O` 均執行。這是交叉檢查，不是第二個完整 ELF 驗證器。

`-Dleaf=...` 是**實驗用 symbol rename**，不證正式 remap 或 owner；沒有原址 link，不證 ABI、live 行為或完整 BIN，不代表正式整合、目標完成或可放寬 guard。局部 success 與整體 goal 分開。
