# 四 byte opaque ASCII literal：隔離連結

`literal.c` 宣告的 const object 是觀察到的 ASCII `1234` 四 bytes，並非以 C 字串初始化，不含終止符；名稱不暗示產品語義。這是固定來源的 opaque literal，並非從規則推導、獨立溯源或硬體安全證明。原 BIN 與 payload 的本地證據和侷限見 [離線追查](../tsl9-default-payload-offline/README.md)。

```sh
python experiments/tsl9-default-payload-literal/verify.py --tool-dir /path/to/llvm/bin
```

使用 LLVM RISC-V target 分別以 C11、C++17 編譯，在暫存目錄嚴格連結；驗證 read-only section 精確四 bytes、外部 object symbol 大小及原 VA `0x1a69c`，並用獨立合成 `.word` relocation 確認 linker 解析該 symbol。這個 reference 是測試用，不是重建原始呼叫指令。參照固定 hash 的本機原 BIN 與 payload；缺來源必須 unresolved，增加 NUL 和單 byte 變異均編譯連結後必須被驗證拒絕。

## 獨立全映像診斷試驗

```sh
python experiments/tsl9-default-payload-literal/verify-integration.py --tool-dir /path/to/llvm/bin
```

此試驗假設既有 candidate 在 `0x1a69c..0x1a6a0` 讀取 opaque payload：先在暫存目錄重新建置 C/C++ candidate，再分別編譯、連結原址 object，僅以連結 section 的四 bytes 替換該範圍。這是映像組裝的替換試驗，並非把 object 連入整個 candidate 的原始連結圖。全映像仍依賴其他 opaque bytes，並非全獨立來源重建。既有隔離 gate 同時測缺來源、額外 NUL 及單 byte 變異。

固定 reference 為封存的 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；來源與版本標籤限制見 [封存說明](../../firmware-downloads/legacy-options-2026-10-20/README.md)。原先誤用的 candidate 是 ID2581 decoded，並非此 reference。版本標籤不能證明硬體型號或相容性。

試驗透過 original-TX alternative builder 重新建置 paired native-TX baseline 和 original-TX alternative。逐一比對全部 76800 bytes：baseline 和 literal 替換後各須恰有 93 bytes 差異，全部在 TX VA `[0x8a56,0x8b6e)`；alternative 須與 reference 完全相同，且僅替換 baseline 的 TX 範圍。這是固定檔案比較，並非 TX 行為等價證明。輸入及 baseline 身分不符、缺少輸入或建置失敗皆拒絕；產物僅在暫存目錄，結束即刪除。需本機固定原 BIN、payload 及完整建置所需 LLVM 和依賴。

`python -B experiments/tsl9-default-payload-literal/test_integration.py` 檢查錯誤型號、encoded reference、變異及截斷均拒絕；此測試使用留存 baseline，不取代 fresh 建置。詳見 [先前診斷](BASELINE-DIAGNOSIS.zh-TW.md)（記錄修正前的舊 reference）。

不修改產品或既有四 byte gate，不執行 target，不接觸硬體；**NOT-FLASH-VALIDATED**，不證明原機行為、安全性或可燒錄性。
