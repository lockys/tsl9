# BD5A / BD64 toggle：有界離線探測，未通過

**狀態：INCOMPLETE_FAIL_CLOSED。** 這不是可接受的四 section 連結證明，也不是完整重播器。`probe.py` 即使探測成功也固定以非零退出；不得把 JSON 當成通過結果。尚未實作可信的原 section 擷取及只選兩個 caller section 的連結，亦未核對連結後 46 bytes，不能降低門檻宣稱成功。沒有人工重寫或製造 caller asm；只有兩個候選 leaf 是純 C，原 caller 使用 inline asm。

## 已做的事

使用工具索引指定的 NDK Clang，執行前驗其 SHA-256 `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`；固定 `stdint.h`、原 source、兩個已提交候選、BIN 和 ELF reader 的 SHA-256，從已驗 bytes 建立各自 source 快照，再分別編譯 C11、C++17 的完整 caller 和兩個 leaf。source pins 與提交 `860eb301dec8a8ac3885afe75de63656000c195f` 的候選紀錄一致，不在此執行 git：

- `src/native/receive/action_dispatch.c`：`9e90217aa02b7e20fdd444a7a637d60c18a9b4da364c4337fe1004012aa06f23`
- BD5A `candidate.c`：`bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7`
- BD64 `candidate.c`：`9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd`
- 原 BIN：76,800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、假設基址 `0x8000`。

caller 使用現有 `experiments/tsl9-action-dispatch/spec-v1.json` 記載的 profile；leaf 使用 medany，BD5A 額外固定 x11–x14，並透過 `-D` 將函式名稱與資料符號映射到要求的名稱。具體命令、section / FUNC / caller relocation、leaf 原始資訊、object hashes 及 BIN 原 bytes 記於 `probe-normal.json` 和 `probe-opt.json`。不宣稱兩種 profile 等價，也不宣稱呼叫 ABI 正確。每次新 probe 子目錄保留完整未選 caller object、其他 object 和 source 快照；不刪除未選 sections。檢查的 caller 選定 section 各有一個零 addend JAL relocation，分別指向 BD64 和 BD5A，placeholder 的 rd 分別為 ra 和 x0。此為 ET_REL 的前置觀察，非已連結 caller bytes 的相符證明。完整 caller object 每種語言各有 517 sections、252 relocations；未驗證其餘 relocations 或 ABI。

## 缺口（均未完成）

- 未取得能證明 provenance、沒有不受支持 section 或 reference 被盲目 discard 的兩個 selected 原 section；沒有完成 `ld.lld --no-relax` 四 section 連結、ABS `0x2000bf13` witness 或 no-PT_LOAD 確認。
- 未完成全 symbol/undef、leaf FUNC/section/anchor/type/addend 及不同 HI/LO 的嚴格驗證；leaf 記錄只是觀察。沒有全體 unexpected sections/relocations 的拒絕驗證。
- 未驗證 linked ELF 46 bytes；`original_bytes` 只是 pinned BIN 的兩個切片。
- 未執行 `+0x1000` shared data、getter/setter 位置 `+2` 的連結負例。未實作四 ELF 的完整矩陣與 zero-matrix 拒絕。

`test_probe.py` 的 9 個小型單元測試只測選定 caller 檢查邏輯與測試 runner：包括錯誤/重複符號、缺 relocation、錯 addend 和空測試 suite；空 suite 測試不等於完整 zero-matrix 測試。普通及 `-O` 各 9 項通過；這不證明缺失的連結工作。

## 離線重播（Windows）

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -B experiments/v4160-bd5a-bd64-toggle-link/probe.py
& $py -B -O experiments/v4160-bd5a-bd64-toggle-link/probe.py
& $py -B experiments/v4160-bd5a-bd64-toggle-link/test_probe.py
& $py -B -O experiments/v4160-bd5a-bd64-toggle-link/test_probe.py
```

前兩項按設計退出 1；後兩項測試退出 0。每次 probe 均在本目錄新增唯一子目錄並保留產物，不執行產生的 RISC-V 程式。沒有安裝、連網、模擬或燒錄。Python 的工具索引只有路徑、沒有預先記錄 SHA，JSON 中其雜湊僅為本次觀察，並非 index pin；其他 OS/DLL/工具依賴亦未固定。假設本地檔案在檢查和使用期間不被並行替換；此工作區不是安全 sandbox。
