# 原機執行層進度：多版本啟動層與資料缺口取證

上一輪屬實際進度：已交付22份BIN及跨版本C/C++初步元件。本輪繼續原目標，沒有把主機測試或可連結片段定義成原機OTA成功。

## 新增可核對的原生程式

已從22份實際BIN核對入口JAL、向量／stub導出的模型基址及GP/SP、copy／clear等地址運算，見`startup-evidence.json`與`inspect-startups.py`。ID2966的128B初始化資料、35160B RAM extent及35032B BSS清零域與舊2581不同。因此依各自映像配置，沒有把新版資料直接塞入R81。

新版獨立C/C++元件在`../../experiments/tsl9-v4160-startup/`。138B reset指令、128B初始化bytes、14重定位與35160B單一NOBITS carrier已由C11/C++17編譯及ELF檢查；兩語物件相同。嚴格link因四個真實外部依賴失敗；數值地址夾具只供原byte相等核對，未提供任何外部程式，沒有可燒錄BIN。initializer中的raw指標依賴仍未全部型別化或閉合。

第一次元件審核因assembler將ABS SP目標規範化成null-symbol+0x20010000 addend而被驗證器拒絕。已直接讀ELF relocation修正為核對真實等價形式，沒有放寬size0／ABS或其他14筆角色條件；失敗目錄保留。後續完整C／C++驗證exit0。

## 固定舊Runtime查表缺口

`writer-review/`從實際指令追BF35來源，沒有只用UI或小常數callers假定全域界限。CEBA入口僅截成U8而無q上界；已識別五個直接callers用3／5，CEDA的直接整字寫入給2／4／5。但CF4C將涵蓋q的16B地址窗交給未知ROM function pointer；未證實其真實寫入與隔離條件。CDDA的q&7只改副本，沒有截小查表使用的q。因此不能證明全域q<=238，不能刪除原19D10的缺272B義務。

## 原始載體內容補查

`carrier-content-review/`補查R81僅有metadata的原APK member bodies、wxapkg與原updater等來源，列來源hash、解壓上限、實際覆蓋、長唯一anchors與encoding／decoder結果。沒有以歷輪模型副本或其他版本作新原始資料，沒有因零match就聲稱全域不存在；壓縮媒體或不支援的語意內容仍列未知。此輪沒有取得可關聯同一2581尾端的272B。

## 原機門檻仍未通過

舊R81的兩個UND保持；新版reset元件另有四個明示引用，兩組清單不能相加或互相抵扣。實體晶片／PCB／晶振、resident ROM身分／ABI、IRQ、RAM／stack、根啟動及原藍牙OTA驗收仍缺直接證據。沒有執行／模擬韌體、設備讀寫、車輛控制、網路請求或識別資料外傳。原goal保持未完成；下一步可在固定新版映像中追vector、clock與main的原生實作，原機安全執行仍需硬體證據。
