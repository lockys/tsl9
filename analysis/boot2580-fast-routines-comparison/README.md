# ID2580 BOOT 與 WCH fast erase/program：離線操作順序比較

## 固定輸入與界線

* 原始 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2580-V1.0.00-decoded.bin`，12,288 bytes，SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`；以下 PC 以 `0x1000` 為分析 base，並非實測載入映射。
* 參考為 WCH CH32V20x [固定 commit](https://github.com/openwch/ch32v20x/blob/b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1/EVT/EXAM/SRC/Peripheral/src/ch32v20x_flash.c)，由既有 `../boot2580-erase-sdk-comparison/official-api-response.json` 解碼；34,241 bytes，Git blob SHA-1 `3472a759060f399a5aa5f13b2a5711ee9918717a`，SHA-256 `19c421e76984d9dcb3d9cb813814919333478fc19066787fd0d532f4d37153bd`。commit 關聯依所提供 API metadata，不是獨立驗證 commit tree。SDK 為 C 操作順序，並非其編譯後逐指令結果；不可假定實機使用此 SDK 或控制器。
* BOOT 逐指令 listing 和完整 bytes 覆蓋來自 [既有核對](../boot2580-w-erase-2026-11-01/README.md)，listing SHA-256 `4ff67c0379fcbecc9d87341a026f1d835caf5fdb33d0eb3cbfc401e0cb2d1f4c`。地址範圍如下皆含端點；細節含每條 opcode 見該 listing。mnemonic 為既有反組譯結果，檢查器不獨立解碼 ISA。

## Erase：BOOT 指令組對 SDK C 操作

| 順序 | BOOT `3016..3042` | SDK `850..859` | 比較 |
|---|---|---|---|
| 1 | `3016..3024` 取 CTLR、組 `0x20000`，`3020` 將 destination AND `0xffffff00` | `852` 地址 AND `0xffffff00` | 同向下對齊；BOOT 先讀 CTLR。不是拒絕未對齊地址。 |
| 2 | `3026` 寫 CTLR OR `0x20000`；`3028` 寫 ADDR | `854..855` 設 `CR_PAGE_ER`、寫 ADDR | 操作相同；SDK 常數 `0x20000`。 |
| 3 | `302a..3030` CTLR OR `0x40`；`3032..3036` 反覆讀狀態 bit 0 | `856..857` 設 `CR_STRT_Set`、等待 `SR_BSY` | 控制與輪詢模式相同。 |
| 4 | `3038..3042` 清 `0x20000`、返回 | `858..859` 清 `CR_PAGE_ER`、返回 | 均無 timeout、錯誤回傳或 blank check。 |

## Program：BOOT 指令組對 SDK C 操作

| 順序 | BOOT `3044..30a6` | SDK `890..912` | 比較 |
|---|---|---|---|
| 1 | `3044..3052` 讀 CTLR、destination 對齊 `0xffffff00`、OR `0x10000` | `892..896` size=64、destination 對齊、設 `CR_PAGE_PG` | 同樣截低 8 bits；BOOT 的來源指標不對齊修正。 |
| 2 | `3054..3058` 等 bit 0；`305a..3062` 等 bit 1 | `897..898` 等 `SR_BSY=1`、`SR_WR_BSY=2` | 順序一致；任何一項一直置位可無限等待。 |
| 3 | `3064..3068` 設長度 256；`306c..3078` 以 offset 讀 source word、寫 destination word | `900..902` 每次讀 `*pbuf` 寫 `(uint32_t *)Page_Address` | 正常條件下 64 個 word、offset 0..252。這些是記憶體操作，不證明 Flash 實際寫入。 |
| 4 | `307c..3080` 等 bit 1；`3082..3084` offset 加 4 並判斷 | `903..906` 先遞增兩指標、減 size，然後等 bit 1 | **實際順序差異**：SDK 先更新本地指標/計數再等；BOOT 先等再更新 offset。兩者下一次 word store 都在 poll 結束之後；不宣稱所有異常或非同步情況等價。 |
| 5 | `3088..3090` OR `0x200000`；`3092..309a` 等 bit 0；`309c..30a6` 清 `0x10000` 返回 | `909..912` 設 `CR_PG_STRT=0x200000`、等 busy、清 `CR_PAGE_PG` | 操作次序一致，沒有錯誤碼或 timeout。 |

## 上下文、錯誤與對齊

BOOT wrapper `20f6..2118` 清 CSR mask 136、`2fea..3006` 向 `0x40022004` 和 `0x40022024` 各寫兩個 unlock key，`2fe2..2fe8` 向 `0x4002200c` 寫 `0x31`，呼叫 erase、再呼叫 program，最後 `3008..3014` 設 CTLR `0x8000` 並設 CSR mask 136。CSR 不是保存原值後恢復。SDK `FLASH_Unlock_Fast`（`817..827`）亦寫 KEYR 和 MODEKEYR；`FLASH_Lock_Fast`（`836..839`）設 FLOCK。這些是 wrapper 上下文，不屬於兩個 fast 函式本身；不要將 wrapper 的狀態寫入、CSR 操作或回讀誤認為 SDK 函式內行為。

SDK 定義 `SR_WRPRTERR=0x10`、`SR_EOP=0x20`，但兩個 fast 函式只以 bit 0/1 輪詢，`void` 返回且沒有分支檢查這兩位；BOOT 的兩個 helper 亦只檢查相應 bit，wrapper 不檢查 erase 結果。故例如狀態 `0x10`、`0x20` 或 `0x30` 若 busy bits 均為零，這些輪詢會繼續；**不能把它當作成功或斷言 BOOT 的狀態位具 SDK 語義**。`0x31` 寫入也不能在未確認硬體語義時斷言清除了錯誤。BOOT W 路徑 `2282..228a` 比較 live source 和 destination，差異時靜默返回；這不是控制器錯誤碼，且回讀相等不保證持久性。

兩側 destination 均向下截斷而非報錯：例如 `0x123 → 0x100`，可能觸及呼叫者未意圖的較低地址；`0xffffffff → 0xffffff00` 只是 32-bit 位元運算，不證明地址有效。兩側 source 都以 word 讀取，沒有在這些函式內檢查 source 四位元組對齊；未對齊的 ISA、匯流排及控制器效果未知。無地址範圍、溢位、設備保護或物理 page 幾何驗證；SDK 的 256-byte 註解不證明 BOOT 實機擦除粒度。

## 重現與測試

執行 `python -B analysis/boot2580-fast-routines-comparison/check.py`。其重用前一檢查器的固定 BOOT、listing、參考檔、API metadata、blob 與 SDK hash 驗證，逐列核對 119 條 BOOT bytes；另比對 program SDK 完整 body 和指定 BOOT 指令錨點。正向測試包括地址邊界、bit predicate 與 64 word offset；負向測試包括影像及 SDK 修改/截斷、program 對齊與 poll 修改、操作重排及 listing opcode 修改。修改皆在記憶體，部分語義測試刻意繞過 hash 以檢查順序 gate。這些是靜態資料及算術測試，並非 fault injection、CPU 執行、控制器模擬或實機證明；不連接設備、不刷寫，亦不證明相容性、成功寫入或可啟動。
