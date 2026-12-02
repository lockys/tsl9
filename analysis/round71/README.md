# R71：原 AEEC callback 的 C/C++ 原生重建

因目前已知初始化呼叫鏈在AF44傳遞AEEC地址，本輪重建唯一該44B callback，不擴大到未知資料或protected opaque功能。`target_feature_init.c`完整舊27069B前綴保持，新增1479B來源文字；原14條RV32指令在C11／C++17裸函式inline assembly中精確重現。`void(void)`僅為emission anchor；register input a1／full32bit return a0保留，沒有推造ROM原型。

|證據|結果|
|---|---|
|[限定code capture](callback-aeec-code.json)|0xAEEC..0xAF18，44B／14ops，fresh r2與固定V4.1.00逐指令相同；rawSHA d1f2d0de4dd272831b4492ac0d73127bc4733992f43532c7e711179510e9fe16|
|[獨立callback契約](independent-callback-contract/README.md)|CFG／分支／LBU/SB寬度、順序、閾值及full32bit回值；無call／PCpair／stack或外部symbol|
|原native unit|28physical、31FUNC names（含3hidden aliases）、16UND／59relocs，9152B，兩語同SHA|
|原native平台|34components／285physical／329FUNCnames／71public／44hidden／217UND／1830relocs／1441B RO，141496B，兩語同SHA|
|code-only layout|288groups、136240B；所有原code／RO與reset148B保存，兩語同SHA|
|記憶體層|37bindings、180UND、1577B RO／35152B NOBITS，136656B，兩語同SHA；stack仍UND|
|[parent audit](native-stage-audit.json)|全部舊284physical／328names保持；33個其他component原SHA保持；唯AF44 HI23 U→D，1830relocs無其他改變|
|Host|每語2540/0；89native／98總guard，fixture130rows無新增語意覆蓋|
|[目前init frontier](current-init-frontier.json)|known direct120body／159sites／0directUND不變；地址8/10→7/9|

輸入bit0為0時，原callback直接回0且完全不讀寫state；bit0為1才依序讀取GP+193..195的byte，各值0..2才寫回加一，3..255不改。GP+192只用來算迴圈起點，不被本callback讀寫。odd路徑回傳a1 XOR1完整32bit；AF18之後SB截8的行為不能縮窄callback回值，也不能將even輸入回值改成原mask。這些是原指令事實，事件語意與ROM是否實際呼叫仍未知。

原既有全域 GP 與 R70 RAM backing 的關係只保留位址表示；不新增heap、object extent、ROM/provider值。所有初始化與caller檢查不變。byte equality、C/C++同SHA、relocatable link plan及host fixtures均不能代替原硬體、resident ROM ABI、BOOT/root、IRQ/stack或OTA接受測試。

最後交付以產品上層round71-delivery.json、verification-local.json及immutable package SHA為準；stage與independent設計/實作審核各自保留phase。原source、原code-only layout與記憶體層仍分開驗證，最終link拒絕全部180真實UND，沒有產出executable/BIN。固定輸入是server V4.1.00，並非截圖V4.1.60實機dump。全程無網路／API、target execution／emulation或BLE/CAN/UART/SPI/Flash操作。
