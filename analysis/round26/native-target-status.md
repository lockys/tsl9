# 原機 BIN 相容性狀態 — R26

| 必要項目 | 目前證據 | 結論 |
| --- | --- | --- |
| 固定來源 | V4.1.00 Runtime／BOOT既定hash；118與321條fresh指令核對 | 非使用者V4.1.60裝置dump |
| DND與提示／回報控制 | 32入口共用C；核心內部直接呼叫9432／13B5C；兩份獨立契約及adapter測試 | 已移植選定邏輯，仍需外部provider |
| 必要本地callee | 13160的221指令與24個direct target已盤點 | 原生報文建構／傳輸尚未閉合 |
| RV32物件 | C10280B／Cpp11100B；ET_REL；4 exports；1 defined relocation；0undefined／writablealloc | 不是linked firmware或BIN |
| MMIO／RAM／ROM／排程 | v2介面保留value/known及HALT/TRANSFER；host mocks驗證 | 未綁定實際裝置或resident ROM |
| Callback | 170E2、13B5C、1049A、9E8E、9E94、13156、13160邏輯身份 | 新linked wrapper／exact-VA策略未證 |
| MCU／PCB／resident ROM | 缺精確晶片型號、板版次及ROM身份 | 不能由位址／字串推定BOM |
| Startup／linker／IRQ／BSP | 有原始bytes與先前靜態分析，無本板完整target工程 | 未完成 |
| BLE／radio／Flash／CAN／watchdog | 部分host合約與功能來源 | 重要原機執行層待移植／驗證 |
| OTA接受／備份／恢復 | 原協定有分析；沒有替代linked image、台架或原機結果 | 不宣稱可燒錄 |

[callback-bindings.json](callback-bindings.json)要求把邏輯原VA映射到已連結的目標wrapper，或對所選混合／完整策略證明原VA放置。C/C++函式與原ROM註冊回呼的ABI、生命週期與IRQ／scheduler協作都必須實證。不得直接把0x170E2或其他數字當成新物件中的可執行位址。

MMIO地址0x40000400／424／42C／43C只代表固定原碼中的請求身份，沒有憑這些地址宣稱實體外設型號或電路用途。原生function物件是重建進度；原機可燒錄BIN的完整目標仍未達成。
