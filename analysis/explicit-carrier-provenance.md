# V4.1.60 APP 明示 opaque carrier 局部盤點

這不是完整原始 bytes 盤點。依 `scripts/build-v4160-source-candidate.py` 的實際組裝順序，APP 半開區間 `[0x8000,0x1ac00)` 共 76,800 bytes；`build-source-spans.py` 提供 73,672 bytes，另外兩個區間共 3,128 bytes。第一段 `[0x14056,0x14c8a)` 雖存在於 `src/native/tx_candidate/full-image-payload.json` 作為 byte 比對基準，實際輸出來自建置腳本串接的編譯片段，不能把整段計成執行時 carrier；第二段 `[0x1a69c,0x1a6a0)` 四 bytes 直接取自該 JSON。靜態 byte 重現不等於語意重建。

選定 spans 之中，`src/native/receive/opaque_allowed_gaps.c` 明示 31 個原始 byte 區段，共 121 bytes。下列命令列出這 31 段與上述四 bytes 的確切半開位址、來源和逐段 SHA-256，並對完整候選映像逐段比對；完整映像 SHA-256 亦固定。它不修改映像、不操作硬體：

```sh
python scripts/audit-explicit-carriers.py artifacts/offline-images/ID2966-V4.1.60-tx-integrated/NOT-FLASH-VALIDATED-tx-integrated.bin
python -m unittest discover -s tests -p test_explicit_carrier_audit.py
```

檢查器固定 source-build manifest 雜湊，核對 opaque C 來源雜湊、宣告數與 initializer、JSON 兩個範圍的長度及雜湊，並拒絕該局部盤點的缺漏、重疊、污染、錯誤映像。輸出是可重現的靜態盤點，不是所有原始 byte 的上限：其他 source units 可能包含原始指令或資料，且本檢查未將 6,266 個已連結 section 一一歸屬至原始單元，也未稽核所有內嵌機器碼。要完成全 APP provenance，須追蹤 aggregate 各輸入物件及每個輸出 section、遷移與 TX postpass，並分析各來源中 raw byte／指令；不可將剩餘全部稱為非 carrier。本次沒有更改建置或重建任何段落，沒有刷機；ROM／RAM、啟動與功能仍未經硬體驗證。
