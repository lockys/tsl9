# R69：可燒錄 BIN 的硬體與啟動完成條件

目前交付仍是可核對的 RV32 C/C++ 重建與可重定位物件，**沒有可安全透過原硬體藍牙 OTA 燒錄的 BIN**。本包只讀既有報告，固定 R68 的 386 files／259 inputs／219 UND 基線；沒有讀取原始 BIN、canonical、新函式或資料內容，沒有編譯、執行韌體或連接硬體。

來源檔案、SHA、行號與歷史狀態見 [evidence.json](evidence.json)；九項完成條件見 [gates.json](gates.json)。本包的 host assertions 只檢查證據分類，不能測試韌體。

| 完成條件 | 既有證據支持什麼 | 仍缺少什麼 |
|---|---|---|
| 映像與板子身分 | 目前分析的是 server 提供 V4.1.00；登記／截圖顯示 V4.1.60 | 此硬體實際安裝的 BOOT／Runtime 與板版次對應，不能以 server payload 當作讀回 |
| MCU／PCB／電氣 | CH32V208／D8W 強候選；CAN1／SPI 軟體路徑有映像證據 | 本顆 MCU 完整料號、PCB 版次、晶振、供電、收發器與 pinout；參考板、TSL1/2、TSL8 圖片不能代替 |
| ROM／callback providers | reset 尾交付 ROM40000；HAL 把 RAM8 載入值寫至 GP384 | resident ROM 精確版本及 RAM0／4／8 建立者、值、ABI、時序；快取 writer 不是 provider 來源證明 |
| 記憶體與最終配置 | 原 reset 的 copy／zero 數值範圍已知；部分相對布局已驗 | 最終 VMA／LMA、opaque `.data` 來源、heap／stack／reserved extent；位址與清零不證明配置或 callability |
| 必要程式與連結 | 真本體與共體 alias 能關閉實際引用；strict link 拒絕 219 UND | 必要 code／資料／ROM 契約與所有 final-link obligations；`-r` ET_REL、sh_addr=0 不是 executable／BIN |
| IRQ／clock | 原 BB／LLE、暫存器保存與 MMIO／poll 順序已有靜態證據 | 核心／PFIC／vendor CSR 模式、實際 callback ABI、巢狀 IRQ、stack 與晶振時序；82 records 不能當作實體 IRQ 數 |
| OTA 寫入與 transport | page=1024、4×256 programming、256-word readback 的局部契約 | 實際 Flash 容量／保護／保留區、ROM copy／program ABI、連線及時序；readback ACK 不證明掉電持久性 |
| BOOT 接受／恢復 | BOOT policy、排程、jump8000 有既有局部靜態證據 | root `0x0000..0x0FFF`、installed BOOT 選擇／驗證／fallback；首 byte 6F 與 End ACK 不證明整映像可啟動，也不能反推沒有簽章 |
| 實體完成 | 尚未進行本顆硬體的更新與重新啟動驗收 | 適當範圍下的獨立硬體與恢復條件，以及更新後持久讀回、reset、BLE 恢復／必要功能證據 |

硬體候選有來源，但強度不能升格：固定公開 WCH SDK commit 的 D8W、CAN1 位址與官方記憶體安排，能解釋映像特徵；它不證明這塊 TSL9 的封裝、外部 CAN 控制器／收發器、電源或走線。官方系列的 128KB Flash 與高位 DataFlash alias 也不能直接互相否定或推算板上容量。完整料號／PCB 版次／晶振的文字資料就能縮小候選，無須 UID；仍須另有 resident ROM 與 installed BOOT 對應才能跨下一層證據界線。來源：`hardware` 7–56、58–64、85–96；`image_identity` 9–14。

ROM 缺口具體且很早：R59 確認本機只保留公開 HEX 的 966 個 unique bytes，混有 code／data，並非完整 ROM 或 966B 可執行碼。公開入口轉到 `0x6DD04`，該目標連首 4B 都未保留。RAMJT0／1／2 宣告與 HAL cache 是 consumer／cache 證據；沒有閉合 initializer→RAM0／4／8→consumer。這是有界缺證，不是「所有 ROM 都沒有 writer」。來源：`public_rom` 24–44。

最小且會改變下一步的離線問題已在本包收斂：**把已知 BOOT 接受條件，接到當前 Runtime 候選的結構／連結 gate，問每一層究竟能拒絕什麼、不能證明什麼。** 既有 R7、R66、R68 報告足以建立這張 ledger；首 byte／page readback／End／相對布局／strict-link 必須分欄。這能阻止把「傳送可被接受」誤當「重啟後可用」，並指出缺少 root／ROM／實體資料的確切交接點。此輪不新增替代映像或更新工具。

下一個有條件的本機研究，是在**另有合法取得、精確版本且完整的本地公開 ROM HEX**後，先驗格式與完整身分，再限縮看既有缺口 `0x6DD04` 的 initializer／RAMJT writer；現有片段做不到。即使找到，結果仍只是 public reference，不能取代本顆 resident ROM 綁定。本輪沒有下載或新增該來源。

必要真程式／callback closure 仍能改善 final-link，不能用「尚無硬體證據」否定這類進展；但新增 manifest、測試數量或減少 UND 本身不能證明 BLE 可燒錄。父方 R69 的新 85E2 scope 不在本包讀取或稽核範圍。

歷史狀態已校正：R58 的 18CAA 等缺口、R64 的舊 clock shim／reset 綁定建議，以及 R23 的「沒有 target runtime」都不是 R68 的 current 狀態；18CAA 已在 R67、935C 等檢查鏈已在 R68 重建。保留未知 ROM ABI 與實機條件，不重標歷史 producer、不建議重做已完成的 source mapper 或 R59 inventory。

可重現方式：以本機 Python 執行 `audit.py capture` 後 `audit.py seal`。capture 只讀明列報告與 manifest，seal 回讀來源與自有 member 的 size／SHA；任一輸入 drift 即停止。最終結果見 [final-audit.json](final-audit.json)。封存後本包停止寫入。
