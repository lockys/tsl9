# ID2580 BOOT erase 與 CH32V20x 參考：離線證據對照

## 證據及限制

固定 BOOT `ID-2580-V1.0.00-decoded.bin` SHA-256 `650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb`；位址 `0x1000` 是分析座標，不是實測映射。指令及 W→wrapper→erase 證據詳見 [原始靜態核對](../boot2580-w-erase-2026-11-01/README.md)。這裡將其與既有本地 [CH32V20x V1.0.2 參考驅動比較](../../experiments/tsl9-NVM-record-layout/README.md)及其[固定檢查器](../../experiments/tsl9-NVM-record-layout/check-erase-page-reference.py)對照。原廠來源連結見該文件；網路 main 可能變動。

本工作區沒有原先保存的 SDK 原始 C 檔，舊紀錄 [flash-chain.json](../v4160-conditional-runtime-2026-10-21/flash-evidence/flash-chain.json) 的路徑仍不存在，舊 receipt 本身未重放。現以使用者提供的 [GitHub API response](official-api-response.json) 解碼原廠來源：固定 [commit b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1 的檔案](https://github.com/openwch/ch32v20x/blob/b375bbbc7dfe8642d6fb7c17e6d3207ee1c3c9c1/EVT/EXAM/SRC/Peripheral/src/ch32v20x_flash.c)，34241 bytes，Git blob SHA-1 `3472a759060f399a5aa5f13b2a5711ee9918717a`（以 `blob 34241\0` 加原始 bytes 計算），SHA-256 `19c421e76984d9dcb3d9cb813814919333478fc19066787fd0d532f4d37153bd`，恰與舊紀錄固定 hash 相同；歷史固定 hash 未更改。API metadata 和內容一致不等於離線獨立驗證 GitHub commit tree 或傳輸來源；commit 關聯依提供的 response URL。無原廠手冊，且此版本不代表原機實際硬體。

## 對照與差異

| 觀察 | ID2580 靜態路徑 | 本次解碼的 CH32V20x 參考 |
|---|---|---|
| 粒度 | `0x3020` 地址向下對齊 256；W 正常路徑四個 destination offset 0、256、512、768。這是呼叫／地址步長，不單獨證明物理擦除範圍。 | 一般 `FLASH_ErasePage` 註解 4 KB；`FLASH_ErasePage_Fast` 註解 256 bytes。二者不要混同。 |
| 控制 | `0x40022010` OR `0x20000`，地址寫 `0x40022014`，OR `0x40`；之後清 `0x20000`。 | 固定檢查器記錄 fast 使用 `CR_PAGE_ER=0x20000`、`CR_STRT_Set=0x40`，寫 ADDR，並以 `0xFFFFFF00` 對齊。數值與順序相符是模式對應，不是型號識別。 |
| 狀態 | 讀 `0x4002200c` 的 bit 0，非零就無期限輪詢；清零後繼續，不判斷其他狀態位。wrapper 未依 erase 結果決定是否 program。 | 原始碼第 850–859 行 fast 函式只以 `SR_BSY=1` 的 while 迴圈等待，無 timeout 或錯誤碼回傳；一般 4 KB 函式另有狀態等待與回傳，不可混同。此處沒有可獨立核對的原廠手冊或完整狀態錯誤定義，因此不臆測其他位或將 busy 清零當成功。 |

BOOT 的 `0x4002200c` 先寫入十進位 49（`0x31`）；數值吻合並不能證明在未知控制器上的清除語義、錯誤是否已發生或已清除。程式只在後續 readback 差異時靜默返回；這不是 erase 錯誤碼。busy 不清會卡住；即使清除及 readback 相等也不能證明擦除成功、持久性或可啟動。實機型號、控制器、粒度、地址 alias、狀態位語義均未知；不能由參考型號推定。

## 重現

```
python -B analysis/boot2580-erase-sdk-comparison/check.py
python -B analysis/boot2580-erase-sdk-comparison/check.py --sdk /path/to/ch32v20x_flash.c
```

固定 hash 檢查 BOOT、既有 119 條 listing 及比較檢查器，並逐列核對原始指令 bytes；listing mnemonic 並未獨立解碼。解碼 API 的 base64，在記憶體核對 metadata、長度、Git blob SHA-1、既有 SDK SHA-256、原始碼錨點及 fast 函式完整順序。來源常數在第 25、29、34 行，4 KB 註解第 134 行、256 byte 註解第 844 行；BOOT 指令位置詳見原始靜態核對。負向測試改變及截斷各固定證據，並拒絕錯誤 SDK；所有變更只在記憶體。另指定的 SDK 檔不存在或 hash 不符時失敗；API response 缺損、內容或 metadata 改動亦有負向測試。即使提供正確檔案，錨點存在也不等於完整語義驗證。未連接或操作硬體、執行 target、模擬 flash、寫入 firmware 或影響其他工作。
