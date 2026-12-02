# 566 bytes 與 V4.1.60 候選的 linker 歸屬（離線診斷）

結論：**既有 V4.1.60 full-source candidate 的這 566 bytes 已經來自這兩個 source units，並非 full-image-payload 的 opaque carrier；不需要也不能簡單把第二份物件加到 aggregate。** 這不等於完成全映像直接物件連結或功能驗證。不要混淆另一個 V4.1.00 CH32V208 candidate。

可重播（輸出只放在新建的專案外暫存目錄；工具路徑依本機調整；勿用 Python `-O`）：

```powershell
$tools = 'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
$base = Join-Path $env:TEMP ('tsl9-layout-' + [guid]::NewGuid())
python -B scripts/build-compact-source-layout.py --tool-dir $tools --out $base
python -B experiments/callback-scheduler-original-link/candidate-probe.py --ndk-bin $tools --base $base
python -B experiments/callback-scheduler-original-link/check.py --ndk-bin $tools
```

2026-11 本機 C/C++ 均重播：compact layout 為 6266 段、73672 bytes，嚴格模式缺 7 symbols，診斷模式以 7 個數值 witness 連結；此 ELF 沒有 PT_LOAD，不是完整映像。48 段在 `[0x901a,0x9250)`：20 個 callback 段 `[0x901a,0x9124)` 共 266 bytes，28 個 scheduler 段 `[0x9124,0x9250)` 共 300 bytes。緊鄰的 main-family 段止於 `0x901a`、從 `0x9250` 開始。layout 對這些段逐一 KEEP，並按位址配置；重建器檢查全段不 overlap。`verify-source-aggregate.py` 依 source-build manifest 編譯 `callback_table.c` 與 `scheduler.c`，再以 `ld -r` 聚合：這是原物件 sections 經部分連結，不是本窗口從 BIN 摘錄。`build-source-spans.py` 再從該診斷 ELF 萃取連續 spans，full-image builder 以 bytes 組裝並和另一個 conditional diagnostic link 比對；因此最終 BIN 是 byte assembly，不能稱為最終 full-image 直接 link 原 objects。其 3128-byte 特別 payload 範圍為 `[0x14056,0x14c8a)` 和 `[0x1a69c,0x1a6a0)`，均不交本窗口；其他 opaque sections 不因此獲得語意。

## 實測障礙

* 未排除 aggregate、直接再加兩個新物件：C/C++ `ld.lld` 均報 duplicate symbol，例如 `tsl9_callback_external_9124`。不是 address overlap 後才失敗。
* 對 48 個 layout selector 使用 `EXCLUDE_FILE (*candidate-aliases-{c,cpp}.o)`，再加入新物件：均仍報 duplicate symbol，例如 `tsl9_callback_table_entry_901a`。selector 排除並不移除輸入物件的全域定義；不可用 `--allow-multiple-definition` 隱藏來源歸屬。這裡測的是 linker script 的 `EXCLUDE_FILE`，不是假定存在通用 `--exclude` 參數。
* `llvm-objcopy --remove-section` 對 aggregate 剔除 48 段失敗：`.text.tsl9_callback_state_10780+0x10` 有 relocation 指向將被刪除的 `tsl9_callback_external_9124`。單純移除會破壞外部 references；不能推論移除後 relink 成功。
* 較正確的後續實驗是 **在部分連結之前** 從 aggregate 輸入清單排除這兩個 unit，再加入新編譯的實際物件，保留 aliases、relocations 及原位 layout；逐段檢查 symbol ownership、其餘段、嚴格未定義項及整體輸出。現有 probe 沒做此修改，也未證明其可行。

獨立 `check.py` 的 C/C++ 靜態原位連結在本機成功，566 bytes SHA-256 `26e0e349ace4cf2780c4e1edea385e0ec8eb5c8fe1175013dbbc36f4e3e49797`；三個 mutation 及缺物件測試拒絕。其 synthetic probe/stub 不代表真實 resident service；原始碼含架構組語，不能據此推論 ABI、實機執行、ROM/IRQ/OTA 或可刷寫性。未更改產品或硬體，未執行目標。
