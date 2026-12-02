# TSL9 V4.1.60：補入原生程式與有限資料讀域

本輪從上一輪實際 ELF 的零填補缺口追到原機程式，將四段有 CFG 證據的
指令與一個有限2B資料 view 加入 C/C++ 原生工程。這是原始指令及語義
relocation 的整合，沒有宣稱已還原原 C ABI、完整高階原始碼或實機功能。

## 已驗證的新整合

- 四個非重疊區間：`10CE0..10D2E`78B、`11266..11356`240B、
  `114E2..11544`98B、`11544..119C8`1156B，共1572B／518指令。
  最後兩個入口需要前兩個callee，所以一併捕獲；沒有把剩餘hole全當code。
- 新增88筆direct-control與36組own-HI/LOW，共160筆RELA。原8107筆、
  651配置與所有舊符號occurrence／metadata保留。兩處110F8使用真同section
  NOTYPE11252 anchor 加−346，未新增alias／猜測prototype。
- 17項相對表保留既有191B儲存與原VA，0新增table RELA；七個不同target
  均指向真正已配置的原指令起點。沒有把fixed table稱成symbolic closure。
- `1AB44..1AB46` 的 `F1 FF` 是唯一新RO，條件為live GP+36仍保留
  初始化指標。`1AB38／1AB42` 的讀域未證；兩個GATT12B候選window
  只有條件snapshot證據，本輪未整合，也未閉合canonical名稱。

完整W驗證已先重跑未改動的651 gate，再驗C11／C++17新產物，兩者object
與numeric witness雜湊一致：**656配置／8267RELA／23真UND**。
code72336B、RO3964B，共76300B原source；嚴格連結仍拒絕產生完整ELF。
父驗證器14實際ELF負例／語言與獨立審查的額外負例均拒絕。

實際載入內容也有改善：未表達source由2074B降至500B；其中414B仍是
file-backed LOAD padding，309B與原source不同；另86B沒有LOAD。
上一輪1782B mismatch中的1473B已由真指令／資料取代。這些是來源與
布局數據，**不是功能完成度或硬體相容百分比**。

`gap-code/`、`initializer-consumers/`、`native/` 與
`integration-review/` 分別保存原碼控制流／資料讀域／編譯單元／完整實物
審查。`gatt-data/`記錄未採用的window與ABI界線。`missing-baseline.json`
確認舊實物缺少此次區段；它不是原機執行測試。目的地交付收據另列保護
清單、新增檔案及在`re-tsl9`重新執行完整native gate的結果。

## 尚缺的原機證據

11544只證明被原資料指向並有本地CFG，沒有觀察opaque resident真正呼叫
它。原19間接call／1間接tail、callback生命週期、resident ABI、IRQ、
實體硬體與安裝BOOT仍未閉合。剩餘500B也不能任意填零或拼入另一版本。
23個原canonical義務均保留，沒有用資料存在或原VA數值冒充實作完成。

沒有執行原／重建韌體、模擬MCU、操作BLE/CAN/UART/Flash、呼叫vendor API、
產生可刷BIN或自動GitHub／Drive發布。後續繼續處理剩餘資料／呼叫契約與
原機相容性；完整goal仍未完成，`native_BIN=false`、`OTA_ready=false`。
