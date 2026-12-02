# re-tsl9

以C11／C++17 freestanding逐步重建TSL9；原暫存器入口使用RV32 inline assembly。R59新增三個HAL callback及ADC／延遲直接依賴，共14函式、978B／366指令。**尚無可在原硬體啟動或經原藍牙OTA燒錄的重建BIN**；固定輸入為server V4.1.00，非原機V4.1.60。

[原生C/C++來源](experiments/tsl9-contract-model/src/target_ble_hal_callbacks.c)／[介面](experiments/tsl9-contract-model/src/target_ble_hal_callbacks.h)／[驗證器](experiments/tsl9-contract-model/verify-target-ble-hal-callbacks-native.ps1)／[本輪證據](analysis/round59/README.md)／[原機缺口](analysis/round59/native-target-status.md)／[功能盤點](FEATURE-COVERAGE.md)／[交付驗證](verification-local.json)。

兩個儲存callback原碼均忽略底層狀態並回傳0；19512忽略incoming a1，program helper固定讀256B。ADC保存／還原16個選定word，poll沒有timeout。保留原碼不代表硬體成功。

兩語unit各4816B；platform102584／102704B ET_REL，28物件、274實體／307名稱、59public／33hidden、120UND／921reloc。舊260本體與82vector紀錄保持，六個新增hidden aliases共用既有helper，不填dummy。

~~~powershell
pwsh -NoProfile -File ./verify-integrity.ps1
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-callbacks-native
pwsh -NoProfile -File ./verify.ps1 -Suite target-ble-hal-callbacks-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native
pwsh -NoProfile -File ./verify.ps1 -Suite image-platform-native -Cpp
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout
pwsh -NoProfile -File ./verify.ps1 -Suite runtime-memory-layout -Cpp
~~~

host各2540checks／0failure；58current native guards、51frozen全檔＋2完整source prefixes保持。130row fixture仍為R56來源覆蓋，沒有冒稱涵蓋新ADC／Flash。

本機公開ROM只留966unique code/data bytes，入口跳往未保存6DD04，RAM0／4／8 population仍未知。MCU／PCB／ROM身分、版本差異、layout／stack／IRQ ABI、完整功能、final link與BOOT／OTA接受均待證。全程離線，未執行／模擬韌體、接硬體或Flash，目標active。
