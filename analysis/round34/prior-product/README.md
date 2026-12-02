# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 程式。R33 加入 RV32 向量資料區、映像入口與已確認的預設中斷處理器，接上原生 reset／時鐘及 BLE BB／LLE。**尚無可原機啟動或藍牙燒錄的 BIN**。分析來源為 server V4.1.00，並非使用者安裝的 V4.1.60 dump。

- [向量 C](experiments/tsl9-contract-model/src/target_vectors.c)／[介面](experiments/tsl9-contract-model/src/target_vectors.h)：82 個觀察到的 word、20 個零值、62 個函式指標重定位；52 個不同的原始自迴圈及 1 個 MRET 完整位元組相同。表尾 12 個零值的硬體意義尚未確認。
- [BLE IRQ](experiments/tsl9-contract-model/src/target_irq.c)、[reset](experiments/tsl9-contract-model/src/target_reset.c)、[時鐘](experiments/tsl9-contract-model/src/startup_clock.c)：保留既有原生本體，新增真實 JAL x0 映像入口。
- [本輪報告](analysis/round33/README.md)、[原機條件](analysis/round33/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

C／C++ 向量 ET_REL 均 10,544B，2 個公開定義／8 個未解析符號／63 個重定位。四物件 platform 為 13,916／14,036B，8 個公開定義／12 個未解析符號／84 個重定位。5 種尚未重建的實際 IRQ 明確保留為外部符號；沒有空函式替代。其餘 7 個缺口是記憶體、Runtime／ROM 等連結配置。這些可重定位物件並非最終映像；向量最終位址、原板 MCU／ROM／IRQ ABI、整機 stack、完整功能及 OTA 相容性仍未證明。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

Windows／PowerShell7／NDK27.1.12297006 LLVM。全程離線編譯與靜態核對；未執行原 BIN、IRQ 或映像，未連線 BLE／CAN／UART／Flash，也未刷寫硬體。[R32 封存](analysis/round32/README.md)保留。
