# R72：原 BLE callback87C4 與資料邊界

本輪將原初始化8E82提供給ROM的callback87C4重建為C11／C++17 naked inline assembly。632B／217條原指令、217CFG nodes／232edges、15間接calls與5組PC-relative地址全部保留；不推定ROM原型、實際invocation或事件意義。新資料19A78與descriptor19A94皆保持opaque，未讀取或複製。

|證據|結果|
|---|---|
|[限定scope](SCOPE.md)|只讀87C4開始的可達contiguous code，實際end8A3C；8A3C..8CFA未admit|
|[原capture](callback87c4-code.json)／[metadata更正](callback87c4-code-corrected.json)|632B／217ops，r2 fresh解碼逐指令相同；rawSHA71282c060369bb59e3914b9f28f1fdf97f40c9800c18ac1d2c8d0dc85a01cd4b|
|[獨立callback契約](independent-callback-contract/README.md)|16conditional／10local jumps／15indirect calls；fresh load／null順序／status判斷／回值保留|
|C／C++ unit|6body／9UND／42relocs，5348B，同SHA；舊5body及13B RO保持|
|C／C++平台|34components／286physical／330FUNCnames／72public／44hidden／218UND／1840relocs／1441B RO，142676B，同SHA|
|C／C++ code-only layout|289groups，137392B，同SHA；reset148B與所有既有code/RO保持|
|C／C++記憶體層|38bindings／180UND／1577B RO／35152B NOBITS，137808B，同SHA；無新增storage bytes|
|[parent audit](native-stage-audit.json)|3個舊HI23 U→D；新增5HI+5ownLO恰10relocs；舊285physical／329FUNCnames與33個其他component SHA保持|
|Host|每語2540/0；89native／98總guard，fixture130rows不變，未增加語意覆蓋|
|[current frontier](current-init-frontier.json)|known direct120body／159sites／0directUND；原init地址7/9→6/6；另列新callback19A78依賴|

五組新pair為8870/8874與891C/8920→既有B18C，88BA/88BE與8934/8938→BDF8，8A2A/8A2E→未知19A78。前四組在原RAM容器有地址backing；BDF8標籤為zero-size NOTYPE，不聲稱array/record型別、extent、heap容量或physical RAM。最後一組保持外部UND，沒有以19A84舊13B資料的負偏移偽裝成已提供內容。

原callback保留48B frame、低16位元的條件選擇與實際保存回值、原mask先後、8954先寫returned pointer再於8956判null、跨opaque calls重新取用欄位、8894完整回值等於1與8978僅測bit0的不同判斷。沒有把fresh byte decrement改成飽和減法；相同機器碼是靜態證據，並非執行觀察。

獨立descriptor問題使用已保留官方V1.30/V1.40宣告作候選對照：callsite的LUI0x40＋LW304實際slot為0x40130；a2=16可解釋為encKeySize，不能當descriptor長度；19A78對應slot0x401A4的第三參數也只給候選ABI。SDK結構名／pointer數量與未知resident版本不足以證明原資料範圍，故本輪不admit資料。詳見[independent descriptor contract](independent-descriptor-contract/README.md)。早期scope任務文字0x400130 typo已明記校正；retained指令始終不變。

原capture的schema標題沿用AEEC是metadata誤植；原檔完整保留，另檔只更正schema並記original SHA，rows／地址／bytes／decoder結果不變，未重跑producer。最初unit allowlist檢查拒絕新增兩個資料符號，已加入恰當兩個名字並移除已定義87C4，沒有放寬未知符號。沒有修改任何舊seal。

原initializer136B仍opaque，C/C++ constructor只追加BDF8 label宣告並完整保留6778B前綴；BLE原27660B前綴亦保持。最終交付身份與actual目的地11項驗證以產品上層round72-delivery.json、verification-local.json為準；獨立審核保留各自phase。總memory UND仍180，嚴格最終link沒有產出executable/BIN。server V4.1.00不是實機V4.1.60dump。全程離線，無target執行/模擬、網路/API或硬體操作。
