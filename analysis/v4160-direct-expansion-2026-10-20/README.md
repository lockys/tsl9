# ID2966直接依賴擴展

- `native/`：前一frontier的71個直接入口之可達指令，4932B／73個實體片段；兩個holes與外出依賴保持明示，FUNC size只指entry片段。
- `dispatch-review/`：8520之168B局部CFG與兩組有限計算目標；62B因raw／domain證據納入，5個raw與9個domain反例遭拒。
- `address-review/`：前一frontier snapshot的11個地址／12個取址引用，以及分開標記的新直接code用途；不將unknown ROM參數當extent證明。
- `integration-review/`：檢查實際ELF、所有舊storage／views／587筆semantic multiset、新311筆引用與可達fragment partition；通過與否以review及seal為準。

固定ID2966來源SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。新版程式與限制見 `../../experiments/tsl9-v4160-startup/DIRECT-EXPANSION.md`；目的地fresh驗證見 `destination-verification.json`。未執行或模擬RV32、未network／刷寫，也無可燒錄重建BIN。
