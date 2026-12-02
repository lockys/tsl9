# V1.31 條件性 heap copy bridge

唯讀候選 carrier（基址 `0x40000`，長 `0x2ea66`，SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`）是唯一資料來源；`reference_40068.inspect` 固定 identity、slot 與 caller 指令。這是合成記憶體上的 copy 語義模型，不是 ISA 模擬或實機觀測。

## 原始指令及映射

`0x6de30..0x6de52` 原 bytes `37360020 b7050020 37050400 98c7 130606e7 93850504 1305052b 9720f91f e780601c`：LUI/ADDI 設 A2=`0x20002e70`、A1=`0x20000040`、A0=`0x402b0`；AUIPC `0x6de4a` / JALR `0x6de4e` 目標 `0x20000010`。其間的 store 是 slot2，不屬 copy。本模型核對整段原碼而不是從 C 推測參數。

先依 entry seed 半開 copy `0x40280..0x402b0` 至 `0x20000010..0x20000040`。seed 中 helper 原 bytes `6373b600 8280 1c41 9105 1105 23aef5fe c5bf`：`bleu a1,a2` 進入 load，否則 return；`lw`、兩個 +4、`sw -4(a1)`、跳回。因此 A2 是**最後目的 word 的起始位址（inclusive）**。第一次完整執行 2,957 words，flash `[0x402b0,0x430e4)` → RAM `[0x20000040,0x20002e74)`，最後 word `[0x20002e70,0x20002e74)`；不是把 A2 當 exclusive。模型限制對齊、非 wrap、最多此 first-copy 長度；無法存取的 word 明確失敗，不補零。

同一 memory 中 `[0x20000110,0x200001e4)` 的 212 bytes 等於 carrier `[0x40380,0x40454)`，SHA-256 `a510cc84e9173549d7f5b68da894f5b5ba9109bcd0c2601653bbdf0f5c964c50`；並逐 byte 比對 `tsl9-resident-heap-core/evidence-v1.json` release operations 及其範圍和 digest。`0x431f8` AUIPC 加 `0x431fc` JALR 的計算目標是 `0x20000110`，該 target 從同一 memory 讀取相同 212 bytes。這是位址及內容的條件性銜接，不是執行 heap helper 或證明其行為。

## 後續覆寫與缺口

按既有 startup 證據，second copy 寫 `[0x20002e70,0x20002efc)`，與 first copy 末 word 重疊，但不與 heap `[0x20000110,0x200001e4)` 相交；zero 寫 `[0x20002ef8,0x20003618)`，也不與 heap 相交。這只檢查這兩個明示目的範圍，並不排除其他程式、別名、中斷或硬體覆寫。second copy 來源 `[0x6eaa4,0x6eb30)` 最後 `[0x6eb2c,0x6eb30)` 不在 carrier（結束 `0x6ea66`）中；本模型不模擬、不宣稱成功，也不因之後 zero 而忽略缺失讀取。實際 RAM 可用性、映射、執行路徑、指令快取同步、無非同步修改及已安裝 ROM identity 均為未證假設；不宣稱完整啟動或實機連結。

## 重現

從此目錄：

```sh
python test_heap_copy_bridge.py
python -O test_heap_copy_bridge.py
python heap_copy_bridge.py
python -O heap_copy_bridge.py
```

測完整 copy、末 byte／中點缺失及目的 byte 缺失：確認之前 words 已寫、失敗 word 未寫及之後 sentinel 不變；同時缺 source 和 destination 時確認先讀失敗。另測單 word inclusive／空範圍／雙 word、映射及對齊界限，並在同一合成記憶體測前向及後向重疊的逐 word 行為；這不證明真硬體 alias。來源及指令 identity mutations 由正式入口拒絕；獨立 `inspect_structure` 不驗 identity，測試先驗真實 carrier，再逐 byte 變造 loader、helper、slot 和 AUIPC/JALR，確認各指定結構檢查拒絕，並非重新認定變造 carrier 的 identity。heap evidence 每筆檢查 RAM addr、source_flash_PC、size、bytes 長度、連續性及內容；測試變造 metadata、digest、各種 operation 欄位及增刪。所有檢查不依賴 Python `assert`，`-O` 不會移除。未接設備，未修改原始 BIN 或正式 source。
