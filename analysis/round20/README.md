# 第二十輪：A1／17048 靜態反組譯與狀態對照

這輪繼續分析固定 TSL9 server Runtime BIN，優先釐清使用者剛問的「免打擾」相關路徑。已新增可讀的 [反組譯文字](DISASSEMBLY.asm.txt)、16個函式本體與相關caller／初始化視窗、APK名稱及回報位元的交叉證據。

**本輪是靜態反組譯與分析，沒有新增可執行的免打擾／車輛控制功能。** `re-tsl9` 的87個模型來源仍是R19，109個交付檔案保持原樣。原BIN／APK／JS未執行或模擬，沒有網路API、憑證使用、硬體操作或刷寫。

## 這輪確認了什麼

| 證據 | 已確認內容 | 不能據此宣稱 |
| --- | --- | --- |
| APK UI與更新提示 | hw3／5／6／7／8／19的「AP辅助状态」和更新前「免打扰」提示共用on bit0及A1；hw4／10則把相同A1稱為SIM卡 | A1在所有硬體都等於同一功能，或使用者裝置已確定是某個hw_ver數值 |
| A1 caller | 14704讀payload0，轉為bool，以 `17048(payload0 != 0,1)` 呼叫核心 | 核心所有caller都只會傳0／1 |
| 原生17048 | 使用完整32位輸入判斷、只以SB儲存低byte；有啟用gate、狀態store、回饋helper、事件取消及排程鏈 | 這只是單純boolean assignment、功能本體或車端效果已重建 |
| 原生16F4A／17024／170E2／17176 | 已解出間隔計算、事件提出／處理優先順序、task建立、初始化設定及已知helper呼叫 | ROM provider返回、實際elapsed time、排程成功或所有consumer已閉合 |
| A0回報對照 | getter843A讀gp+364，A0把此值先放39(sp)，payload從20(sp)起，對應index19；APK也從i[19]取on | 回報byte等於車輛AP已啟用或車端接受的ACK |

App另外把「车辆AP状态」放在on bit5，「AP恢复状态」放在fxp bit0並走A6。**A1輔助enable、車輛AP observation及恢復設定必須分開。** 詳細來源、UTF-8／UTF-16範圍與native offsets見 [APK映射](apk-map/README.md)。

A1所改RAM enable也不同於持久config。APK有「是否保存状态」欄位，但限定硬體的序列化會把對應byte清零，不能由該欄位存在就推斷TSL9重啟後必然保存A1。也不能由畫面名稱TSL9直接推得所有封裝分支的hw_ver。

## 為何不能把核心寫成一個bool

直接核心輸入 `0x100` 是明確反例：它在完整暫存器判斷中非零，卻向enable byte寫入0；後續callee重讀這個byte與外層使用原輸入的分支可走不同路徑。A1 caller先正規化為0／1，所以這不是說正常App會傳0x100，而是說其他caller與核心介面不能被錯誤縮窄。

間隔helper的ROM亂數呼叫、可選餘數、設定重讀、task ID低byte和回呼event優先順序也已列成靜態合約。這些是原始指令／資料流與有限算術反例，沒有執行原生指令或做CPU模擬。見 [核心合約](native-core/contracts.json)、[核心報告](native-core/README.md)、[獨立覆核](independent-review/README.md)。

```mermaid
flowchart TD
    UI["APK：on bit0／A1"] --> CALL["14704：payload轉bool"]
    CALL --> CORE["17048：gate、RAM狀態、後續helper"]
    CORE --> TIMER["16F4A：間隔與ROM事件請求"]
    CORE --> CANCEL["取消／排程／狀態清理路徑"]
    TIMER --> TASK["170E2：事件優先處理"]
    TASK --> OPEN["A212／外部consumer：仍有邊界"]
    CANCEL --> REPORT["13B5C／A0回報鏈"]
    STATE["843A：RAM enable getter"] --> A0["A0 payload index19"]
    A0 --> UI
```

此圖是摘要，省略條件與alias；精確順序、參數及frontier以contracts和原始bytes為準。

## 證據範圍

- native-core：16個完整指定函式本體共482筆指令；另外1個caller與1個初始化視窗共19筆。完整body解碼不等於所有callee／外部效果閉合。
- root census：在固定canonical的27,783個解碼紀錄中找出11個直接目標為17048的候選reference，各取8筆視窗、新鮮解碼共88筆。它不涵蓋indirect references，也不證明每個線性解碼位置在執行時可達。
- 獨立覆核：凍結預期前15個有界範圍353筆新解碼、96筆有限算術列與9個反例；比較時另補222筆解碼。作者501筆全部核對canonical，其中500筆另與獨立fresh解碼重疊。這些數字可能重複，不加總成binary覆蓋率。
- APK映射：21段白名單摘錄、8個完整檔案identity、5段26筆native指令及6個有限搜尋。沒有讀取遠端功能表，也沒有輸出整條minified JS或秘密值。
- [可讀ASM](DISASSEMBLY.asm.txt) 由native-core與rootcaller保留證據產生，共589筆顯示指令，包含視窗與重複上下文，不是589個唯一指令位置。

所有新r2指令逐筆核對原BIN與固定canonical的bytes／size／opcode，保留來源與工具雜湊。Runtime 76,800 bytes，SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，VA基址0x8000，file offset=VA−0x8000。工具為既有radare2 6.2.4+1，沒有安裝新引擎。

## 程式與交付狀態

重建程式繼續保存在 `C:\Users\locky\Documents\projects\re-tsl9`，本輪新增分析報告於其 `analysis\round20`。模型仍是R19的部分離線重建；免打擾仍不能算可用功能。本輪未重跑C／C++行為測試，既有R19的30次host結果只保留為歷史證據，[model-status.json](model-status.json) 核對來源未改。

完整工作證據與可重做稽核程式位於來源工作區 `C:\Users\locky\Documents\Codex\2026-10-13\rea-https-github-com-morluto-rea\apk-analysis\tsl9-function-hardware\twentieth-round`。複製到analysis的稽核腳本是原始快照，使用原證據工作區／工具路徑；沒有宣稱報告目錄本身是獨立可攜的執行環境。

[驗證結果](verification.json)、[本輪交付清單](delivery-audit.json)、[後續缺口](next-work.md)。
