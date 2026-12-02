# R59：HAL儲存與ADC callback的C/C++重建

新增[來源](../../experiments/tsl9-contract-model/src/target_ble_hal_callbacks.c)、[介面](../../experiments/tsl9-contract-model/src/target_ble_hal_callbacks.h)、[驗證器](../../experiments/tsl9-contract-model/verify-target-ble-hal-callbacks-native.ps1)。14完整函式、978B／366指令，C11／C++17 freestanding，原register entry使用RV32 inline assembly。歷史unported symbol名稱保留，三callback已有真正定義。

**尚無原藍牙OTA可燒錄BIN**，目標active；來源固定server V4.1.00，非原機V4.1.60。未產ET_EXEC/BIN、配置最小storage、dummy或任意原址綁定。

## 已確認原碼

[code capture](callback-code.json)逐段核raw；[獨立contract](independent-callback-contract/README.md)另以fresh r2／raw／canonical核全部978B。

|入口|行為|限制|
|---|---|---|
|194EE..1950C|fresh ROM4004C pointer；incoming(a0,a1,a2)→(old a2,old a0,old a1<<2 mod32)，呼叫後回傳0|ROM內容／單位／成功未證|
|19512..19544|old a0/a2保留，unlock→erase(addr)→program(addr,old a2)→lock→delay(1)，回傳0|忽略incoming a1與底層狀態；18C46固定讀256B，不是安全Flash API|
|19544..196B0|128B frame；保存2RCC＋14選定ADC word；配置／啟用／等待status&2／讀low16／reset／還原原順序|無timeout；未整體保存status/data，未證單位／實體結果|
|194B8..194EE|fresh E000F與GP382 byte，32位MUL後等待flag，再關閉位元|時間／GP值／等待終止未證|
|selected18636..18804、18DE0..18DF2|ADC reset/config/channel/data/enable/start/buffer/flag/clock完整相關函式|未新增sample/rank/channel合法化；RV32 variable shift採低5位|

21條4B JAL＝20rd1＋1rd0 tail1865A→18EB4，沒有新AUIPC/data內容引用。raw operands、fresh MMIO／polling／return保持。六新增strong hidden alias共用原四Flash與兩APB2 helper，8518沿用既有alias；逐證alias與private target相同section/value/size且不重複code。

## 原生與host驗證

[RED C](native-red-c.json)／[C++](native-red-cpp.json)實際編譯14個ret stub，各2B，14body全失敗、0reloc、exit1。其後[GREEN C](native-green-c.json)／[C++](native-green-cpp.json)各4816B ET_REL，978B／21JAL／7外部依賴通過，unit SHA e6a37cf4…6f33e4。

[platform C](platform-c.json)／[C++](platform-cpp.json)102584／102704B：28物件、274實體／307名稱、59public／33hidden、120UND／921reloc、441B RO。[唯讀audit](staged-native-readonly-audit.json)核舊260本體／287名稱、25raw components、RO與82vector紀錄保持；三HAL callback pair已defined，沒有新UND。

[board C](board-c.json)／[C++](board-cpp.json)、[storage C](storage-c.json)／[C++](storage-cpp.json)另核3／5hidden aliases。主554body checks是當前unit＋platform兩語cohort，非BIN完成率。[host C](host-c.json)／[C++](host-cpp.json)各2540checks／0failure；[binding](../../evidence/round59-memory-native-binding.json)核58current native來源、51frozen全檔與2完整原source prefix、67suite inputs。130row fixture仍是R56來源子集，不把新callback冒充fixture覆蓋。

父audit開發中曾誤用pair不存在的defined欄位、file-hash helper處理bytes，已改actual relocation defined與SHA256(bytes)；native碼與producer未改。獨立worker保留兩項communication-only更正，最終機器證據978B、21個4B JAL一致。

[交付摘要計數更正](verification-summary-correction.json)另保留修正前收據：PowerShell property enumeration曾把67印成67個1，已依原始host source_sha256的實際67個key修正兩個摘要欄位。11個通過producer、原始收據與native碼沒有改動或重跑。

## ROM與原機缺口

[獨立ROM inventory](independent-rom-inventory/README.md)：本機保留966unique addressed public ROM bytes、102片段／990含重複，包含tableword、code prefix、version文字，不是完整ROM。公開reset第一4B為JAL x0 40000→6DD04；目標bytes未保存，RAM0／4／8 initializer無法追到。檔名盤點有明確排除範圍，不宣稱全disk／archives都不存在。

公開V1.30 marker與HEX舊統計不能證明實機TSL9 resident ROM／MCU／ABI。下一份最小靜態證據是合法本地完整公開HEX的6DD04起64B，實機ROM身分與pointer lifecycle仍須另證；本輪未為此下載或連線。

[原機／BIN條件](native-target-status.md)、[範圍](scope-admission.md)。18CAA身份reader、1A7A0內容及其他先前protected body/payload維持opaque。全程無網路/API、韌體execution/emulation、硬體或BLE/CAN/UART/SPI/Flash；只執行compiler／靜態解碼／metadata host工具。

[REA會話](rea-session-summary.json)是本輪實際binary_session回應摘要；native providers未配置或不支援主機，未開啟target session、安裝引擎或複製工具清單。本輪採既有r2／canonical與本機compiler。

[目的地驗證](destination-verification.json)／[目的地唯讀audit](destination-readonly-audit.json)已確認指定目錄11項檢查通過，331檔／231模型輸入、12備份與36個舊package的4374成員保持。ET_REL／綠燈不代表原機啟動或OTA成功。
