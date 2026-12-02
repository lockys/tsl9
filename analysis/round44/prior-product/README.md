# re-tsl9

TSL9 固定 Runtime／BOOT 的 C11／C++17 freestanding 重建。R43 補上 RF 佇列初始化、事件、enqueue、frame helpers、啟動／重試排程及排程取消，共十一個完整函式（434 指令／1222B），接到既有執行層。**目前沒有可在原硬體啟動或以藍牙燒錄的 BIN**。來源仍為 server V4.1.00，尚非原機 V4.1.60 dump。

- [本輪 C／C++ 程式](experiments/tsl9-contract-model/src/target_rf_queue.c)／[介面](experiments/tsl9-contract-model/src/target_rf_queue.h)；[排程共用本體](experiments/tsl9-contract-model/src/target_scheduler_gpio.c) 新增一個 strong hidden alias，沒有重複碼。
- [R43 報告](analysis/round43/README.md)、[原機必要條件](analysis/round43/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 922E 的 926A tail call 已解析到實際 179CA；17498／17514 已接到真正 1730E。更正舊 R42 文字：上游函式起點為 17474，呼叫位址為 17498；17496 不是函式起點。舊封存保留。

兩語 RF queue 單元皆 6364B ET_REL，2 public／6 UND／58 relocation。十四物件 platform C／C++ 為 45560／45680B，28 public＋3 hidden alias／39 UND／367 relocation。共146個實體函式／149個FUNC名稱；原135個實體函式、兩個舊alias、向量與全部353B allocated readonly data保存。舊十三個raw object中十二個SHA不變，只有scheduler因新增alias改變容器hash，其原本七個本體另證保存。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-queue-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-rf-queue-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

RF queue 原基址2000C8A8及lookup原1A76C保持明確UND；未猜RAM或表長。39 UND=18 layout/data＋16 directcallee＋5候選callback位址，不是剩餘功能數。C612維持opaque。17474傳給producer的a4=2才是copy長度，a2=15為flags；174CC／1775E的7B copy與frame內SP15字讀另有證據，未補零或改讀取寬度。未執行／模擬原或重建target，也未使用網路或硬體。ROM／MCU／RAM／IRQ／stack、完整功能、final link／短跳距離、V4.1.60差異與OTA仍未證。[R42封存](analysis/round42/README.md) 保持完整。
