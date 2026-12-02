# App 預期 resident 版本與新官方候選 marker

已完成的離線原碼結果：ID2966 的 `1AB1C` 字串是普通初始化路徑上的預期版本 operand，不能再僅稱為顯示 label，也不能據此宣稱實際 resident 已是 V1.3。

`199F0` 建立 base40000，`199F4` 從 nominal4003C 載入比較 target，`199F6` 從 nominal40034 載入版本字串 pointer。`199FC/19A00` 把 `1AB1C` 放入 a1，a2=21，a0 是40034的word；`19A04` C.JALR後，`19A06`以完整32-bit a0測非零，非零續行19A0A，零則到19A08的無本地出口 self-loop。21B為 `CH32V20x_BLE_LIB_V1.3`，不含1AB31的NUL。未知IRQ／debug／reset／外部mutation仍未排除。

若 resident 能到達main9008，且前置callee返回，原直接路徑為900C→9250、9268→8E88、8EA8→199E2。零結果會阻擋其後19A0A的設定、19AEC的候選BLE_LibInit呼叫與正常返回8EAC。失敗前已有從20000008讀word、寫GP+384及stack frame／save等效果，沒有本地rollback。

新官方HEX固定527568B／SHA `5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23`。使用同scope嚴格carrier工具已產生的第一段 `[40000,6EC56)`，SHA `b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941`，本目錄沒有重做或改寫carrier：

| 原候選word | 實際讀值與含義 |
|---|---|
| 40034 | pointer6E890，該處實際NUL字串為 `CH32V20x_BLE_LIB_V1.40` |
| 4003C | 20000442，屬linked RAM target；本scope沒有證明其安裝／body／ABI |
| 40008 | 18011800，候選UUID兩halfwords1800／1801；不是app版本pointer |

候選marker的前21B是 `CH32V20x_BLE_LIB_V1.4`，在index20即候選`4`與app預期`3`不符，不只是多一個尾端`0`／NUL差異。若比較provider確實遵循保存header的BOOL相等契約，且這些pointer／bytes未變，該差異會返回0並進入19A08。本輪沒有執行候選callee，因此不將這個條件結論宣稱為實體開機結果；該artifact不能據此被認定為可直接替代原resident。

保存的V1.40 header明示 `VER_LIB=BLE_LIB_JT(0)`，40034的第0項是版本data pointer，不能把整表一律型別化為function pointers。header的 `VER_FILE` 是V1.4；候選實際embedded marker另由bytes證為V1.40，沒有以header label代替ROM內容測量。

`199E6` 的另一個 `+8` load是由LUI20000000導出的 **20000008**，不是40008；其word存到GP+384，特殊frame的84D4／84D8／84DA會取該word間接呼叫。pointer生命週期與IRQ ABI仍未知。B0D0及11442的已捕獲本地body是event處理；actual current640內這兩canonical HI分別在B128與12632，而版本literal唯一已查HI在199FC。這個否定範圍只限已查body及current640 references，不排除其他opaque／未捕獲路徑。

`prove-version.py` 在停止要求前已完成一次 `--write`，原指令、actual640 ELF、三個canonical的HI／ownLOW、候選資料及四個raw operand負例均通過；三canonical與原31 UND保持，沒有patch、bypass、provider或可燒錄BIN。負例直接核length／pointer-slot／branch-polarity／RAM-base operands，不靠整份source hash冒充檢查。

使用者切換到APK上傳確認後，本scope只完成本機說明與seal保存，**沒有再執行封存後的checker replay**。seal另記此限制；member hash readback不等同再跑原碼取證。可在日後明確恢復此scope時，使用既有Python工具執行 `prove-version.py --check`；它是本機靜態r2與artifact核對，不執行或模擬RV32。

未下載、發布、修改ROOT／D／舊seal或操作硬體；此scope已停止寫入。
