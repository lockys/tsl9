# R58 公開 ROM／startup 參考的獨立核對

本包只讀 workspace 既存公開參考與產品 metadata，沒有網路、安裝、硬體操作、target 編譯／執行／模擬，也沒有新增 original body、初始化資料或 ROM table 內容讀取。R58 的 original pointer-writer 核對由父工作執行，不冒認成本包獨立原碼觀察。本包於 R58 staged work、實際產品仍 R57 時封存。

## 可確認的公開來源

可重跑 `reference-check.py --output apk-analysis/tsl9-function-hardware/fifty-eighth-round/independent-rom-reference/reference-evidence-final.json`，從既存文件擷取相同行號。`reference-evidence-final.json` 保留實際本機容器 size/SHA、原公開 URL、commit、先前擷取時的 original raw SHA 及逐行片段；容器 SHA 與原檔 raw SHA 是不同身分。

- 實際 `hardware/wchble_rom.h` 為 V1.40／2024-01-02 的既存公開參考，243882 bytes，SHA `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`。
- R9 `rom/official-header.json` 是 V1.30／VER_FILE V1.3 的宣告片段，URL revision `64be9554615df522899579633530fd234d685682`，宣告 original header raw SHA `647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c`。原宣告不證明實際板上 ROM 相同。
- R9 `rom/official-examples.json` 實際容器 31765 bytes，SHA `95127e395d53bd5305fffa43acb4443672dd8aa54b2eee63d88bfb85afd9af31`。以下四份全屬上述 `64be...` revision，只保留 numbered-line 片段，不能從容器重算完整原檔 raw SHA。

| 公開原路徑（`EVT/EXAM/BLE/` 下） | 宣告 original raw SHA256 | 已保留行數 |
|---|---|---:|
| `HAL/MCU.c` | `744495aab7e11f1dbadcf423e0196276c7b69a78f6bc67c1aa63c687a67f21bd` | 154 |
| `HAL/Link.ld` | `d9180b8f5f293241b6b7fb74482eeb7645f311daae8e52461526b1083abdaf46` | 35 |
| `OnlyUpdateApp_Peripheral/Startup/startup_ch32v20x_D8W.S` | `97e37fd08a2c26957bb23bdbbff69de35db7ad4c5a74cfb389e8ea9942c30d04` | 37 |
| `LIB/ble_task_scheduler.S` | `5edaebcdabb1ffb49f4184a2c9890ee7a3dc7ff2d50d55d59912227bc5ae7a94` | 127 |

## Provider 參考契約

V1.40 header L2713..2726 定義 `LIB_FLASH_BASE_ADDRESSS=0x40000`、function base `+0x34`、RAM base `0x20000000`，`BLE_LIB_RAM_JT(n)` 以四位元組 stride 讀取 uint32。L2920 的 `TMOS_SystemProcess` 使用 RAMJT(0)，L3082 的 `BB_IRQLibHandler` 使用 RAMJT(1)，L3091 的 `LLE_IRQLibHandler` 使用 RAMJT(2)，分別得到 RAM0、RAM4、RAM8 **公開 ABI 參考**。同 header 的 `LIB_RAM_MAX_SIZE=0x4000` 只是 library 上限宣告；本包沒有據此配置16KB、猜測實體晶片或填入任何 pointer 值。

公開 `MCU.c` L76 標示 `@fn WCHBLE_Init`；L84 是 `void WCHBLE_Init(void)`；L86/87 宣告 `uint8_t i`、`bleConfig_t cfg`。L89 是該 retained 函式開頭第一個可執行 statement：`g_LLE_IRQLibHandlerLocation = (uint32_t)LLE_IRQLibHandler`。L91 之後才比對版本。這提供 RAM8 → cached global 的 source 機制。`ble_task_scheduler.S` L5 只有無型別 `.extern g_LLE_IRQLibHandlerLocation`；L90..92 以 `la a1,global; lw a0,0(a1); jalr x1,0(a0)` 消費該 global。L58..126 使用128B軟體 frame，保存／恢復 x1、x4..x31，跳過 x3/gp。

`g_LLE_IRQLibHandlerLocation` 在 MCU 的 retained154行只有 L89 一處，未保留其宣告。完整本機 V1.40 header 中也無名稱命中。RHS 的 `(uint32_t)` 是轉型，不能證 global 的原宣告型別；assembly extern 亦不能證型別或 linker placement。

父工作在本輪另確認原 prefix 的 RAM8 load→GP+384 store。本包不再讀該 original code，也不自行輸出或重建相鄰身份鏈。公開 cache pattern 與該父方觀察相符；SDK 的 `la global` 本身不證原 target global 就位於 GP+384。舊獨立 R57 已核的 native consumer 則是 `addi a1,gp,384` → `lw a0,0(a1)` → `jalr ra,0(a0)`；RAM8 reference consumer 與 GP384 actual consumer 必須分開。

