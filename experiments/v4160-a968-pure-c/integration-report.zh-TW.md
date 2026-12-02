# a968 接入評估：未修改 src

結論：目前不能安全宣稱達成「接入實際建置且完整 C/C++ 映像與官方 BIN byte-identical」。未替換既有 leaf，也未修改建置流程。工作樹包含大量原先未追蹤的來源和實驗，均視為使用者資料；本次只新增本目錄的 probe 與本報告。

## 共用組件與實際流程

`src/native/receive/state_leaf_reads.c` 不是只有 a968：它包含多個使用固定暫存器、顯式 asm、原位址相鄰及跨區段 relocation 的 entry/block。`b082` 以 `R_RISCV_JAL` 呼叫 `tsl9_state_leaf_entry_a968`，`callback_flow.c` 和 `runtime_service_links.c` 亦有對該符號的 relocation。a968 本身原本標記 `noreturn` 但透過 asm `ret` 返回；純 C 版本必須保留外部 C 符號和返回 ABI，不能把整個共享 translation unit 換成實驗檔。

`scripts/build-v4160-source-candidate.py` 呼叫 `build-source-spans.py`，再呼叫 `build-compact-source-layout.py`；`source-build-support.py` 對 manifest、173 個來源的 inventory 和內容 hash 作固定檢查。該共享單元使用 `queue-consumer-a0-a5` profile，C 是 `-std=c11`，C++ 是 `-std=c++17`，均有 fixed-register 選項、no-relax、function sections，但**沒有 `-fpic`**。直接更改 source 或新增 src C 檔會觸發既有完整性檢查；全單元加 PIC 也不能假設不影響其他共用區塊。實驗單獨加 PIC 不等於整合成功，還需重新設計、檢驗 source inventory、符號定址與所有相關證據。

## 可重現靜態試驗

使用 NDK 27.1.12297006 的 clang 18.0.2 / ld.lld，以及固定摘要官方 decoded BIN：

```
python -B experiments/v4160-a968-pure-c/verify.py
python -B experiments/v4160-a968-pure-c/integration_probe.py
```

兩個腳本支援 `--ndk-bin`。probe 從實際 manifest 讀兩個 profile，只在暫存目錄生成單 leaf，保留實際符號名稱及 C linkage，在 0xa968 連結；使用既有 ELF 檢查和官方 BIN SHA 驗證。其結果（C11 和 C++17 相同）：

| 條件 | 位元組 | 與官方 14 bytes |
|---|---|---|
| 實際 profile，不加 PIC | `37c50020034515ed3335a0008280` | 不同 |
| profile 額外加 PIC | `17150020034595563335a0008280` | 相同 |
| PIC，錯誤地址 `0x2001bef1` | `17150120034595583335a0008280` | 不同（負例） |
| PIC，正確地址、反轉判斷 | `1715002003459556133515008280` | 不同（負例） |

正確地址是 `0xa968 + 0x20001000 + 1385 = 0x2000bed1`；原 BIN 視窗 `17150020034595563335a0008280` 與靜態連結結果相符。`0x2001bef1` 不得使用。原實驗另含 ELF 映射及參考 BIN 突變負例。以上只是單 leaf 靜態編譯連結比較，不是完整映像或呼叫路徑驗證。

## 真正全映像基線及障礙

離線執行既有 builder 到專案外的新暫存目錄：

```
python -B scripts/build-v4160-source-candidate.py --tool-dir <NDK-LLVM-bin> --out <專案外不存在的目錄>
```

原樣基線成功產生 C 和 C++ 各 76800 bytes，兩者 SHA-256 均為 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`。這是**完整輸出映像**，但直接與 76800 bytes 官方 decoded BIN（SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`）逐 byte 比較，已有 93 bytes 不同；首差異位於線性基址 0x8000 假設下的 `0x8a7f`。因此即使 a968 單點完全吻合，也不能聲稱本工作樹的完整輸出已與原 BIN 相同。builder 自身只檢查其既定 candidate SHA，該檢查不是官方 BIN 全映像比較；其輸出包含 opaque original spans，且未證明可刷寫。selected spans 和本 probe 皆是診斷，不是全映像。

### 93 bytes 歸因與原始 TX 替代路徑

另在專案外全新暫存目錄實際執行 `scripts/build-v4160-original-tx-alternative.py`，並逐 byte 核對其基底、替代產物與上述本機參考。C11、C++17 的基底皆有同樣 93 個差異，全部位於線性位址 `[0x8a56,0x8b6e)` 的 TX 視窗，首末差異為 `0x8a7f`、`0x8b6b`。此基底是既知替代 TX 的 source-candidate，並非原始 TX 版本。

原始 TX 替代 builder 分別編譯 280 bytes TX 並只替換該視窗；實測視窗外基底與替代產物完全相同，兩種替代完整映像均與本機參考逐 byte 相同，SHA-256 均為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。詳見 [原廠 TX 替代候選](../../analysis/original-tx-alternative-NOT-FLASH-VALIDATED.md)。這是另一條依賴完整參考與 opaque 原始資料的離線路徑，**不是純 C 完整原始碼輸出**，也不是 a968 已接入的證明；參考雜湊不是原廠簽章，產物仍未驗證可刷寫。

後續須區分這兩條基線，以隔離方式改造 source inventory、linker 地址符號及 leaf 專屬 PIC profile，對所有共用組件和兩種語言執行完整重建與參考 BIN 逐 byte 比較，然後才考慮接入。沒有執行韌體、模擬器或硬體，也沒有提交或推送。
