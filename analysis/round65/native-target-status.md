# R65 原硬體映像狀態

狀態：持續重建，`native_bin=false`。本輪完成 Runtime reset 的 C/C++ 指令契約，無完整 ELF executable、BIN、藍牙傳輸或原機啟動證據。

| 項目 | 已確認證據 | 尚缺 |
|---|---|---|
| 原始 reset | 148B／40ops，138+4+4+2 不重疊 | 原廠符號與最終連續配置 |
| C/C++ 原生 | unit 1996B；平台 138924B，兩語言 SHA 相同 | 最終 relocation 與 linker image |
| 已編入程式 | 278 實體／321 FUNC 名；原位址範圍無重疊 | 未編入韌體及全域可達性 |
| 原生依賴 | 221 UND；保留 stack/data/ROM 義務 | 初始化資料、實體 ROM、provider 契約 |
| 測試 | 560 body checks；host 各2540/0；來源72/81 | MCU、硬體、IRQ、OTA 實測 |

[完整結果與限制](README.md)、[實際目的目錄驗證](destination-verification.json)、[原位址對照](original-code-atlas.json)。

