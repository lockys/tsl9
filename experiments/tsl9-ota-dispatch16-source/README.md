# Stack halfword 組裝

`0x14576..0x145A0` 的 42 bytes 由 C／C++ 中的架構指令編譯，包含一筆直接呼叫；在原位址連結後與既有映像逐 byte 相同。此片段把 stack 上的 byte 對組裝成兩個 halfword，再以 `a0=1`、`a1=11` 呼叫 `0x82A8`。它依賴原 dispatcher frame 與未確認的 stack／功能契約，不能獨立呼叫或視為功能完整。

211 檔隔離建置重建兩個 76,800-byte 候選，內容與先前映像一致，失敗控制通過。3,128-byte 載體中 1,224 bytes 由來源編譯，1,904 bytes 仍為原始載體；實機 ROM、RAM、完整行為及燒錄相容性未驗證。
