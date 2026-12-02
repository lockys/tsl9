# RF TX completion 的 event 2 與 APP handler（離線、條件式）

## 固定證據

`scripts/verify-rf-tx-handler-flow.py` 固定原 APP `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，base `0x8000`、76800 bytes、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，另逐 byte 固定 `17234..1726a`、`172b6..17320`、`173a2..173ee`、`173ee..17442`。位址區間右端均不含。原指令解讀另參考 `src/native/receive/rom_driver_family.c`；視窗比對不是獨立反組譯或 CFG 證明。

## 資料流與條件式連結

* `173bc..173c4` 把 APP 位址 `172b6` 傳給當時從 `40080` 讀取的間接目標；正常返回後 `173c6` 將返回值低 byte 存到 live `gp+365`。它可能是 255；APP 此處未檢查。這本身不證明註冊成功、ID 的實際值或 target 身分。
* `17406` 經當時 `[4005c]` 呼叫，a1=2，a0 為當時 `[2000c7a0]` 的 byte。只有當 live GP 使 `gp+365=2000c7a0`，且該 byte 從上述 store 到此讀取間未被覆寫，兩者才相同。連結亦依間接呼叫正常返回及相關 ABI、記憶體有效。不能將 ID 固定為某個數值。
* `17234..1726a` 的路徑經 `[40058]` 傳同一 live `gp+365` byte、event 2 與 raw delay 80；這是另一個動態讀取，不保證與 completion 讀取相同。對兩個 slot 使用 scheduler 命名及調度／取消效果均須附加候選 resident 假設；見 [slot 分析](rf-tx-slot-4005c-conditional.md) 和 [task 派發](../experiments/tsl9-original-APP-task-binding/README.md)。slot 4005c 的候選 stop 是清除請求，**不是觸發 handler 的證據**。
* 若 40080 的已安裝實作按候選介面成功把 `172b6` 登記為該 ID，且 scheduler 選中相同 ID 並以 event 傳入，才進入下述 APP handler。候選 scheduler 的表格、有效 ID、未被改寫與呼叫 ABI 均是條件，非硬體事實；沒有證明事件真的被投遞或取消。

## retry 控制來源與 event 1 的條件鏈

本節沿用 [RF status binding](../experiments/tsl9-original-RF-status-binding/README.md)、[retry tail checker](../scripts/verify-tx-tail-40058.py) 與下方 handler 模型；另固定 APP `17442..17476`、`174ee..1753a` bytes。不是全 APP 所有可能間接入口的窮舉。`174ee` 的 `17504` 是直接尾跳 `17442` 的已知來源：status 2 且 A1 非零，或 A1 為零且 `A2+1 != 2`、`A2+2 != [2000c7aa]`、`A2+3 != [2000c7ab]` 任一成立；後者要求至少四 bytes 可讀，原碼無本地 guard。全部相符則以 A0=0 尾跳 `173ee`。非 status 2 時，unsigned A0 >= 2 且 `low8(A0-17) <= 1` 才重試（不只完整值 17、18）；其他返回。候選 SDK 的可能 callback 呼叫點和 constructor 傳遞證據見上述既有成果，均非實際註冊或呼叫觀測。

進入 `17442` 後先將 `[2000c7a8]` 減一並截為 byte、寫回；結果為零則 A0=1 尾跳 `173ee`，非零才以 A0=`[2000c7a0]`、A1=1、A2=2 尾跳當時 `[40058]`。初值 0 會 wrap 成 255，不能推稱有限重試或時間單位。只有在 slot 按候選介面受理、task ID 與 `173c6` 保存者相同（包括 live GP 位址及中間未覆寫等條件）、註冊成功且排程器送達等條件均成立時，才可能由此到 `172b6`。event 值 **1 是 mask 0x0001（bit 0）**，不是 mask 0x0002（bit 1）：送達 1 時走 `171de`，不是 `13d48`；若同時帶 3，先處理 mask 1 並返回 2，後續是否再送達仍未知。slot 身分、排程成功及實際執行均未證明。

## `172b6` 的有限靜態分支

以 16-bit 輸入 `events` 為界，若各被呼叫函式正常返回且保存所需狀態：

| 優先序 | 條件 | 路徑 | 返回 a0 |
|---|---|---|---|
| 1 | `events & 1` | `172c6 → 171de`，後經 `172fc → a2ee` | `events XOR 1` |
| 2 | bit 1 有、bit 0 無 | `17316 → 13d48` | `events XOR 2` |
| 3 | 兩 bit 均無 | 不呼叫上述路徑 | 0 |

例如輸入 2 時走 `13d48`、正常返回 0；輸入 3 時先走 bit 0 分支、返回 2，不能說 event 2 一定優先處理。`13d48` 之內的副作用與可終止性不在本證明中。這是由原始 bytes 人工解讀出的分支模型，不是目標執行或 callee 效果驗證。

## 重現及負測

```
python scripts/verify-rf-tx-handler-flow.py
python -m unittest discover -s tests -p test_rf_tx_handler_flow.py -v
python scripts/verify-rf-tx-slot-4005c.py
python -m unittest discover -s tests -p test_rf_tx_slot_4005c.py -v
```

retry 分支模型涵蓋狀態、比較失敗、短 buffer 拒絕、counter 0 wrap 與 handler mask 優先序；短 buffer 拒絕是模型前提，並非原碼 guard。模型是人工解讀，不是 ISA 執行。枚舉全部 65536 個 16-bit event 輸入；各固定視窗每 byte 各翻轉一 bit，直接對視窗檢查應拒絕；另測截短、視窗外變更觸發整檔 hash 拒絕、非 uint16 輸入與 bit 0 優先。這不測所有位元突變，也不把模型與 ISA 執行等同。本次不修改 CFG、未接硬體、不聲稱實機 resident、排程結果、時間單位或 RF 完成效果。
