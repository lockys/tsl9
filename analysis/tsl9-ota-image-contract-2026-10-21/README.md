# TSL9：OTA 接收契約與原生映像打包缺口

本輪以原 APK、保存 BOOT、ID2966 V4.1.60 BIN 及目前實際 native ELF
核對更新相容條件，並補上 `experiments/tsl9-apk-ota-contract` 的可讀
C11/C++17 接收語義。原生 stage 維持 651 allocations／23 真 UND；沒有
輸出可刷 BIN，也未將數值位址 witness 或 host PASS 當成原機執行證據。

## 會改變下一步的發現

1. **原 APK 的空 ACK 需要經 parser 解讀。** 乾淨狀態下，wire 空 W
   frame 交給 updater 的 buffer 是 `[0]`，可以通過一 byte 零的接受式。
   前次 checksum 錯誤／中斷則可能保留不同 buffer。不能再由「保存 BOOT
   回 empty W」直接推論 App 必定不前進。詳見 `apk-contract` 的原碼鏈。
2. **R 通過不代表完整頁讀回。** 原 Verify 只比較收到的非空前綴。
   W 的 echo 分支另加 PageSize 條件；R 沒有。乾淨空 R 正規化的 `[0]`
   也可符合 page <256 的高 byte。新 C/C++ 契約重建此原行為，沒有把它
   加強成另一種協定，亦不把其通過視為 Flash／映像完整性證明。
3. **目前 witness 不能直接打包。** 原 76800B 中有 31 個區間／2074B
   尚未由 native sections 表達；這些原始 bytes 已在本機保存。其間
   1988B 被 witness 的 file-backed LOAD 寫成零，1782B 與原 source
   不同；另 86B 根本沒有 LOAD。後者包括入口後 52B 與尾端 32B。
   initializer 內三個指標也指向尚未表達的原資料。逐區證據見
   `native-image-review/report.json`，不能用預設 padding 冒充重建。
4. **BOOT 的接受／跳轉不驗證完整映像。** 保存 API BOOT 與 catalog
   ID2580 是同一份。其一般 startup 路徑只檢 APP 首 byte `0x6F`，另有
   metadata selector 路徑繞過這項檢查或留在 BOOT；成功 E 可安排直接
   跳到數值 0x8000。S 回應亦不代表 metadata 寫入已成功持久化。這些是
   該原 BOOT 的靜態行為，不能證明它就是使用者硬體現有版本。

## C/C++ 與驗證範圍

`experiments/tsl9-apk-ota-contract` 包含 parser、Verify 及 W 接受式。
先記錄缺失前綴行為的 RED，再核原 APK ZIP→wxapkg→JS→六段原碼來源，
以 MSVC `/W4 /WX` 分別編譯 C11／C++17。最終兩者各通過 12 組、4679
項合成檢查；獨立審查見 `model-review`。它不包含 transport、UID、原機
驅動或整個 updater 的 retry/UI/server state machine。

新的程式及本輪證據以 create-only 方式交付到既定 `re-tsl9`，交付收據
另列來源雜湊、既有檔案保護及目的地重新編譯結果。沒有自動 GitHub／Drive
發布。舊 sealed 報告維持原樣，本輪對 empty ACK 判斷的修正以上述證據為準。

完整目標仍未完成：須繼續處理實際 section／relocation／資料角色缺口、
resident 與 callback ABI、啟動／RAM／IRQ，以及原機 BOOT 配對和更新後
復原條件。原硬體完整 SKU 仍未確認。全程只做本機靜態與合成 host 驗證，
沒有執行原 APK／韌體、模擬 MCU、連接 BLE/CAN/UART/Flash 或呼叫 vendor
API。`native_BIN=false`、`OTA_ready=false`，active goal 保持未完成。
