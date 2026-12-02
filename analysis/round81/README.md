# R81 初始SP純位址常數與原始載體邊界

本輪以C/C++把原指令的初始SP數值接回原機靜態實驗：`0x20010000`是GLOBAL/default/NOTYPE/ABS、size0的位址常數，不是storage OBJECT或可執行FUNC。新增單元不配置任何target bytes，原程式／資料／RAM不變；memory UND3→2。原機可藍牙OTA燒錄BIN仍未完成。

18406 AUIPC與1840A ADDI raw bits可獨立推出 `(18406 + 1FFF8000 - 1030) mod 2^32 = 20010000`。唯一語意轉換是18406 HI23 U(stack_top,0)→A(20010000)，own LO24維持18406。地址數值已知不等於實體stack有效；C950..10000的14000B差距不能當stack儲存或容量。沒有供應ROM code或新RAM區塊。

兩語離線編譯皆通過，platform `b03e558f5779283a68030cb9ee9a98935f71355f478e309aa7701caf0af67ef4`、memory `e60e2df377b398c564e18203de2669da62cb8745309eeb29061aa1c17ff04eab`。771FUNC、5654RELA、完整allocated code、4685B logical RO、35152B RAM、668個memory區塊、136B initializer唯一配置均保持。工具生成的非配置attributes marker另行列明，不拿它作address provider。

對原始載體的另一項查核確認：原5份回應完整，Runtime為75×1026B transport→75×1024B payload=76800B；原下載回應、transport、payload與ZIP對應成員吻合且round-trip通過。TSL9 ZIP沒有額外prefix/gap/trailing/comment或較長member。在base8000分析模型下，Runtime到1AC00為止，缺少原raw-U8域所需的272B並非extractor裁切。TSL6另屬不同模型；APK只盤點成員name/size/CRC，巢狀／隱藏body及updater未讀code/data仍未知，不能宣稱全局不存在其他來源。

證據入口：

- [原指令與位址契約](independent-reset-address-contract/final-audit.json)：active reset fidelity的raw bits、原始SP、JAL x0→40000及有限binding proposal。
- [原始載體coverage](independent-carrier-coverage/final-audit.json)：有界negative結果與逐頁／round-trip／ZIP結構檢查。
- [原生遷移獨立審查](independent-native-migration-review/final-audit.json)：實際兩語ELF相對R80產物的符號／指令／RELA／配置核對。
- [Parent literal evidence](literal-evidence.json)、`verification-r81.json`中的實際指定目錄C/C++收據。
- [原機剩餘條件](native-target-status.md)。

ROM40000的numeric目標已知但resident provider與實體ABI未證，維持UND；不由公開候選ROM或raw PC代替。原Runtime[8000,1AC00)與BOOT[1000,4000)均未提供root0000..0FFF或ROM40000。來源V4.1.00與使用者截圖V4.1.60不同。全程離線，沒有API、識別資料外傳、硬體操作、目標執行或模擬；所有physical／stack／IRQ／final-image／OTA gates仍未通過。
