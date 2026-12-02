# 0x105c4 同一批物件的條件式原位連結

這是離線、非韌體的窄範圍實驗，不是 ABI、來源或整合核准。`same_object_link.py` 呼叫既有 `real_contract_gap.run()`，截取其 C11/C++ 各一次 original/split/leaf 實編所得 bytes；其 depfile/header closure 與三物件 contract 必須先通過。既有 aggregate 程式要求編譯 split/leaf 時，橋接器改以**該批 bytes**寫入輸入；original 亦以該批 bytes 取代基線 owner，且要求 saved baseline 的 owner 與之逐 byte 相同。兩個 candidate 輸入在後續操作前反覆檢查原 bytes。其他 139 個 baseline 輸入仍是外部既存資料，並非這批 closure 的產物。既有負例另編譯的錯誤 leaf 僅為負例，不冒稱同一來源。

## 重現（Windows，本機既存 NDK 與 saved baseline）

```powershell
$env:TSL9_AGGREGATE_BASELINE = 'C:\Users\locky\AppData\Local\Temp\tsl9-105c4-aggregate-baseline-3a37d4ba86d6482b9402d3b0ae4080db'
python -B experiments/v4160-105c4-closure-next/same_object_link.py --baseline $env:TSL9_AGGREGATE_BASELINE
python -B experiments/v4160-105c4-closure-next/test_same_object_link.py
python -B -O experiments/v4160-105c4-closure-next/test_same_object_link.py
```

C 和 C++ 的 aggregate 原始及 alias 比較中，nonleaf allocated sections、relocation rows／headers、undefined names，以及 target incoming relocations 均須明確為布林值 `True`；缺項、錯誤類型或不相等均 fail-closed。baseline 不存在、owner 不一致、預期 object 未注入、鏈結或比較失敗亦 fail-closed；不會降級成重新編譯的成功聲明。暫存目錄須在 worktree 外，產物自動刪除。正式來源及原 BIN 僅讀取。程式輸出 JSON 的 `CONDITIONAL_SELECTED_LINK_PASS` 表示下述條件通過，`passed` 和 `flashable` 仍為 false。

## 本機觀察

C11 與 C++ 均通過。既有 selected-link verifier 對 6,278 sections／73,672 bytes 做固定地址 placement，baseline 與 split+leaf 的 section type、flags、地址、大小及 bytes 相同；對原 BIN 依 `offset = address - 0x8000` 投影比較差異為零。連接後選取 bytes SHA-256 為 `bec33ad5e949bcde7f12711a73fdcca773a043e615089d5dabcffdd7a174d35a`。目標 `.text.tsl9_feature_state_records_provider_105c4` 對應 candidate `.leaf`，位址 `0x105c4`、長 12，bytes `034535007115133515008280`。

兩個 caller 的 HI20/LO12-I 跨物件 relocation 與 section-relative label 經既有檢查；連結後 `0x1094c`、`0x10be4` 的 AUIPC/ADDI 均解碼至 `0x105c4`，且指令 bytes 與 BIN 相同。JSON 同時提供 closure 各物件 SHA-256、relocation 檢查、連結器 SHA-256 和 selected 結果；後者的連結器雜湊須匹配已知本機 pin。

實際 aggregate 的缺 leaf 與另編譯錯誤 predicate 控制由既有程式驗證。新測試對兩種語言各自修改實際 candidate aggregate：移除 leaf section 身分，或將 leaf 中 `0x1571` 改為仍可解碼的壓縮 ADDI `0x1575`，分別要求特定 prelink／postlink guard 拒絕。這些是 candidate aggregate 副本上的變異，不是另一批 closure 證據。缺 baseline 亦拒絕。測試亦修改 aggregate 回傳的 nonleaf、undefined 及 relocation 比較結果（包含缺項與錯誤類型），確認主驗證拒絕。

## 界線

* 無人工數值 witness 的 strict selected links 均失敗，undefined 正好為既有 verifier 列出的六個符號；成功鏈結使用人工 `--defsym` 地址及假設 GP `0x20004000`，不證明 provider 存在或其值正確。
* 輸出無 PT_LOAD，不是可載入或可刷寫 image；沒有比較未選取 sections、完整映像、所有 ELF metadata 或執行時行為。選取內容包含 opaque／assembly-backed 素材，不代表均已恢復成 C。
* 雜湊和前後穩定性不建立來源、編譯器、DLL、環境或 saved baseline 的可信根；depfile 的 preflight 與實編是不同程序，不能排除競態或 change-and-restore。既有 aggregate addrsig／symbol 差異仍未解決。
* 對照 bytes 及 relocation 不證明呼叫約定、資料生命週期、實際 ABI 或裝置行為；未連接設備。`real_contract_gap` 與 selected verifier 的其他限制仍適用。
