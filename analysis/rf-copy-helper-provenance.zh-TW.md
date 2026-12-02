# RF_Tx copy helper：候選來源與條件式語義

## 結果與邊界

公開 SDK V1.31 候選中，RF_Tx 的 `0x64e20/24` 直接計算 RAM 目標 `0x20000332`。該位址經候選 startup 第一段 word copy，條件式對應 flash `[0x405a2,0x405dc)`；完整 58 bytes 的靜態解碼顯示 forward byte copy，而非只依函式名稱推論。這**不是**設備 resident 身分、startup 完成、RAM 內容、硬體或實際呼叫可達性的證明。未接觸硬體。

## 位址、完整性及 decoder

固定官方 Intel HEX 與候選 carrier 身分見 [startup 來源](v131-startup-source/README.md)：主區 `[0x40000,0x6ea66)` SHA-256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`；checker 解析有 checksum 的稀疏記錄，逐 byte 比對整個 carrier，不將缺洞填零。候選 `[0x4004c]` 的值也為 `0x20000332`，但 RF_Tx 此處是直接 AUIPC/JALR，不依賴該 slot 在執行時的值。

候選入口先將 `0x40280` 起 48 bytes 複製至 `0x20000010`，再以 inclusive last-word helper 將來源 `0x402b0` 搬到 `0x20000040`，最後目的 word 起址 `0x20002e70`。因此 `0x402b0 + (0x20000332 - 0x20000040) = 0x405a2`，58-byte helper 完全位於第一段來源範圍；需前 203 words 正常複製，且其後無覆寫。完整第一段 2,957 words 的來源皆有記錄。第二段另需 `[0x6eaa4,0x6eb30)`，其中 `[0x6eb2c,0x6eb30)` 在完整 HEX 中不存在；這不是 carrier 抽取遺失，也不表示實體讀取必 fault。第一段局部覆蓋不證明整個 startup 成功。

[來源解碼證據](resident-copy-reference-2026-10-21/source/README.md)以 RV32I/C 欄位固定載入器、18 條 helper 指令及所有可達 CFG 邊，helper 無外部呼叫；[獨立 NDK 解碼說明](../experiments/tsl9-resident-copy-reference/tests/NDK-DECODE.md)記錄另一反組譯與五個 mutation，並不等於執行或硬體驗證。程式本次重播原有 CFG／23 operand mutations；沒有聲稱本次重跑 NDK。

## 資料流及寫入

在 [RF bulk callsite](rf-3534-bulk-followup.zh-TW.md) 的非空 txBuf 分支，`s8` 保存 entry A0、`s1` 保存 entry A1；`0x64e0e` 載入 P=`[0x20003534]`，兩個先行 byte stores 後，A0=P+2、A1=s8、A2=s1，然後呼叫目標。跨先前呼叫的保存依 ABI／callee 行為，entry 對應 SDK 簽名亦依候選 ABI；先行 stores 可能與來源或其他記憶體 alias，不能假定資料不變。P 的實值、合法性、路徑與長度未證明。

若上述映射成立且指令及存取正常：helper 先讀 `0x4002420c`、寫零、`FENCE.I`，才檢查 A0/A1/A2。非零時以 u32 index 從 A1+i 即時讀 byte，再寫 A0+i，逐次遞增至 count；來源和目的重疊時可能傳播先前寫入，不是 memmove。普通返回前恢復該 MMIO word，A0 不變；存取中斷或 fault 不保證恢復。故在有效、不環繞、正常完成且 P+2 和來源非零等條件下，copy 的資料寫範圍為 `[P+2,P+2+count)`；另有上述 MMIO 寫入，不能說 helper 只有目的 buffer 副作用。count 取實際 A2；header 的 uint8_t 並不單獨證明 private entry register 高位。這仍不證明 pointer word 已被覆寫或初始化。

## 重現

```
python -B scripts/check-rf-copy-provenance.py
python -B -m unittest discover -s tests -p test_rf_copy_provenance.py -v
```

新 checker 結合完整身分、稀疏覆蓋、callsite、loader 與 helper operand gate；測試在不依賴全檔 hash 的 raw gate 變異 call、loader、讀／寫／迴圈指令，並測試 source 缺洞與多出資料。它是固定候選的靜態語義證據，不是模擬器，也不證明所有可能變異均被偵測。原有 host reference model 與測試見 [copy reference](../experiments/tsl9-resident-copy-reference/README.md)。
