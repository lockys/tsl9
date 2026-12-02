# 本輪狀態與下一步

使用者先詢問BIN網址，再要求POST下載腳本；已優先完成並交付 `re-tsl9/scripts/download-tsl-firmware.ps1`、README與14項loopback HTTP測試收據（正式廠商請求0）。該新增不修改既有168份受保護來源。

原機goal仍active，未達成。原生平台的未完成工作如下：

- `clock-review/` 已獨立封存234B／93指令、7條內部分支／1個ret、33個MMIO數值讀寫；原2581對應234B與2966逐byte相同。沒有目標執行。
- `vector-review/` 已獨立封存328B／82word有限captured view、62個非零指標重定位plan、57個self-loop及六個handler的有界CFG。真實表長、實體IRQ契約與RAM4回呼仍未知；RAM4 wrapper是C.JALR再MRET，不能誤作C.JR。
- 父 `inspect-clock.py`／`clock-evidence.json`已完成獨立寬度與分支解析。
- 工作區 `experiments/tsl9-v4160-startup/src/clock.c/.h` 已產生C/C+++RV32 asm表示，**尚未編譯或交付D**；尚無`verify-platform.py`。D仍是上一輪已驗證的reset-only元件，不把新W source說成已整合。

下一個實作應編譯clock兩語單元，核對234B／7筆semantic relocs／無新增UND，與原startup部分連結，證clock UND由真234B函式提供。舊verify.py可保持reset-only四UND；新整合驗證應明確區分，預期剩vector/main/ROM三個reset引用。數值位址witness不得再用ABS clock取代已提供的FUNC。再依vector證據決定有限captured carrier及handler重建，不能以模板猜實體IRQ ABI、表長或回呼frame。

V4.1.00的272B缺口與ROM未知保持，沒有借用其他版本資料、補零、執行／模擬韌體或接觸硬體。最終OTA可寫入原機BIN依舊未證實。
