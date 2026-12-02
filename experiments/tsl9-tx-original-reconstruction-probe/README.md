# TX original-byte-exact 重建可行性探測（離線）

**結果：尚未建立 byte-exact source reconstruction，也未證明不可能。** 此探測與 candidate 分離，僅複製現有來源到系統暫存目錄作有限實驗，不修改 candidate；全部輸出是臨時檔，不可刷寫。

## 重現

在本機 Windows、Android NDK 27.1.12297006 LLVM/clang 18.0.2 執行，該組合與本機既有候選建置紀錄一致，但**不是已認證的原廠歷史編譯器組合**。參考檔本機標示亦非簽章認證。工具細節與雜湊見 `analysis/fresh-candidate-isolated-verification.md`。

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python experiments/tsl9-tx-original-reconstruction-probe/probe.py --tool-dir $llvm --reference $ref
```

基線呼叫現有 `scripts/compare-tx-reference.py`，以 C11/C++17 編譯、postpass、固定 PC `0x8a56` 連結並讀取參考 280 bytes 作比較：兩種語言都差 93 bytes。比較器把參考視窗臨時放入 `.incbin` ELF **只為反組譯參考**，不作為重建 source 或候選連結輸入；不是 source reconstruction。

探測另行編譯複製的 `valid_body.c`，採相同編譯旗標，分別將 loop break 條件標註 `__builtin_expect(...,1)` 和 `(...,0)`；兩種標註的 C/C++ 未連結 section 均為 270 bytes、SHA-256 `8813de5f1bc77d34baf8528c694c0f111c7dec5eef18cb388253a2c8e7b1b9d3`，與基線完全相同。因此在此特定來源及工具組合中，單純調整這兩個 branch hint 並未改變排列，並非所有其他來源改寫都無效。

負向控制將複製的 `tx_io.h` 中 record stride 1062 改成 1063；C/C++ section 一致且 SHA-256 變為 `3472adfabe6cd356d70d8355deaffdfe24167660a672c87cb48e4538fae21d32`。這只是確認編譯輸出對一個來源 mutation 敏感，**不是** byte-exact 重建的 mutation suite，也未測試該改動的目標行為。probe 的 section 比對在 relocation 與 postpass 之前，不可拿它當固定 PC 的原廠位元組比對。

## 具體障礙及下一步

* 現有候選的原位連結仍差 93 bytes，主要是 loop/tail 排列，另有首個 gate 暫存器、乘法 operands 與地址運算差異；詳見 `analysis/tx-window-93-byte-attribution.md`。必須產生實際匹配的獨立 C/C++ source，而不是將候選的語義接近視為 byte-exact。
* 現有 `verify.py` 將 pre-pass section 的大小及雜湊硬編碼，`verify-linked.py` 將 postpass 及最終候選雜湊硬編碼；其現有檢查會拒絕任何真正改變的 source。要驗證新重建，需要獨立的 linker/postpass contract 和參考比對，不能僅刪除檢查後宣稱成功。
* loop hint 試驗沒有產生所需排列；目前未找到可在此工具鏈產生原廠排列且保留 relocation、ABI、內部入口及 tail-call 的 source。`analysis/tx-window-93-byte-attribution.md` 亦指出局部正常 fallthrough 不能證明內部入口相同。
* 即使取得 280 bytes 精確吻合，仍需單獨驗證 source mutation 令固定 PC 連結比較失敗，以及 C/C++ 各自 mutation、relocation、截短與參考變造的負向測試；reference 本身亦需來源驗證。精確 bytes 不證明外部依賴或硬體行為。

沒有目標執行、OTA、刷寫或完整韌體生成。此結果只記錄已試方法及未完成事項，不將其推廣為不可行的證明。
