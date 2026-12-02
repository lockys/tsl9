# v4.1.60 隔離 143-input inventory probe

**結論：候選隔離 gate 失敗；本 probe 未執行原正式 gate，不能據此判斷其結果。** C、C++ 各自完成編譯、嚴格 inventory 和 unplaced relocatable aggregate link，接著均在既有 `Unexpected unresolved inventory` 失敗。既有 alias link／alias 後檢查因前置失敗而沒有執行；不能稱為完整 gate 通過。探針退出碼 0 僅表示兩個預期失敗均重現。

## 重現

Windows，以已安裝且符合既有 pins 的 NDK LLVM bin 目錄設置 `TOOL_DIR`，不須設備：

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B experiments/v4160-two-leaf-offline/integration_inventory_probe.py $env:TOOL_DIR
python -B -O experiments/v4160-two-leaf-offline/integration_inventory_probe.py $env:TOOL_DIR
```

兩次均實測相同結果；`-O` 作用於外層 probe，子 gate 由原腳本使用 `sys.executable -B` 啟動，不繼承 `-O`。驗證依賴明確例外而非 `assert`。只複製 `src/` 與 `scripts/` 到專案外新系統暫存目錄，編譯產物亦放該處，結束刪除；不修改既有檔案或 BIN，不連設備。

## 修改與驗證範圍

本 probe 對 `integration_attempt.py` 原始 bytes 先驗 SHA-256 `bcf4564f0296ab237a48f1bd451fb48bedfbd0898a86bbe40125977f7b6f0577`，在記憶體改寫後執行；原腳本不被覆寫。候選五個來源、manifest 和 support 的精確變更、pins、profile 與假設沿用 `INTEGRATION-ATTEMPT.md`；原腳本中其餘來源及工具 pin 保留。唯一額外的 gate 檔案修改只發生在隔離副本：

1. 將原本逐一執行兩種語言的 aggregate 迴圈，改為從 probe 指定的單一 mode 執行；以兩次獨立 subprocess 分別執行 C 和 C++，避免 C 的首個失敗遮住 C++。兩次各自仍編譯兩種語言。
2. 僅將 `len(objects) != 140` 檢查換成候選專屬檢查：不得啟用 TX；從已固定且經 support 檢驗的 manifest 按 native code、data、window、opaque 順序建立清單，恰為 143 個互異名稱；實際 objects 必須與該順序的 143 條 built 路徑完全一致且互異；`adc`、`resident-memory` 須使用原本 gate 產生的 localized object。原 manifest 經既有 support pin 及完整檔案雜湊檢驗，候選 manifest 的精確 bytes 另有原腳本 pin。這不是單純更改數字，也不支持 TX 分支。
3. 在原 unresolved inventory 判斷前印出數量、相對於原 72 aliases 加原 7 個 expected 的新增與缺失；**不改該判斷或允許清單**。所有其他 gate 驗證保留，只因首個失敗自然無法到達後續步驟。

每一個改寫 anchor 必須唯一，否則中止。清單核對以同一份固定 manifest 和 built 對照，能檢查組裝順序、重複及 localized 選擇，並非獨立的逐項 source/profile/物件內容基準。支援腳本與 manifest 在副本內的調整是原整合嘗試已有的 173→176 檔、125→128 code units 和 manifest pin 更新，並非正式來源修改。

## 觀察

| mode | inventory | unplaced link | undefined | gate |
|---|---:|---|---:|---|
| C | 143，精確順序／身分 | 成功 | 81 | `Unexpected unresolved inventory` |
| C++ | 143，精確順序／身分 | 成功 | 81 | `Unexpected unresolved inventory` |

探針明確斷言 count、extra 與 missing；但尚未獨立核對所有 alias target。原集合 72 aliases + 7 expected 無缺失；新增恰為 `tsl9_ab72_data`、`tsl9_b3da_data`。這與先前數值 witness 假設一致，但未證實實際 RAM provider、地址、ABI 或運行行為；沒有靜默增加允許符號，也沒有注入 `--defsym` 或執行後續 alias link。下一步須獨立證明 provider 和 relocation，再審核 inventory／完整兩語言 gate；原 layout 並未支持這三個新 leaf 的正式 placement。

## 可信度與限制

原 `integration_attempt.py` 在檢查 `triple_aggregate_probe.py` pin **之前 import 它**，且其傳遞匯入尚未全部預先 pin；本 probe 固定直接腳本仍不能消除 pre-pin 執行與可能副作用，必須信任既有 helper。helper、compiler resource 和依賴閉包非完整供應鏈驗證；存在讀取後改變的競態。此 probe 用的是修改過的候選隔離 gate，不是原正式 gate。輸出 stderr 遮蔽專案和暫存路徑；工具與 source pins 不等於來源可信。與先前 graph/BIN 觀察不同，本次不聲稱 byte diff、layout、可燒錄性或設備行為。
