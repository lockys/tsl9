# R64 retained-metadata startup frontier

本包只讀R63已保存的32個native來源、C/C++ aggregate/component ELF的符號及重定位，以及既有報告。沒有讀原BIN、canonical、初始化資料或新的未移植callee本體；沒有編譯、執行或模擬target，也沒有網路或硬體操作。R64其他worker的新增原碼與native產物不在本包證明範圍。

## 已確認的分類

[完整逐符號證據](dependency-evidence.json)記錄全部222個實際UND的owner source、native函式、重定位、對應原PC與metadata JSON pointer。C/C++ aggregate UND集合相同；C的495筆UND重定位均有owner與原PC對照，沒有孤立符號或未對應site。

| 角色 | 符號數 | 限制 |
|---|---:|---|
| direct-code callee | 150 | 有實際直接轉移引用，並非150個開機必要步驟 |
| data/layout address | 60 | 地址／linker義務，沒有配置或讀取所指內容 |
| declared-code address-only | 5 | C宣告採函式型別，但此次只有位址引用；不證明真callback ABI |
| opaque address-only | 6 | 1051C、1041A、104AE、199FC、152D2、99C6僅地址 |
| resident-ROM handoff | 1 | `__tsl9_rom_entry`，保留原數值起點40000；實際resident內容未知 |

150個direct UND中，62個的唯一**直接owner**是14AF8命令分派器，85個的唯一直接owner是15378服務primitive，另3個是18CAA、935C與13B5C。總共有247個未閉合direct callsites。這是局部owner分類，並非完整動態call graph或未來間接呼叫的排除證明。

## 真正有序的初始化

[startup-frontier.json](startup-frontier.json)保存所有15個site與actual ELF defined狀態。`__tsl9_runtime_entry`的8FEA以2B C.JAL進922E，8FEC在其返回後呼叫8180。現存922E native來源沒有局部條件分支或間接呼叫：

| 原site | 目標 | 寬度／意義 |
|---|---|---|
| 9232 | 18588 | 4B call |
| 9236 | 9A20 | 4B call |
| 923A | 19490 | 4B call |
| 923E | 9E66 | 4B call |
| 9242 | 12FDC | 4B call |
| 9246 | 8E82 | 2B C.JAL |
| 9248 | 9B2C | 4B call |
| 924C | 9936 | 2B C.JAL |
| 924E | 9E2C | 4B call |
| 9252 | 12B9C | 4B call |
| 9256 | 14A54 | 4B call |
| 925A | 1524E | 4B call |
| 925E | 16DAC | 4B call |
| 9262 | 17176 | 4B call |
| 926A | 179CA | 4B rd0 tail，先恢復caller RA/SP |

15個目標在目前ELF都已defined。來源中「14 callees unported」註解是舊文字，不能取代實際符號證據。只有在入口已到達且前面callee正常返回時，後面的有序call才會被嘗試；MMIO等待、ROM呼叫、外部資料或錯誤均可能阻斷，所以不等於實機開機成功。

直接圖仍存在`922E→8E82→19736→18CAA`與`922E→9E2C→935C`的**可能**路徑，兩個身分相關callee維持opaque。13B5C的保留路徑是`8180→12A68→14AF8→105C8→13B5C`，不在922E已知直接圖中；此差異不排除未知ROM/RAM間接路徑。

8E82的六個直接目標19736、1986A、9058、85C0、12388、173BC均已defined。BLE後續仍依賴實際ROM/RAM provider、87C4/85E2地址、19A94 callback-table地址及共享資料；不存在的間接邊不能靠UND數量補成已證實連線或OTA。

## 對準原機啟動的下一項工作

R63的第一component是`startup_clock.c`，兩語各有10個FUNC symbol，函式size合計1286B。C為2608B容器、C++為2728B容器；兩者`.rodata`皆12B，對應local `native_backend`（C++名為`_ZL14native_backend`）。**容器大小、函式size總和、堆疊frame是不同指標。**

10個FUNC為`sc_init`、`sc_run`、`modify`、`read_s`、`write_s`、`native_read`、`native_write`、`OUTLINED_FUNCTION_0`、`tsl9_sc_native_core`、`sc_native_init`；C++ private helper有mangled names，逐一原名保存在JSON。現有`sc_native_init`的函式size為82B，來源先配置48B frame再呼叫C core。這10個符號是編譯後來源與outlined helper的集合，不能全部稱為新虛構原函式。

兩語所有其他31component對上述clock API/core的**唯一**重定位，是`target_reset.c`之`.text.tsl9_reset` offset120、type19 `R_RISCV_CALL_PLT`指向`sc_native_init`。沒有已知component引用`sc_init`、`sc_run`或private C core；這個bounded陰性結果不能證明未知resident ROM從不使用它們。

父流程選擇新增獨立原生SystemInit完整入口（父方保留的原scope1849E..18588，234B leaf；本worker未重新讀原碼）來替換platform clock component，並保留舊host模型與fixture。此方向直接消除新增frame、C core call及12B backend RO，比再填任意命令callee更對準原機啟動契約。必須驗證reset實際binding、原暫存器／CSR／MMIO／poll／返回契約和最終linker layout；不能僅因移除額外函式而宣稱芯片相容或可燒錄。

## provider與OTA限制

- reset的data-load/start/end、BSS-start/end以及ROM入口仍為明示linker/provider義務；原數值不會自行建立新image資料布局。
- [R58已存報告](../../fifty-eighth-round/README.md)第16行證明原19740有RAM8→GP384 cache writer；同報告18至20行明確不證明RAM8值、建立者或可呼叫性。R64沒有把R57較早bounded陰性結果誤套到目前HAL。
- [R30已存邊界](../../thirtieth-round/README.md)第11行仍把13E6A視為dispatch provider。本包不讀此body，也不虛構一條不存在於native direct ledger的OTA edge。
- 目前未證實physical ROM版本、RAM0/4/8的resident初始化、外部呼叫的GP保持、最終硬體map、BLE收包與更新接受流程。因此本包不交付或認證可在原硬體燒錄的BIN。

## 可重現與封存

`analyze.py`只使用明列R63 retained inputs，ELF reader只解析headers、symbols、strings、relocations，不解碼或執行text/data。其來源guard與證據輸出均有size/SHA。初次C++觀察因誤用C的exact local name而StopIteration，尚未產生輸出；修正為兩個實際名字後成功。初始expression、錯誤與修正限度已保留於startup-frontier的`observation_correction`，沒有改任何native source或oracle。

`seal.py`一次回讀全部input guards及5個本包member、執行有限host metadata反例，再建立第6個member `final-audit.json`。seal後停止寫入。baseline355/243與產品manifest由父流程提供，**此worker沒有重算目的地全部產品**；證據phase固定為R63 delivered retained metadata，不能改稱R64目的地驗證。
