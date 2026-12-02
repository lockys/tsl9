# re-tsl9

TSL9固定Runtime／BOOT的C11／C++17 freestanding重建。R51補上離線C/C++ reset記憶體解析與範圍分類工具，核對兩個reset各40指令／148B；並修正原生bridge的C790引用，重用既有__tsl9_config_records，移除重複未定義符號。**目前仍沒有可在原硬體啟動或由原藍牙OTA燒錄的BIN**。來源仍server V4.1.00，非原機V4.1.60 dump。

- [原生引用修正](experiments/tsl9-contract-model/src/target_bridge_frame.c)、[離線解析器](experiments/tsl9-contract-model/src/runtime_memory_layout.c)／[介面](experiments/tsl9-contract-model/src/runtime_memory_layout.h)。
- [R51報告](analysis/round51/README.md)、[原機條件](analysis/round51/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)、[清單](export-manifest.json)。
- 21物件platform C／C++為75992／76112B，41public＋15hidden／54UND／615reloc，229physical／244FUNC名稱。舊函式原指令、15aliases、353B RO與82/62vector保持，21個舊object中20個rawSHA不變；只有bridge引用容器變更。

Runtime資料複製136B至[20004000,20004088)，BSS為[20004088,2000C950)；BOOT則複製104B至[20004000,20004068)，BSS為[20004068,200099A0)。兩者GP20004000／SP20010000相同。這些是原指令的條件契約，不能證明實體初始化已完成、可用stack或ROM兼容。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite target-bridge-frame-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
```

離線解析器兩語各262checks，讀取reset程式碼作靜態解析，不執行或模擬target；原生主440bodychecks保持。54UND＝42layout/data＋3directcallee＋9callback地址。C790同址只證數值契約，未配置第二份RAM或宣稱struct完整同一；原data內容、完整memory／GP／stack／IRQ／ROM、final link、BOOT／image／OTA接受條件仍未證。未讀opaque常數、初始化data或callback table內容，未連網或操作硬體。[R50封存](analysis/round50/README.md)完整保留。
