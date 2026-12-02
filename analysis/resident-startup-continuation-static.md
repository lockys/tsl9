# Resident 入口與 0x9008 接續：有界靜態證據

## 身分與範圍

APP 位址以檔案 offset + `0x8000` 表示。實際原廠解碼檔 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin` SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；獨立候選 `artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin` SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。兩者長 76800 bytes，以下選定窗口相同；雜湊是檔案身分而非廠商簽章驗證。

## 交接與 frame

原 APP `186AA` 起建立 GP=`20004000`、SP=`20010000`，複製 `[1AB60,1ABE0)` 至 `[20004000,20004080)` 並清零 `[20004080,2000C958)`；設定 CSR 後 `18720` 以 JAL 呼叫時鐘碼 `1874A`，其 link 值為 `18724`。此處沒有為 resident 建立新 frame 或以 JAL 寫入 RA；若時鐘正常按該 link 返回，則 `18724..18730` 形成 T0=`9008`、寫 MEPC，並以 JAL x0 跳 `40000`。這些指令不決定其他暫存器、先前時鐘函式的所有副作用、IRQ 干擾或 resident 收到的實際值；不能把初始化時的 SP/GP 無條件視為實際交接值。CSR mstatus 是 OR-set，不是直接設定成常數。前述均為靜態路徑，非已觀察執行。

公開 SDK V1.40 HEX 的 SHA-256 為 `5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23`；既有獨立驗證在 [candidate entry](wch-resident-candidate-2026-10-21/resident-entry/README.md) 中解析該 HEX。其 `40000` 跳 `6E06E`，重設 GP/SP、複製初始化資料、呼叫 `6DFFC`，然後 MRET；該有界路徑未寫 MEPC。它有缺失的最後來源 word 讀取及其他明列記憶體／中斷前提。**這是另一個固定 SDK 候選，不是已安裝 resident 的 dump；不能推定原機行為或 ABI。** 即使候選有 MRET，也只有在前提成立且 MEPC 未被改變時才可能接到 `9008`。

## 9008 及直接依賴

依既有原始指令重定位與 [main family](main-family-2026-10-24/README.md)：`9008..901A` 減 SP 16、存 RA 到 SP+12、呼叫 `9250`，正常返回後呼叫 `8180`，若後者返回再恢復 RA、A0=0、SP+16 並 ret。這不是 resident 提供了有效 RA 或可安全返回的證據。

`9250..9290` 建立自己的 16-byte frame，依序呼叫 `18834, 9A42, 1973C, 9F4C, 131C2, 8E88, 9B4E, 9958, 9F12, 12D92, 14C8A, 154A6, 17040, 173A2`，恢復 RA/SP 後無 link 尾跳 `17BF6`。後續執行依每個呼叫正常返回等條件；完整依賴及動態 callback 未閉合。`8180..81AA` 建立 frame，設定 S2=`20000000`、S1=`40003000`、S0=`AAAA`；迴圈從當下 S2+0 載入並間接呼叫，再呼叫 `17002`、`12C58`，寫當下 S0 到當下 S1+0 並回迴圈。不可假設未知被呼叫者或中斷保留暫存器、指標有效或迴圈必然進行。

## 重現與界限

```sh
python scripts/check-startup-continuation.py --candidate artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin
python -m unittest discover -s tests -p test_startup_continuation.py
```

檢查器先分別固定兩個完整映像 hash，再比對 `186AA..18734`、`9008..901A`、`9250..9290`、`8180..81AA` 精確指令 bytes；它是指令窗口回歸檢查，不是完整反組譯器。語意與直接呼叫目標引用上述原始重定位證據；不宣稱自動驗證完整控制流。測試包括合成正例、每窗首末 byte 變異、截斷、錯誤 hash、實檔正例與互換檔案拒絕；實檔不在 checkout 時該部分略過。沒有目標執行、硬體連接或刷寫；原機 resident 身分、實際 frame、記憶體 ownership、完整 ABI 與啟動仍未知。
