# re-tsl9

以 C11／C++17 freestanding 原生碼逐步重建 TSL9。R54 補齊模式切換、CAN 篩選器設定與複製支援，將105C8接回既有原生呼叫，並共用8個既有私有函式。**目前尚無可在原硬體啟動或經原藍牙 OTA 燒錄的 BIN**。來源仍是 server V4.1.00，並非原機V4.1.60 dump。

- [本輪 C/C++ 原生來源](experiments/tsl9-contract-model/src/target_mode_setup.c)、[介面](experiments/tsl9-contract-model/src/target_mode_setup.h)。
- [R54 分析與驗證](analysis/round54/README.md)、[原機與燒錄條件](analysis/round54/native-target-status.md)、[功能盤點](FEATURE-COVERAGE.md)、[目的地驗證](verification-local.json)。
- 24物件 ET_REL 兩語整合通過：247個實體函式／272個函式名稱，51public＋25hidden／119UND／822relocation／441B RO。這些不是整機完成比例。

```powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-mode-setup-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-mode-setup-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
```

新增8個函式共254指令／738B，以及7槽／28B相對跳表；保留30條JAL、9組HI/LO、raw32模式與低8位模式的差異、原操作順序與36B複製區塊。受保留的13B5C仍為未定義依賴，沒有改成成功回傳。104AE訊框產生器及199FC資料來源保留為不透明地址，未加入其實作或資料內容。

原239實體／256名稱、17個既有alias、413B RO及向量契約均保持。舊23個component中19個raw SHA不變，另4個容器只增加共體alias。仍缺完整下游、最終記憶體與ROM／IRQ／stack／硬體相容性、final link、BOOT image接受條件及實體BLE OTA證據。全程離線，未執行target或操作硬體。[R53封存](analysis/round53/README.md)保留。
