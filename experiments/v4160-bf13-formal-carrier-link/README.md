# BF13 正式 reset-data carrier：局部診斷，未完成

**`probe.py` 永遠以非零結束，狀態 `INCOMPLETE_FAIL_CLOSED`，不是完整驗收。** 已能離線重新編譯及局部連結，但尚未建立完整 provenance 和所有要求的負例／harness。禁止把目前結果當成正式成功。沒有執行 target、安裝、網路或 Git 操作；linker script 和 build 產物只在本目錄臨時目錄產生，結束後刪除。

## 已觀察到

- 完整讀取並固定雜湊 `src/native/startup/reset_data.c` 和其 origin `experiments/tsl9-runtime-reset-clock/src/reset_data.c`，實際 bytes 相等。檢查本地 `src/source-manifest.json` 的 file 與 native unit 紀錄、空 replacements、雙方雜湊；檢查 `src/source-build-manifest.json` file、unit 和 `runtime-reset` profile。兩個 manifest 本身亦固定雜湊，但**只是本機快照的 pin，並非已發布 manifest 的來源證明**。
- 把完整 source bytes 寫入快照，各以 manifest 原始 C11／C++17 profile 編譯真實 ET_REL；並使用 `ld.lld -r --no-relax --gc-sections -u tsl9_runtime_reset_ram` 擷取。檢查兩者真實 `.bss.tsl9_reset_ram` 的 NOBITS/WA、大小 35160 (`0x8958`)、對齊 4，以及 offset 0、大小 35160 的 GLOBAL STT_OBJECT；GC 前後 section metadata、非 SECTION 成員不變，GC 中只有該 alloc section，無 relocation 或 undefined，global multiset 精確。完整 ET_REL 亦核對 initializer 128 bytes、stack 16 bytes、三個 global、alloc sections 與無 relocation。
- 獨立編譯既有純 C BD5A 和 BD64，透過 `-D` 精確映射到同一 undefined `record_flag_bf13`；各檢查原始 10 bytes、GLOBAL FUNC、HI20／LO12 relocation 與 anchor。葉函式使用 medany、`-mno-relax -Oz`，BD5A 額外固定 x11–x14，與 reset-data manifest 的 `runtime-reset` profile 不同；這不是跨 profile ABI 證明。
- final script 把兩 leaf 放 `0xbd5a`、`0xbd64`，把真正 GC carrier 放 `0x20004000`，在 RAM output section 內令 `record_flag_bf13 = tsl9_runtime_reset_ram + 0x7f13`。alias 是 section-relative GLOBAL NOTYPE，**不是 ABS**；carrier 是同一 NOBITS 的 GLOBAL OBJECT。兩語言 final ET_EXEC 無 PT_LOAD、無 relocation、無 undefined，alloc sections 和 globals multiset 精確。分別與固定 BIN 位址窗口逐 byte 相符：`97070020a38ca71a8280`、`170500200345f51a8280`，共 20 bytes。此局部 final 並未開啟 final GC。
- 各語言測試 95 個負例：錯 RAM base／offset（兩 leaf 機器碼皆變）、缺 carrier、重複 carrier、真實多餘 allocation；以及直接修改真 ELF bytes。full／GC／final 各測 RELR、DYNSYM、未知 section type、symtab entry 0 的每個 byte、local/global boundary、偽造 SECTION symbol、string table type 和 global binding；GC 另測 SECTION symbol 的 name、value、size、binding、other、index。另測 final section type、code、alias SHN_ABS、EFLAGS、PT_LOAD，以及兩 leaf 的 relocation addend／symbol。每種驗證錯誤指定原因；linker 錯誤檢查診斷。reader 僅允許此診斷理解的 section types，不支援 REL、RELR、DYNSYM 或未知類型；檢查 entry 0 原始 16 bytes、sh_info boundary 和 SECTION metadata。

## 執行與結果

以下使用本機已存在的 tool-index Python、NDK Clang/LLD，不下載或 fallback。`probe.py` 正常完成診斷時 stdout 為 JSON、stderr 空、exit **1**；其他異常也 exit 1，但 stderr 包含 `FAIL CLOSED`。測試包裝器只在確認診斷 JSON、完整目前矩陣、指定原因和 probe exit 1 後才 exit 0。它對 report 的每個欄位做刪除、對每個 object 加入額外欄位，並逐一變更兩語言 case、profile、pins、hash 和其他所有葉值，確認 harness 拒絕。report 的 pins 也與實際檔案內容核對；artifact hash 是本機觀察的固定預期值，不是 provenance 證明。

```powershell
$py = 'C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe'
& $py -I -B experiments/v4160-bf13-formal-carrier-link/test_probe.py 0
& $py -I -B -O experiments/v4160-bf13-formal-carrier-link/test_probe.py 1
& $py -I -B experiments/v4160-bf13-formal-carrier-link/test_stale_pyc.py 0
& $py -I -B -O experiments/v4160-bf13-formal-carrier-link/test_stale_pyc.py 1
```

四項本機實測均 exit 0；後兩項先在本新目錄創造「雜湊有效但內容惡意」的 reader pyc，控制組確認一般 import 實際執行該 pyc，再確認真實 probe 不受影響並仍 fail closed，最後刪除測試 cache。不得並行執行這兩個 pyc 測試；若 cache 目錄已存在則拒絕、不覆寫。兩測試共用同一執行路徑：先驗證 probe 原始 bytes 的 hash，將該批 bytes 送入子程序執行，並嚴格檢查相同 report schema；不以驗證後重新讀取的 probe 路徑執行。probe 讀取 pin 過的 reader bytes，再直接 `compile`／`exec`，不 import 它；`-I -B` 隔離 Python 環境且不寫 pyc。測試本身不是完整抗惡意 Python/OS 證明。

本機兩種語言的 full、GC、final SHA-256 分別為 `981e3773fbf09116267558aae6876a9a04c481f195b7a041ef8738f3d71b5eb1`、`aed941b55469c0e76af7587650e378b3bc4fff27ee316669ce9a033e1db60cf3`、`bfe0e0df062c0204c9fcf6c8a7159cb46df90d4ffd87060404012bd47d5d9b00`；臨時 ELF 未保留。這只是本次觀察，不代替重播。

## 尚未閉合與限制

1. 未獨立證明兩份 manifest 是已發布版本，也未證明完整 source provenance 的發布鏈；本機 manifest pin 和自我一致不是信任根，因此不可報 PASS。
2. 完整 object 的非 alloc metadata、所有 ELF 結構與 extent、所有 raw symbol/section 關聯及 mutation 尚未完整建模；reader 只是有界 reader，並非不可信 ELF 的通用安全驗證器。缺少完整 mutation 與 include 注入負例等；不能把目前負例稱為完整指定矩陣。
3. 編譯器使用經驗證快照、固定 resource-dir、`--no-default-config -nostdinc -isystem -H` 及 subprocess 環境 allowlist，trace 精確核對 reset 的 resource `stdint.h` 和 leaf 無 header；`-H` 不是 sandbox。source、tool、header 檔案驗證與使用間仍有 TOCTOU，假定執行期間無並行替換；Python、OS、DLL 等未完整 pin。hash 不是供應鏈認證。
4. 這是 reconstruction 的診斷連結，不是原始 owner、完整映像、硬體狀態、RAM 初始化值或 ABI 的證據，也不是可刷寫 firmware。
