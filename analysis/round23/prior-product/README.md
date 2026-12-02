# re-tsl9

以固定 TSL9 server Runtime／BOOT 為證據，重建的離線 C11／C++17 行為模型。第十九輪再新增3E9 的checksum／predicate／計數器清零／延遲排程切片；332／3B3／679 observer及既有功能保留。

**這是部分重建的主機程式，可編譯與測試；尚非可燒錄的完整韌體。** 原始BIN只作為唯讀測試資料，不在主機執行或模擬。

## 程式位置

- [src](experiments/tsl9-contract-model/src)：C／C++共用模型，包括OTA合約、共用RAM、一般BLE、報告、回呼、flash頁、SPI／CAN、CAN接收與candidate ROM行為。
- [tests](experiments/tsl9-contract-model/tests)：離線測試；使用合成資料及明確provider邊界。
- [模型建置腳本](experiments/tsl9-contract-model/verify-observer-integration.ps1)：87個程式／header／測試／建置輸入按原始相對路徑保留，bytes不變。
- [第十九輪範圍](evidence/round19-summary.json) 與 [原始來源清單](evidence/source-identities.json)：從來源工作區擷取的歷史交付資料，與這個目錄實際重跑的結果分開。

目錄保留 `experiments/tsl9-contract-model` 是為了讓所有現有腳本的相對路徑直接有效；原始碼在上述src內。必要的兩個固定BIN放在 `apk-analysis/tsl9-server-current`，只作測試資料。另有8個歷史來源檔供負向baseline重現。沒有複製APK、個人UID／VIN、API回應、憑證、原始build或其他專案。

## 執行

本機條件：Windows、PowerShell7、Visual Studio2022 Build Tools，已安裝MSVC14.44.35207的x64 C／C++工具。腳本使用目前機器既有BuildTools位置，若換機需對照腳本中的工具路徑。無需npm、網路、原生模擬器或連接硬體。

在本目錄執行：

```powershell
pwsh -NoProfile -File .\verify-integrity.ps1
pwsh -NoProfile -File .\verify.ps1 -Suite gate-integration
pwsh -NoProfile -File .\verify.ps1 -Suite gate-integration -Cpp
```

`-Suite` 也可選 `can-receive`、`current-core`、`coupled`、`receive-integration` 等現有模型測試。所有腳本只編譯新模型並讀入固定BIN作資料，產物生成於模型的 `build`。傳送、clock、MMIO等由明確合約／合成fixture提供，測試通過不等於實際車輛或硬體驗證。

第十九輪已在本目錄實際通過：兩種語言各14個parent／integration suite、108組12,476項檢查；CAN接收單元測試各25組2,674項。另有獨立reviewer各8組2,512項通過。較早的R18結果保留在evidence。複製後的本機驗證結果另見 `verification-local.json`，其中包含目的目錄實際編譯的來源、compiler與exe雜湊。

## 目前界線

Mode1的57個selector leaf仍為13個移植至既定primitive合約、5個只有前綴、39個只有selector。3E9前綴已延伸至真正AD16／FA58界線；1063C排程callback尚未移植。EBBC依DLC動態取樣，1051C固定比較record[10]，不加入DLC<=8假設。其他mode與helper仍有缺口。硬體能確認有RISC-V／CAN MMIO及SPI CAN程式路徑；MCU完整料號、外部控制器料號、PCB與完整BOM仍未確認。沒有第三方API或刷寫介面，也沒有宣稱完整還原原始碼。

完整分析證據仍保留於來源工作區：
`C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-function-hardware\nineteenth-round`。