## 初始化順序與型別限度

公開 MCU retained source 的局部順序為：

1. L89 cache LLE pointer；L91 version check。
2. L98..100 oscillator register 調整；L102 `tmos_memset(&cfg,0,sizeof(bleConfig_t))`。
3. L103/104 設 MEMAddr/MEMLen；L105..108 buffers/TX；L109..114 conditional SNV callbacks；L115..121 clock/connections；L122..131 conditional tsCB/rcCB/idleCB。身份相關 source 分支沒有在本包選取內容。
4. L147..150 若 MEMAddr 為0或 MEMLen<4KiB，reference停留迴圈；L151 `BLE_LibInit(&cfg)`，L152..156 若 raw status 非0則停留迴圈。
5. L157 CRC gate enable；L158 BB IRQ、L159 LLE IRQ enable。

V1.30 `bleConfig_t` L88..117 宣告 MEMAddr:uint32_t、MEMLen:uint16_t、SNVAddr:uint32_t、SNVBlock:uint16_t、SNVNum/BufNumber:uint8_t、BufMaxLen:uint16_t、TxNumEvent/RxNumEvent/TxPower/ConnectNumber:uint8_t、ClockFrequency/ClockAccuracy:uint16_t。MCU L104 把 RHS cast成uint32_t不會把 MEMLen 變成32bit欄位。以上是公開版本型別，並未用新 header 自證 TSL9 stack layout 或 ROM ABI。

公開 callback typedef：srandCB `uint32_t(void)`；idleCB `uint32_t(uint32_t)`；tsCB `uint16_t(void)`；rcCB `void(void)`；staCB `void(uint8_t,uint32_t)`；readFlashCB/writeFlashCB `uint32_t(uint32_t,uint32_t,uint32_t*)`。TSL9 opaque callback 實際 ABI／效果仍須另有證據；本包沒有擴讀 callback body。

## Startup／linker 對照

retained app-only startup L241 載入 symbolic `__global_pointer$`，L244 載入 `_eusrstack`；L275/276 設 mstatus，L278..280 設 `mtvec=vector_base|3`；L282 呼叫 SystemInit，L283/284 設 MEPC=main，L286 跳 `0x40000`，L288 後綴 mret。這可解釋 handoff 形狀；不能證 resident ROM 實際返回機制、mret 是否執行，或 main／IRQ 的實際啟動時刻。Public MCU 的 cache/init/IRQ順序只是 WCHBLE_Init 函式內順序；其 caller 和 startup 到此函式的完整路徑未在 retained片段閉合。

保留的 `HAL/Link.ld` 只有 L1..35，宣告 FLASH0/448K 與 RAM0x20000000/64K，並不是 app-only RAM0x20004000/48K 那份 linker。不得把兩個 linker 混為一談。原 native reset GP=0x20004000 與 GP+384=0x20004180 的關係來自之前固定 original/native證據，不能用這份 HAL linker 推得。

## Inventory／未知

最終 filename-only inventory 捕捉25116個名稱，排除.git/.agents/.codex/node_modules 等指定目錄；沒有獨立 `.a/.ld/.lds/.S/.elf` 檔名。公開 startup/linker/library來源是 JSON保留片段，native編譯產物主要是 `.o`，不是 SDK archive。五個 ZIP 僅檔名可見，未開啟。R9 metadata 宣告 `libwchble.a` 大小1214712、Git blob `00ce15574613ba7b0f0f35768ce358e1dba40990`；舊 boundary 明載 archive未下載或連結，不能當本機 archive 或 ELF證據。

目前仍未知：物理晶片／ROM版本、RAM0/4/8真實指標值與 resident writer、global宣告和SDK linker map、ROM handoff是否成功，以及 IRQ硬體模式。最小後續證據可用父方已限定的 original pointer-writer code及既存新 native審查；若另需公開 exact revision ELF/map/archive，需另行明確選擇來源，不能從這份參考直接捏造 allocation/provider。

`initial-observation.json` 保留非UTF8公開header導致的第一次host觀察失敗及精確checker preimage。成功版本使用byte-preserving Latin-1 view，只允許選取行為ASCII，未改公開來源。沒有target測試結果可宣稱；final-audit只檢查reference身分與當下R57產品metadata完整性。

`final-guard-correction.json` 另保留第一次final guard在看到product包含original BIN後的fail-closed結果。最後guard核R57 manifest本身與317個非target member的size/SHA；兩個original BIN只查exists/size，引用manifest內已宣告hash，未在本輪重讀或重算它們。不能把這項metadata guard說成319個內容全部重新驗證。
