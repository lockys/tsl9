# TX source baseline：93-byte 離線診斷

執行（PowerShell，輸出目錄必須不存在且在專案外）：

```powershell
$llvm = "$env:LOCALAPPDATA/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin"
$ref = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
python scripts/check-tx-baseline.py --tool-dir $llvm --reference $ref --out "$env:TEMP/tx-baseline-unique" > "$env:TEMP/tx-baseline.json"
python -m unittest discover -s tests -p test_tx_baseline_checker.py -v
```

checker 先用 `experiments/tsl9-tx-whole-inline/verify.py` 以 C11/C++17 重編 inline 原始碼，驗證各 280 bytes 等於固定 reference 視窗，並執行其分支、跳躍及 immediate 四種 source mutation；然後 `compare-tx-reference.py` 獨立重編 native C/C++，核對反組譯控制流。再由 `attribute-tx-window.py` 固定雙方 SHA-256 與每個差異位址。原始參考檔長 76800 bytes；inline verifier 會讀整檔，但只以 TX 視窗雜湊認證其內容。這不認證參考檔來源或其餘區域。測試使用本機診斷映像，檔案不可用時會明確 skip；對兩側、兩種 native 模式的分支、乘法、迴圈及截短變造必須拒絕。

窗口 `[0x8a56,0x8b6e)`，inline/reference SHA-256 `3b01d76ded6b08cb239ca3c8d7e789db8b0b7149d4c6d4e48c50d987a1ef2f0b`；native C/C++ `8b129d84cbd65062315ec8197f7cbabb0eae7a4dfec4dca5bf39861851a525b9`。逐位址差異 93 bytes；詳細分類見 `analysis/tx-window-93-byte-attribution.md`。checker 在輸出目錄留下三份包含原始機器碼、指令與位址的完整 LLVM disassembly（original、c、cpp）。

關鍵指令：

| PC | original inline | native | 限定解讀 |
|---|---|---|---|
| `8a76` | `bne a4,a0,8a96` | 同左 | 正常 fallthrough 確立 `a4=a0` |
| `8a7e` | `beq a4,a5,8a96` | `beq a5,a0,8a96` | 僅上述不變式下相同；內部入口可反例 `a4=fffe,a0=0,a5=fffe` |
| `8ad2` | `mul a5,a2,a5` | `mul a5,a5,a2` | 乘法操作數交換，局部結果相同 |
| `8b10` | `bltu a0,s0,8b52` | `bgeu a0,s0,8b2e` | 條件互補，original taken 複製、fallthrough 尾段；native fallthrough 複製、taken 尾段 |
| 回邊 | `8b6a: j 8b0a` | `8b2c: j 8b0a` | 迴圈及尾段的位置重排，不可逐地址當成獨立語義變更 |

固定 hash 加上述局部檢查只證明這些 bytes 和有限控制流性質，並非完整資料流、記憶體重疊、非同步、內部入口或 ABI 等價證明。重排和寄存器選擇與重編相容，但無法僅憑最終 bytes 分離編譯器、postpass 和連結器的因果。此診斷不修改正式候選、未執行目標或接觸硬體，不代表可刷寫。
