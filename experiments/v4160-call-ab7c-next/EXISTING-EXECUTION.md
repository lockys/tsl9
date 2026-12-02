# 既有 selector 原位執行比較

離線測試 `test_existing_execution.py` 在暫存目錄呼叫 `existing_link_probe.probe`，依 manifest 分別編譯、連結既有 selector C/C++，確認原位 72 bytes 與 pinned BIN 相同及 relocation/呼叫目標；隨後從實際 ELF 各 `.region` section 取出指令。getter 0x8202–0x820b 則直接取自經身分與指令驗證的 BIN。有限 RV32/RVC 解譯器自 0xab7c 取指，執行 JAL、getter 和 getter ret；未知指令、未映射取指及超過步數上限均報錯。

比較對象是以 MSVC 真實編譯的 `projection.c` C11 DLL（`/Od`、`/O2`）。每例比較全部 32 個暫存器、完整稀疏共享 RAM、逐次讀寫的地址/寬度/值與順序，以及停止 PC、目標和邊界類別。到 0xaba8 時先從 ELF 指令取出並驗證 32 位 JAL 與 rd=ra，將解碼後的 signed offset 加到 PC 求目標，再停止於呼叫之前，不執行 provider；到 0xabbe 時取出並驗證 16 位 c.jr 的 rs1=ra、rs2=zero，從暫存器求目標後停止於 ret 之前。因此暫存器和 RAM 均保持指令執行前狀態；getter 的 JAL 與 ret 則實際執行。

覆蓋 256 個低位輸入、額外高位及最大 32 位輸入、相等和不相等、getter 256 個值、比較的大小方向、stack 保存區與兩個固定資料地址的逐位元組別名、32-bit 地址換回、不同 RA。另對每種語言的實際連結 ELF 暫存副本變造 0xab9a 的立即數，重新讀取 section 並執行，證明同一狀態比較會拒絕該語義變異。另各自變造 0xaba8 JAL 的目標位元及 0xabbe ret 的 operand 位元：前者確認其他狀態不變且目標不同，因而被同一完整狀態比較拒絕；後者確認解碼器以指定的 invalid ret 錯誤拒絕。這是有限測例，不是全狀態等價證明。

執行（Windows，需既有 NDK LLVM 與 Visual Studio Build Tools）：

```text
python experiments/v4160-call-ab7c-next/test_existing_execution.py
python -O experiments/v4160-call-ab7c-next/test_existing_execution.py
```

自評限制：只實作本路徑所需的指令子集與有限步數；不支援例外、MMIO、設備或 provider 執行，不主張硬體對未對齊存取、記憶體保護或可達性的行為。稀疏 RAM 按位元組處理並以 32-bit 換回；程式碼空間與資料空間分離，不模擬自修改程式。未連接設備或修改正式 source/BIN。
