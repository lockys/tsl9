# 新鮮隔離建置與區域比對（離線）

此為目前工作樹本機固定輸入的重建，不是歷史建置環境的認證或裝置測試；**不得燒錄**。未修改其他工作樹改動。輸出位於專案外 `%TEMP%/tsl9-fresh-candidate-20261208-a`，建置前該目錄不存在。

## 輸入與工具鏈

`python scripts/check-local-candidate-contract.py` 通過：173 個來源檔、85 個 fragment、15 個工具及設定檔；manifest SHA-256 `466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739`。此固定快照為本機資料，不是獨立認證的歷史來源。

本次使用本機 Android SDK NDK `27.1.12297006` 的 `toolchains/llvm/prebuilt/windows-x86_64/bin`；clang 自述 Android 12285214、r522817b、18.0.2，LLVM commit `d8003a456d14a3deb8054cdaa529ffbf02d9b262`；LLD 18.0.2。執行檔 SHA-256：

- clang.exe `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`
- ld.lld.exe `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`
- llvm-objdump.exe `de40d1188fe63ff373e1a5dd83a12e2cb4545ca3b314da16a476ecf072e5a0fa`

clang、objdump 雜湊與本機既有 `analysis/callback-prefix-data-2026-10-26/native-proof.json` 紀錄相同；這不是下載來源或工具鏈真偽的獨立驗證，也不證明完整歷史環境相同。

## 重現（PowerShell）

指定自己的 LLVM 目錄，以及專案外尚不存在的輸出路徑。參考檔可能因散布政策而未隨 checkout 提供。

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$out = "$env:TEMP/tsl9-fresh-example-unique"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python scripts/check-local-candidate-contract.py
python scripts/build-v4160-source-candidate.py --tool-dir $llvm --out $out
python scripts/verify-fresh-candidate-regions.py --c "$out/NOT-FLASH-VALIDATED-v4160-source-c.bin" --cpp "$out/NOT-FLASH-VALIDATED-v4160-source-cpp.bin" --reference $ref
python scripts/compare-allowed-reference.py --tool-dir $llvm --reference $ref --out "$out-allowed"
python scripts/compare-tx-reference.py --tool-dir $llvm --reference $ref --out "$out-tx"
python -m unittest discover -s tests -p test_fresh_candidate_regions.py
```

建置器自身要求專案外全新目錄，先做選定來源及條件連結，分別以 C、C++ 產生映像並與條件連結輸出及固定候選雜湊比對；不讀取既有候選 BIN。兩者均 76,800 bytes、SHA-256 `28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89`，逐位元組相同，亦符合既有候選固定雜湊。3,128 bytes 載體範圍仍作為輸入並檢核，部分由架構指令編譯替換；其他來源亦可能含原始指令／資料。嚴格連結仍缺 `tsl9_boot_resident_40000`；診斷連結的位址見證、3 個資料別名不證明實機 ROM 或 RAM 所有權。

## 與可用原廠解碼映像的有限比較

參考 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76,800 bytes，本次另行完整計算 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；其本機標示與雜湊不是原廠簽章認證。以下三個比較程式只讀參考檔的指定區間（上述完整雜湊計算除外），位址以映像基底 `0x8000` 換算，區間皆為半開區間。

新檢查直接比較新鮮建置的 C/C++ 輸出；既有 allowed 比較則獨立重編 spans。兩者在 `[0x8000,0x14056)`、`[0x14c8a,0x1a69c)`、`[0x1a6a0,0x1ac00)` 共 73,672 bytes 均發現 93 個不同 bytes，全部在 TX 視窗 `[0x8a56,0x8b6e)`：`[0x8a7f,0x8a81)`、`[0x8ad3,0x8ad5)`、`[0x8b11,0x8b12)`、`[0x8b13,0x8b5c)`、`[0x8b5d,0x8b6c)`。未比較參考映像的 `[0x14056,0x14c8a)`、`[0x1a69c,0x1a6a0)`；不可推論這些區間相同。

既有 TX 反組譯比較各有 96 條指令、83 個共同邊界，其中 20 個共同邊界指令不同。`0x8b10` 原版 `bltu a0,s0,0x8b52`，候選 `bgeu a0,s0,0x8b2e`，屬互補迴圈條件與不同排列；`0x8a7e` 比較暫存器不同，在前序正常 fallthrough 的相等條件下等價，但不能推論直接跳入內部等價。此非完整行為等價證明。

新增檢查固定本次候選 SHA 與預期差異，對 reference 的非排除區域變動會失敗；它不認證參考檔、也不驗證排除區域。測試覆蓋候選變造、參考允許區域變造及排除區域不影響結果；本次新增測試 1 項、既有固定輸入測試 8 項均通過。沒有目標執行、OTA 或硬體驗證，不能宣稱可開機、功能等價或可安全燒錄。
