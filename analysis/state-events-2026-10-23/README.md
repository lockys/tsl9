# 狀態組裝與更新通知

新增 [C/C++ 來源](../../src/native/receive/state_events.c)，完成原始 `137C0–13CDC` 的1308B／461指令，兩語言原位址重定位驗算後全部吻合。**完整原硬體／OTA相容性仍未證；本輪沒有新BIN或燒錄。**

| 原始入口 | 已確認的靜態內容 |
|---|---|
| `137C0` | 33-byte staging／getter位元組裝；依記錄條件，以A1=0xB0、A3=33呼叫8A56 |
| `13B4C` | 零回覆分支、copy-shaped呼叫、8A56與cleanup-shaped tail；實際配置／複製／釋放語意仍取決於未知provider |
| `13BA6` | 比對兩個16-bit ID；相符才寫相應tag byte |
| `13BD2` | 記錄條件與原始0→1索引結構；以A1=0xD1、A3=8呼叫8A56 |
| `13C4E` | 原始無號時間差判斷；立即進137C0或把其函式位址交給既有9124排程器 |
| 既有`81B0` | 完整26B原始C實作重用；4007C間接呼叫後low32(A0×10)>>4，時間單位未證 |

這些是原始指令與呼叫參數；未觀察實際傳送。未假設 opaque call 保留 S／SP／GP，所以也不宣稱索引執行次數有界。40070之後的slot-shaped讀取使用當時S1；配置／copy／cleanup命名僅為候選關聯。

實際圖為7346B code＋60B table、676 FUNC／498 RELA／93 UND。舊6038B及60B表均未改；68舊未解−2接通＋27新增getter＝93。完整來源比對為78個C/H檔、52個native單元、104組／208個物件，原102組與613個產物記錄不變。191個新架構區域不是191項使用者功能。

優先後續：[原始clock完整分支](critical-clock-frontier.json)。原始234B／93指令與現有232B診斷版不同，且有跳至RET後store再回跳的路徑；這是位元組／布局差異，不是實機失敗的證明。必須補齊原機啟動證據。[27個getter清單](next-providers.json)保留作後續依賴工作；96B／first-RET讀取僅為初步分類。

[完整摘要及完成條件](summary.json) · [收據來源](publication-provenance.json) · [重驗方式](../../experiments/tsl9-state-events/README.md)

值得評估：被動記錄路由／狀態診斷，以及延後更新狀態診斷。僅提出構想，未加入裝置功能或記錄實際資料。原收據保留本機，副本僅替換路徑；歷史隱私問題仍未清理，因此沒有commit／push。工作始於2026-10-23，續驗至2026-10-24。

[English](readme.en.md)
