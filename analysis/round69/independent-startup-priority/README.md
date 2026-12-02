# R69：922E 有序初始化的實際 frontier

**目前沒有新的 UND direct callee 可優先補入。** R68 的 C／C++ aggregate ELF 與 layout ET_REL 交叉核對後，922E 的15個有序目標全部defined；其已知直接call／tail閉包包含120個physical bodies、159個跨函式直接轉移site，**0個UND direct callee**。R64列出的18CAA及935C已由後續真正本體閉合，不能繼續當成目前缺口。

[完整機器證據](startup-frontier.json)保存每條直接邊、實際relocation／rd／寬度、到達路徑、15個ordinal及地址引用。不是把所有219個UND當成開機必要函式，也沒有讀新原BIN／canonical／任何opaque資料或新callee本體。

| 初始化順序 | 原callsite → target | 直接閉包body數 | UND地址symbol數 |
|---:|---|---:|---:|
| 1 | 9232 → 18588 | 1 | 0 |
| 2 | 9236 → 9A20 | 5 | 0 |
| 3 | 923A → 19490 | 1 | 0 |
| 4 | 923E → 9E66 | 1 | 0 |
| 5 | 9242 → 12FDC | 19 | 7 |
| 6 | 9246 → 8E82 | 24 | 11 |
| 7 | 9248 → 9B2C | 5 | 1 |
| 8 | 924C → 9936 | 4 | 1 |
| 9 | 924E → 9E2C | 13 | 0 |
| 10 | 9252 → 12B9C | 5 | 2 |
| 11 | 9256 → 14A54 | 1 | 1 |
| 12 | 925A → 1524E | 28 | 16 |
| 13 | 925E → 16DAC | 7 | 1 |
| 14 | 9262 → 17176 | 15 | 5 |
| 15 | 926A → 179CA（rd0 tail） | 7 | 2 |

各列的閉包會共享body／symbol，不能加總成總數。整個922E閉包共有42個UND address symbols、81個實際HI23引用site；其own LO與原數值identity由R68已保留receipt metadata對應。前四步沒有linker-visible address UND，**不表示沒有MMIO／GP／ROM provider或等待條件**。內部conditional、ROM返回與錯誤路徑可能阻斷後續步驟；這是靜態直接圖，不是啟動成功證明。

## 真正應先處理的三項

1. **先於runtime的reset／ROM義務。** 18484實際仍是4B JAL x0 → UND `__tsl9_rom_entry`，保留原數值40000。reset還有四個真HI義務：183FE→data_start（20004000）、18406→stack_top（20010000）、1840E→data_load（1A7E0）、18436→bss_end（2000C950），各有own LO。clock、vector及runtime entry已defined；這不能替代resident ROM行為或最終VMA／LMA／初始化資料證據。應擴充具來源的linker/provider清單，保持fatal UND，不放dummy。
2. **第5步settings的記憶體契約。** 最早帶UND地址的外層步驟是9242→12FDC，其內最低原PC HI為12FF2，own LO為12FF6，指向 `__tsl9_settings_c298`。鏈內還有C308／C408／C490／C590／C690與opaque `__tsl9_settings_default_1a334`，共7個symbol／26個site。應先核identity、addend、provider與初始化狀態，保留未知extent／overlap。最低PC不等於已證實的最早實機記憶體操作；conditional defaults也不一定執行。本包不讀或單獨hash1A334內容，也不猜六份256B配置。
3. **第6步BLE的地址綁定。** 87C4的8ED0／8F5A／8F6C、85E2的8FCA都是HI23地址引用，並非direct calls；另有service callbacks table、heap與version地址義務。應分清地址閉合、ROM registration／callback ABI、buffer/lifetime與實際invocation。父流程另做必要85E2範圍不改變本包R68結論；本worker未讀該新本體，也沒有宣稱BLE／OTA已成功。

[逐項provider義務與具體下一步](provider-obligations.json)還列出AEEC、16C6C、13B5C、170E2在這條初始化閉包內的address-only sites。尤其13B5C雖被R64**全域**分類為direct-code-callee，在本閉包只有170C8的HI地址引用；不能把其他owner的角色移植成一條不存在的直接初始化邊。

## 證據與限制

baseline為實際R68：386files／259inputs，product manifest `0e93499f6914548845ea72c443f6161003236d0e7ffa97170add6a0911e354ad`；root verification `0ba4e3341d29db45ee8999bdb120f44bba2dcebf8cc1534b02e5748b853e5058`。兩語platform各140640B／SHA `a007532978c6f3bc78b600d0724e81b1a9aa68593adedf5effe855dc8654035b`；layout各135424B／SHA `d912bfd04dd66a59f3c779c813414abcc553f8cb28be48b256abf6709e854970`。實際283physical／327FUNC／34components／219UND／1824relocations／1441B RO。

[分析程式](analyze.py)只使用R68純ELF helpers、layout／platform receipts及R64保留startup metadata；不執行helper的producer main，也不解讀RO payload。原已建ELF中只解碼callsite的rd／width bits。第一次探索性query把RO relocation site傳給code-owner assertion而停止，未寫檔；正式查核將非code sites分開，保留此更正且未修改任何來源或producer。

沒有重新編譯／連結或執行任何target，沒有網路／硬體，也沒修改產品、父stage、舊封存、工具、Git或設定。RAM0／4／8及GP間接provider不一定出現在ELF UND；MMIO／ROM等待與callback語義不在直接圖內。manifest與verification身分有回讀，本包沒有重跑全產品完整性或native producer。[封存收據](final-audit.json)列出實際來源與本包member hash。
