# B0B0：有限離線連結探針（未完成）

整體結果**永遠是 `INCOMPLETE_FAIL_CLOSED`、exit 1**，包括所有有限正負例都完成時；測試包裝全部通過才 exit 0。這不是 formal ABI、目標硬體行為、可執行映像或完整 firmware 的證明；不執行、模擬或燒錄目標。固定 x11–x14 僅為實驗設定。無 PT_LOAD。

## 有限證據與限制

- 固定兩份 manifest、正式 data unit 和 origin、leaf、BIN 與 ELF reader 的 SHA-256。對完整 data unit，使用 manifest 原有 C11 和 C++17 profile 各編譯一次；以 `-nostdinc -isystem` 明確指定臨時 snapshot，只放 hash 固定的 Clang `stdint.h`，`-H` trace 必須恰好只有該 snapshot。leaf 同樣使用此受限 include 和 trace。snapshot 在每次編譯後重驗 hash。`data.o` 的 initializer symbol、section、全部 128 bytes 與無該 section relocation 都檢查，並以原始 ELF bytes 變異驗證拒絕。這不宣稱其他 data unit 的語義或初始化執行行為。
- leaf ET_REL 驗證 candidate 的有效 section index、section type/flags/address/size/alignment/link/info/entry-size、symbol metadata，並驗證**整份 ELF**恰有兩筆 relocation，RELA section linkage/size/metadata，HI type 23 指向 undefined destination，LO type 25 指向原始 local `.Lpcrel_hi0`。對實際 `leaf.o` 作獨立 raw ELF mutation：invalid index、section type/size/flags、relocation owner/type，以及新增第二個有效 relocation section，要求指定原因拒絕。
- `ld.lld -r --gc-sections` 提取正式 data unit 的 RAM carrier（`.bss.tsl9_reset_ram`、NOBITS、35160 bytes），再連結 leaf。**原始 named `.Lpcrel_hi0` anchor 不被忽略**：先核對，並實際以原樣 `--emit-relocs` 最終連結、核對其 named LOCAL NOTYPE anchor、兩個 relocations 及 10 bytes。
- 另將暫存 joined ET_REL 的 anchor name/info 改為空名 LOCAL STT_SECTION，再實際連結驗證 TYPE25。**這是修改 fixture，不是 LLD 原始產物，也沒有 formal ABI 證據**。兩種形式的最終 `.text` 均逐 byte 比對 pinned BIN `0x30b0` 的 `97170020a38da7e28280`；符號、section、relocation、無 undefined symbol 與無 PT_LOAD 均檢查。
- `destination` 不只檢查 section index：獨立檢查 `ram.address <= destination < ram.address + ram.size`。對最終 ELF 的 destination value 保留原 section index、直接改 raw symbol bytes，測試相對 offset 0、last（接受）及 one-past、-1（因範圍拒絕）。這些是驗證器邊界 fixture，**不是**對變更後 relocation 的重新連結或一致性證明。真實連結使用 offset `0x7eeb`，錯誤 offset 實際連結後因 byte mismatch 拒絕；缺 provider、壞 alias、重複 provider 各實際連結並核對診斷；最終 ELF text raw mutation 必須因 byte mismatch 拒絕。
- 所有工具以關閉 stdin、擷取 stdout/stderr、120 秒 timeout、無 shell 呼叫；前後 pin 工具 hash。各階段 Python 輸出緩衝，後期失敗不釋出任何階段 stdout。測試在 C 路徑完成後、C++ 的 duplicate 階段注入失敗，並刻意先輸出 `PASS`，確定 stdout 為空且診斷不含 `PASS`。另分別模擬編譯或連結回報成功卻未產生 object，核對缺失的確切路徑及錯誤。臨時目錄在此目錄內並清除。
- 這些 hash 是可重播的身分檢查，不是工具來源、動態依賴或同機並行替換的可信證明；不是沙箱。原始 source/manifest 與 ELF reader 仍是必要的 repo 依賴。

## 固定依賴（SHA-256）

- NDK clang 18.0.2 `clang.exe`: `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`
- NDK `ld.lld.exe`: `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`
- 同一 NDK `lib/clang/18/include/stdint.h`: `7ce5540d5fb6e8da9760928e76cbdd5ebef329d701ad598d30d8e6f9d5d78b34`
- `verify.py` source: `05380b8f68469eac84148b4238bb6ba9ba1738a6785a43d930f6b7b04747ef61`
- `test_verify.py` source: `12558c258c418694fd7a24c355548bc70e189f942419984a9086a5c6470bfa7c`
- data source `02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec`; leaf `290336e8361500a563b725efed97714de0b293587fb79a3a2a762f2cc214d1ba`; ELF reader `00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141`; 76800-byte BIN `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。兩份 manifest hash 見 `verify.py`。
- Python 3（本次 3.11.15，標準函式庫），Windows 本機既存 Android NDK 27.1.12297006。無網路、無 Git、無安裝。

## 重播（Windows PowerShell，repo 根目錄）

```powershell
python -I -B -X utf8 experiments/v4160-b0b0-formal-carrier-link/verify.py --clang 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe' --lld 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe'
python -I -B -X utf8 experiments/v4160-b0b0-formal-carrier-link/test_verify.py
python -I -B -O -X utf8 experiments/v4160-b0b0-formal-carrier-link/test_verify.py
```

`test_verify.py` pin probe source bytes 並以 `compile` 直接載入，子程序以 source 作 `__main__`，執行前後重驗 hash，不依賴 pyc。子程序關 stdin、240 秒 timeout。測試有固定的 7 個完整 ID，核對實際清單、數量與無 skip。正常和 `-O` 各實際編譯並連結 C/C++ 和負例，測試包裝各 7 項通過。probe 按設計回傳 1，不能將此當作整體成功。
