# R46：Timer 排程與 RF 初始化原生依賴閉合

前輪分類為progress：R45交付259產品檔／202分析檔、10份備份及兩份獨立審查。當前產品manifest06afee50…、delivery2cbc287c…與verification458836be…實際重核，259檔integrity PASS。最初發起的R45 full-audit輸出未取得；CIM觀測亦不可用，不將該次當成fresh audit通過。以實際檔案身份與既有封存證據建立本輪基線。

完整目標仍為可由原硬體BLE OTA寫入的C／C++ BIN，尚未完成。選擇實際main initializer／timer依賴閉合，而不把ET_REL當最終成功。

## 問題與範圍

- 9936 Timer init、9432排程與17176 RF init三個原callee缺本體；移植完整依賴鏈，共12函式／325指令／932B。
- 17直接邊（10條4B JAL、4條2B C.JAL及3條2B C.J）與14組PC pair（6I／8S）預計45reloc，必須由實際ELF核對。
- 函式右端不含：81AA..81B0、843A..8440、9388..93CC、93EE..9432、9432..94CC、9770..977C、9936..99C6、9EDC..9EE2、1049A..104AE、16F4A..17024、17048..170E2、17176..171C2。9432及17176的內部分支尾段不能誤認新函式。
- 原Timer state基址2000BEBC共用既有UND；精算所有I／S-format PC pair。1049A自我函式位址需保留真symbolic relocation，不允許assembler提前解掉後放寬oracle。
- 新state2000BFB4及callback-address13B5C／170E2維持opaque UND，只研究位址引用，不擴讀callback。
- 共用既有完整93CC Timer stop34B、8214 gate42B、908E cancel116B，以3個strong hidden alias無複製碼；GPIO9A02與scheduler9102沿用已存在alias。
- 新module C11／C++17 actual RED/GREEN、三舊module alias缺失RED/GREEN、17object platform、舊physical／alias／raw／vector／RO保存與實際目的地核驗。
- 依REA Step6分工獨立Timer／RF靜態與ELF審查；所有覆寫檔先精確備份，既有R23..R45封存不改，交付同一re-tsl9目錄。

## 限制與未證

只讀固定Runtime／BOOT、fresh r2、編譯自寫RV32 C／C++、ld.lld -r與靜態ELF。無網路/API、上傳、套件安裝、原或重建target執行／模擬、BLE/CAN/UART/SPI/Flash或硬體動作。禁止讀取13EFC/13F00秘密、13E6A及19736/18CAA、935C/9312/9298、87C4/85E2身分鏈本體；新callback13B5C/170E2及既有16C6C不擴讀。

server V4.1.00不等原機V4.1.60。R23 full replacement／hybrid與MCU／PCB問題仍未答，不重問或擅自選擇。ROM／RAM／IRQ／stack／callback ABI、final placement／short jumps、完整功能與OTA仍須證據；不可宣稱可燒錄。
