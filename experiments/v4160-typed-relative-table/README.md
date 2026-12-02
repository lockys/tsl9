# v4.1.60 0x1a6a4 型別化相對位址表

以一般 C `const int32_t[5]` 建立原位址 `0x1a6a4..0x1a6b7` 的五個有號 32-bit 相對值，分別指向 `0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748`。這是獨立資料實驗，並未整合或拆分既有 24-byte opaque owner，前面 `0x1a6a0..0x1a6a3` 不在範圍內。它替代的是已被 opaque 保存的 20 bytes，**不增加已覆蓋 byte 總數**。

以 C11 和 C++17 交叉編譯 RV32、各自放置為唯讀 ELF section；核對原始 decoded BIN 的長度、SHA-256、section 型別／位置／旗標／長度、20 bytes、五個解碼目標，並各自重新編譯五種單項目標偏移突變，確保只改變對應欄位且均被拒絕。實驗檔案均建立於系統暫存目錄，不輸出候選映像：

```powershell
$llvm='C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -I -B experiments/v4160-typed-relative-table/verify.py --tool-dir $llvm
python -I -OB experiments/v4160-typed-relative-table/verify.py --tool-dir $llvm
python -I -B experiments/v4160-typed-relative-table/verify-overlay.py --tool-dir $llvm
```

`verify-overlay.py` 重新建立既有 C/C++ 診斷 ELF，確認唯一舊 owner 的 24 bytes 等於原始 BIN；記憶體替換比較全部 73,672 bytes 後，於系統暫存目錄從 aggregate object 剔除舊 section、編譯 4-byte prefix 與型別化表，重新連結實際拆分的診斷 ELF。兩種模式均驗證 6,267 sections、73,672 個選定位置與既有診斷基準逐 byte 完全相同、strict link 仍缺少七個相同外部符號、無 PT_LOAD；5-byte prefix 的重疊反例遭 linker 拒絕；第一項目標的突變則確認只改變該 4-byte 項目，且被原廠表格比對拒絕。上述基準並非原廠 BIN 的全部逐 byte 還原：另外直接比較原廠 BIN 後，73,672 個已選 bytes 中有 93 個差異，精確落在既有 TX 差異的五個區間 `[0x8a7f,0x8a81)`、`[0x8ad3,0x8ad5)`、`[0x8b11,0x8b12)`、`[0x8b13,0x8b5c)`、`[0x8b5d,0x8b6c)`；不據此宣稱 TX 功能等價。驗證器拒絕非 PROGBITS 的選定 section，並檢查替換 section 為唯讀配置資料。`prefix.c` 在暫存重連時以組譯別名保留舊符號 `tsl9_opaque_gap_0001a6a0`，檢查其位址、大小、類型與 binding 不變，並用獨立 C 物件驗證外部重定位解析至原址。此 24-byte 符號跨越 4-byte prefix 與 20-byte table 的兩個 section，對其他 linker、工具或所有消費者的相容性仍未證明。暫存 ELF 不保留，正式整合仍需評估跨 section 符號、更新來源與 mapping 的 hash 封存及 carrier 稽核規則。

此表使用固定座標常數，**沒有** `experiments/tsl9-relative-table-1a6a4/` 的 linker relocation 與目標符號繫結；目標函式搬移時不會自動更新。目標程式內容、可達性、完整 provider、韌體執行或硬體行為均未證明，不能用作刷機安全證明。後續整合須獨立拆分 opaque owner 並檢查無重疊及既有選取 bytes 不變。
