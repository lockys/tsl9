# TSL9 原中斷框架與 resident handoff

本輪延續已交付的 681 allocations／8280 RELA／1 resident UND 原生工程，沒有修改原 native 指令或以 reference 取代原機 ROM。新增成果是原兩個 wrapper 的可讀 C/C++ 框架契約，以及原中斷與歷史 resident 啟動的逐指令條件證據。硬體／IRQ ABI／原藍牙 OTA 仍未證明，沒有新 BIN。

## 原映像的中斷契約

`irq-frames/` 從原 ID2966 SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 與當前實際 ELF 核對10個入口／stub及7個直接callee。29個軟體保存GPR的排列來自 compressed load/store raw operands，不是套用一般 C ISR ABI。`8448` 使用既有128B框架，先 OR CSR804 bit5、從frame[0]寫MEPC再恢復；`8498` 自建128B，但不保存gp、MEPC或MSTATUS。RAM4 wrapper也沒有保存RA／a5。保存不足的推論依賴未證的硬體自動保存、CSR804與callee條件，不能把原機行為宣稱為一般C中斷函式。

979E第一個MRET之後仍有338B可達cold code；18D78第一RET之後還有第二RET路徑；12BC8也有第一RET後可達尾段。這些在原native storage和本輪有限CFG內保留，不能在第一個return截斷本體。12個raw-operand反例由同一來源predicate拒絕。

來源seal：`irq-frames/seal.json` SHA256 `1bd641d9033470feab0f50061bc055e118fee5c7ce3764da5fc97f980c946954`。父層已跑 `check-irq.py --check` 唯讀重播通過。

## 新可讀 C11／C++17

模型位於目的地 `experiments/tsl9-v4160-irq-frame-contract/`。`iq_restore_8448` 與 `iq_irq_8498` 以自己的有限 register/frame資料介面重建兩段語義；所有 target 地址只做uint32算術，read/write/CSR/callback/MRET由明示合成backend記錄，沒有target指標轉host pointer、CPU stepper或硬體操作。

callback之後每個restore均從當時live SP重新讀；frame word、SP、gp、MEPC的改變不被偷偷回滾。JALR目標清bit0，a0保留原pointer值；NULL不被自行加guard。未知地址／高位未知目標、部分已知資料、HALT／TRANSFER與provider觀察預算均有明確邊界。MRET只記為來源控制邊界，沒有執行中斷返回。

正式W收據：

- C：`experiments/tsl9-v4160-irq-frame-contract/build/2c7c973652154ec2a8c3bda6167ce4b9-c/verification.json`
- C++：`experiments/tsl9-v4160-irq-frame-contract/build/6cb9fa89353340f39b1cc148b7b3917e-cpp/verification.json`

兩語各16組／1295項自己的host合成檢查通過；原始212B、frame map和所有sealed proof members在編譯前核對，六個model檔和proof pins在執行後再核對。這不是原韌體執行、硬體IRQ或原C ABI驗證；原native仍為681／8280／1UND。

## 歷史 V1.31 resident 的條件 handoff

`resident-handoff/` 只分析保存的官方歷史 reference。其40000入口跳6DE7E，重設GP=20004000／SP=20010000；seed40280複製48B至RAM10..40。Initializer6DE0C設定RAM[0/4/8]為200007D0／2000251C／20002E34。第一copy從402B0複製11828B，目的RAM40..2E74；第二copy從6EAA4複製140B，目的RAM2E70..2EFC；zero則清RAM2EF8..3618共1824B。比較均包含最後一個word。

第二copy最後來源word `[6EB2C,6EB30)` 不在保存HEX內。後續zero覆蓋該目的word不能取消先前LW的未知／fault義務，不能補零或用另一版bytes替代。Initializer在SP頂端2000FFFC保存並重新讀RA，也不證明該物理stack地址存在。

所核230B／66指令的entry、initializer及seed helpers沒有明示MEPC／MTVEC寫入；正常存取、無trap／IRQ等條件下，原APP最後設定的MEPC9008可委派給6DEBE的MRET。這不代表整個resident、非同步中斷或硬體都保留那些CSR。低RAM顯式寫域未與APP globals `[20004000,2000C958)` 重疊，但物理RAM、ISA、stack與IRQ所有權仍未知。RAM4值2000251C可條件映射到flash4278C，未因此證明callback frame ABI。

Reference seal：`resident-handoff/final-audit.json` SHA256 `60dd822cd584afaefbdb609d72bda7b3fad63f4ecf16aa5c9d97c7d3197fc0c1`；父層已跑 `inspect-handoff.py --check` 唯讀重播通過。沒有產生resident provider或替換映像。

獨立模型審查另見 `frame-review/`。目的地是否交付並fresh重建完成，須核同層 `destination-verification.json` 及W的 `exports/v4160-entry-irq-postdelivery-readback.json`，不能僅以本W測試結果代替。
