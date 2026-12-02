# R54 C/C++ 模式切換與篩選器支援

目標仍是原藍牙OTA可寫入原硬體的C/C++ BIN。本輪已新增 [原生來源](../../experiments/tsl9-contract-model/src/target_mode_setup.c)，使既有105C8呼叫接回完整實作，並補齊本cohort依賴；成果仍為未完成final link的ET_REL。

| 範圍 | 指令／bytes | 已確認的原始契約 |
| --- | --- | --- |
| 10586..105C8 | 21／66 | 清除／取消的原順序、ROM slot40048、既有9ACE及兩個callback地址 |
| 105C8..1063C | 39／116 | raw32模式、低8位寫入／設定、原排程與13B5C呼叫 |
| 12820..12864 | 29／68 | 14次描述資料設定，不含原12864函式 |
| 128EC..1290A | 12／30 | 原channel與前綴清除，不含原1290A函式 |
| 1291C..129D8 | 66／188 | 四call前綴、完整七路表及全部RET後cases |
| 16B20..16B48 | 15／40 | 低8位通道判斷、raw引數繼續傳遞 |
| 16B48..16B78 | 18／48 | exact raw1/2的原資料準備及下游呼叫 |
| 19944..199FA | 54／182 | 完整byte／word／36B bulk copy指令，排除後方padding |

[規格](native-specs.json)、[raw／完整canonical／fresh r2](candidate-evidence.json)、[主ELF審核](staged-readonly-audit.json)、[獨立控制契約](independent-mode-contract/contract.md)及[獨立建置審核](independent-mode-link/README.md)保留來源位置與限制。

新增data scope僅為branch table1A318..1A334的28B。7個signed offsets皆落在1291C指令邊界，ordinal2/3同129B8仍保留兩槽；native逐槽證明ADD32/SUB32完整表達式與原table-base偏移。沒有讀鄰接opaque1A334、199FC110B來源、initialized data或RFlookup payload。

105C8以低8位傳給1291C，但是否排500ms與是否raw==6均用原32位值，故0x106與6不等價。1291C在四個call後才作unsigned mode>6 guard，不能把guard前移。12820逐輪初始化20B描述資料共14次；其他原未寫的stack欄位不補零。16B20與16B48的channel條件不同，各自保留原raw值與原store。

19944的bulk是9word／36B，先8次LW、移來源指標、第一個SW後才第9次LW，再完成後續SW；不改成memmove。末址加法與aligned-end−32均是raw32算術，未新增wrap／低址underflow防護，未把靜態指令證據宣稱為所有輸入的標準copy語義或實體執行結果。

八個共體aliases分布於feature_init(AF18/D0CC/FEE4)、can_filters(12780/188F6/16A38)、scheduler_gpio(9ACE)及dispatch_control(1063C)。每個alias都須strong GLOBAL/FUNC/HIDDEN且與原private body同section/value/size/type，沒有第二份程式。既有1049A/908E/9102 aliases與public8202/9B14/1290A直接共用。

13B5C原呼叫保持a0=0與原控制流，其本體不讀、不重建、不改成成功。104AE／199FC維持opaque地址；歷史揭露：選scope時曾看104AE的canonical指令預覽，但沒有讀其lookup payload，也未編譯該車輛訊框產生器。本輪不追加fresh body讀取。1051C／1041A／AEEC的既有限制保持。

Unit C/C++各6136B／3public／18UND／62reloc／28RO。Platform C91396B、C++91516B，24component／51public＋25hidden／119UND／822reloc／441B RO。舊239實體／256名稱／17aliases與413B RO、vector82/62、IRQ/MEPC原契約保持；新增8實體與8alias，合計247實體／272名稱。19個舊raw component不變，4個僅因共體alias改容器。

RETstub RED兩語8本體與7表項皆失敗，GREEN皆通過；4組alias的missing/present各8次實際exit1/0，原47本體皆保持。主4次編譯488body checks，另列alias RED/GREEN188本體檢查，不是完成百分比。[主審核的欄位修正](producer-corrections.json)保留初次host harness錯誤；原碼、native checker與oracle未改弱。

105C8原3個incoming已閉合；新增兩個opaque引用後為119UND。既有盤點分組為42layout/data、64其他下游、9既有執行／callback引用、4opaque地址；分類不表示同一符號只有一種使用方式。

來源固定server V4.1.00，尚非原機V4.1.60 dump。見[可燒錄條件](native-target-status.md)。全程離線、無target執行／模擬或硬體操作，仍無可燒錄BIN。
