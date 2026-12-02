# re-tsl9

以固定 TSL9 Runtime／BOOT 為證據重建的 C11／C++17 程式。R34 加入真正 RV32 context 恢復、兩路外部中斷與 RTC 中斷及其完整輔助鏈，接入既有向量、reset／clock／BB／LLE。**仍沒有可原機啟動或藍牙刷寫的 BIN**；固定來源為 server V4.1.00，非使用者安裝的 V4.1.60 dump。

- [事件中斷 C](experiments/tsl9-contract-model/src/target_events.c)／[介面](experiments/tsl9-contract-model/src/target_events.h)：35 條暫存器恢復、兩次獨立 EXTI 旗標處理、RTC 及 4 個輔助函式。7 個本體共 232B；4 個直接跳轉以符號重定位，其餘位元組與原始一致。
- [向量](experiments/tsl9-contract-model/src/target_vectors.c)的兩個 8440 槽接到同一個真正恢復入口，16D22／19928 接到實際函式；尚未移植的 977C／12A34 保持外部依賴。
- [本輪報告](analysis/round34/README.md)、[原機條件](analysis/round34/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[產品清單](export-manifest.json)、[目的目錄實測](verification-local.json)。

C／C++ 事件 ET_REL 均 2,332B，3 個公開定義／0 UND／4 個內部 JAL 重定位；五物件 platform 為 15,340／15,460B，11 個公開定義／9 UND／88 個重定位。9 個缺口是 7 個配置符號與 CAN／計時器真實處理器。所有原生程式都只編譯及靜態核對，未執行。RTC 輪詢保留原始無逾時行為；恢復入口的 MEPC slot0 與 LLE frame 不能直接互換。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-events-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-events-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-vectors-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

Windows／PowerShell7／NDK27.1.12297006 LLVM。無網路、原 BIN 執行／模擬、BLE／CAN／UART／Flash 或刷寫。physical MCU／ROM／IRQ、frame producer、整機 stack、最終映像與 OTA 均待證。[R33 封存](analysis/round33/README.md)保留。
