# ID2966 direct-frontier evidence

本輪依最新actual ELF追84個非ROM直接入口、三個必要尾端目標與1805A mixed地址，並納入1808E六項有限分派及三個條件式copy來源窗。新增3312B code、320B RO，重用13D48舊140B與17RELA，不重配、不補holes。

`triage/`封存84入口／followups raw CFG與共享關係；`materialized-review/`封存62取址／mixed盤點、有限dispatch、copy來源條件、未證讀域與anchor缺口；`native/`封存C11／C++17來源／plan／CFG、actual ELF與每語言22個反例；`integration-review/`獨立審查完整保留與current入邊。Producer scopes停止寫入後才複製交付，最終review／seal需配對核對。

ROOT receipt（相對workspace）：`experiments/tsl9-v4160-startup/build/table-extension-e1083b45264141229a6826f85a13b0b4/verification.json`，SHA256 `2001fc4b15274f6ce8b7c4ae9c21ab7e18f5010dc70f3a9cfc3ae2abc1e3063c`。整合52874B code、3008B RO、545allocations、6256RELA、534relative expressions、533module providers與兩個existing-code views。Strict保留65真UND，無可燒錄BIN。

Copy來源extent為有條件的source-read證明，不能當實體RAM／stack／ABI驗收。1AB58第0 byte與1AAE8缺744B／index生命週期均未補。詳見實驗`DIRECT-FRONTIER.md`、[REPLAY-NOTES.md](REPLAY-NOTES.md)與[NEXT-WORK.md](NEXT-WORK.md)。

Producer封存文件把前層15個有限分派域簡稱為15個有限表，分類用語見[勘誤](DOCUMENT-CORRECTIONS.md)；原seal與machine證據保留，沒有修改。
