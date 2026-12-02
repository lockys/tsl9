# 第三十二輪：原生 BLE BB／LLE 中斷入口

已新增 [target_irq.c](../../experiments/tsl9-contract-model/src/target_irq.c)／[介面](../../experiments/tsl9-contract-model/src/target_irq.h)，使用C/C++ naked函式內的RV32組合語言，編譯出與固定Runtime兩個完整中斷入口逐byte相同的程式。沒有執行原BIN或新IRQ，也沒有最終linked image／可藍牙燒錄BIN。

| 完整原入口 | 原生重建及驗證 | 尚未證實 |
| --- | --- | --- |
| BB18492..1849E，4條／12B | RAM[20000004]載入a5、C.JALR link到ra、mret；body SHA f7a24c86bf0be9fc86c0c96ee6947f62ee99e3e99f8f703419047c350557611e | 原核心／PFIC自動context行為與實際RAM指標 |
| LLE8490..8516，64條／134B | 128B frame、29暫存器於sp+4..116成對保存／恢復，讀gp+384 callback、32-bit JALR、mret；body SHA d4cd66dcce6f24ad8ca4dc75e882cb851321268c465e2b644de42e3cd95f7f2a | pointer初始化、callback保護gp、巢狀IRQ與整機stack |
| 有條件GP384 seed | 922E→8E82→19736，再讀RAM[20000008]寫gp+384 | 前序初始化正常返回及實體ROM安裝之真實值 |
| 既有reset／clock | 新platform部分連結保留原R31物件／11個函式body（見獨立審查） | 8個原有layout symbols仍未定義 |

既有linear canonical吞掉LLE首條1971（addi16sp -128）；已對明確8490重新r2解碼及raw bytes核對，尾部63條與canonical一致，加BB4條共67條可直接交叉比對。沒有修改共用canonical或掩蓋這個邊界差異，詳見 [邊界與呼叫證據](irq-boundary.md)。

主staging C／C++均通過完整12B／134B equality。[收據](verification-staging.json)含4次原生建置、8項完整函式比對；沒有把它稱成IRQ動態測試。C／C++單IRQ部分連結均1256B、2exports、0undefined／reloc／writable allocated section；三物件platform為4288／4408B、6defined exports、8個同前layout UND及21relocs。runtime RAM function pointers仍是待證依賴，zeroUND不代表已閉合它們。

[RED證據](tdd-red/README.md)保留compiled mret-only stub的兩項預期失敗；完整實作才通過原byte比較。原入口證據與新原生物件分別交獨立分析，收據位於independent-irq及independent-platform。[原機條件](native-target-status.md)、[計畫](PLAN.md)、[R31來源基線](source-baseline.json)。

仍使用server V4.1.00，非使用者V4.1.60 dump。全程離線、無網路／API、原程式執行或模擬、BLE／CAN／UART／Flash／硬體／刷寫；排除13E6A本體及13EFC/13F00秘密常數。
