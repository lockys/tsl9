# re-tsl9

以 C11／C++17 freestanding 原生碼逐步重建 TSL9。R53 補上 8 個共用支援函式，接回 4 個原先未定義的分派器下游，並讓排程路徑共用既有 1049A 取消函式。**目前尚無可在原硬體啟動或經原藍牙 OTA 燒錄的 BIN**。來源固定為 server V4.1.00，並非使用者原機 V4.1.60 dump。

- [本輪 C/C++ 原生來源](experiments/tsl9-contract-model/src/target_dispatch_control.c)、[介面](experiments/tsl9-contract-model/src/target_dispatch_control.h)。
- [R53 分析與驗證](analysis/round53/README.md)、[原機與燒錄條件](analysis/round53/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)。
- 23 個物件的 ET_REL 整合通過兩語檢查，239 個實體函式／256 個函式名稱，48 public＋17 hidden／118 UND／760 relocation。這些數字不代表整機完成比例。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-dispatch-control-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-dispatch-control-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

新函式共 104 指令／284B，保留 8 組 HI/LO、8 條直接呼叫及間接入口的原暫存器契約。ROM slot4004C 的內容與硬體 ABI 未讀取或驗證；1041A／1051C 為角色未明的地址操作數。沒有增加 RAM 配置或猜測回傳值。原 247 個函式名稱與本體、16 個既有 aliases、413B RO 與向量契約均保持。

118 UND＝42 layout/data＋65 直接下游＋9 callback 地址＋2 opaque 地址。仍缺下游本體、記憶體／ROM／IRQ／stack／原硬體相容性、final link、BOOT image 接受條件及實體 BLE OTA 證據。全程離線，未執行 target 或操作硬體。[R52 封存](analysis/round52/README.md)保留。
