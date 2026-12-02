# re-tsl9

以 C11／C++17 freestanding 原生碼逐步重建 TSL9。R52 新增主分派器 `14AF8..1524E`、模式讀取器 `8294..829E` 與兩個相對跳表，並整合既有 C544 本體。**目前尚無可在原硬體啟動或經原藍牙 OTA 燒錄的 BIN**。固定來源仍是 server V4.1.00，並非使用者原機 V4.1.60 dump。

- [新增 C/C++ 原生來源](experiments/tsl9-contract-model/src/target_dispatch.c)、[介面](experiments/tsl9-contract-model/src/target_dispatch.h)。
- [R52 分析與驗證](analysis/round52/README.md)、[原機與燒錄條件](analysis/round52/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)。
- 22 個物件的 ET_REL 整合通過兩語驗證，231 個實體函式／247 個函式名稱，42 public＋16 hidden，121 個未定義符號。數量為靜態建置證據，不能當成功能完成比例。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-dispatch-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-dispatch-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

新分派器保留 79 條外部呼叫、6 組 PC 相對引用與 15 個跳表 ordinal；第二表三個相同目標仍保留獨立槽。未重建的下游維持外部依賴，未加入空函式或猜測的成功回傳。1051C 僅為角色未明的地址操作數，沒有讀取其內容。原 244 個函式名稱與本體、15 個既有 alias、353B RO 與向量契約均保留。

121 UND＝42 layout/data＋69 直接下游函式＋9 callback 地址＋1 opaque 地址。仍缺 MCU／PCB／resident ROM、完整記憶體與 IRQ ABI、下游本體、final link、BOOT／image 接受條件及實體 BLE OTA 證據。全程維持離線，未執行 target 或操作硬體。[R51 封存](analysis/round51/README.md)保留。
