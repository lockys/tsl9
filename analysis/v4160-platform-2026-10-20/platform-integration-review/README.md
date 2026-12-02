# Vector + startup + clock 整合獨立審閱

**PASS；沒有 blocking finding。** 固定對象是 `build/vectors-3fa3c9f60ccc4e0a850120ed9ea15151/verification.json`，baseline 為已獨立審閱並封存的 clock-only `platform-659f2fc111f649cea61b2fbf73c51216`。本次不執行 producer／compiler／linker／RV32，也沒有模擬、網路、硬體或 D/source 修改。

## 實際原生產物

獨立使用 reviewer 自己的 ELF32／symbol／RELA parser，重新核對 source literals、原 BIN、C11／C++17 vector object、merged ET_REL、數值 witness 與 strict log。只以 AST 載入 reviewer 先前 parser 的 function definitions，沒有執行 parent verifier 或其他 producer。所有 receipt source/tool hashes 與當前檔案吻合。

- 13 個新 vector allocations 加原 reset／clock／initializer／RAM，共 17 個非空 allocated sections；沒有額外隱藏 provider、stack 或第二份 RAM storage。
- 真實 file-backed bytes 共 1778B：1322B code + 456B RO（328B capture + 128B initializer）。每個 section 的 size、原 VA 與 bytes 均逐項和固定 ID2966 BIN 比對成功；不是只相信 receipt 的統計數。
- 原 reset138B、clock234B、initializer128B 與 clock-only snapshot 保持相同；原 21 relocation 的位置／種類／目標角色不變。clock 仍是 section-backed FUNC234，reset 仍是 section-backed FUNC138。
- Standalone vector object 保留 15 個未解引用。整合後 reset 與七個 RAM views 由既有 code／carrier 供應，留下九個具名 UND。兩語言 strict log 都只報九項、exit 非零且沒有 strict ELF。九項只是此階段的明示直接義務，不能稱整機只剩九項。
- Witness 以真 4B image entry 為 entry `0x8000`；只有九個未提供 code body 的名稱由 ABS 數字填回以比較原 bytes，沒有用 ABS 取代 clock／vector capture／handler／RAM views。Witness 不是 firmware candidate、可執行／可燒錄產物；沒有 BIN。

## Relocation 與 provider 身分

190 個 vector relocation 加上原 21 個，共 211。獨立核對每筆 exact section／offset／type／target role，並重新從 raw 指令解 immediate：

- 62 筆 R_RISCV_32 逐筆對原始 DWORD，不把 328B capture 的 82 個 word 說成 82 個 IRQ。
- 全部直接 JAL／branch／compressed branch／jump 的目標均獨立解碼，再與 relocation target 比對。
- 18 組 AUIPC + low 指令重新計算地址，含 8 筆 LO12_I 與 10 筆 LO12_S；核對 high rd 等於 low rs1、low 格式／opcode，以及 LO relocation 真正指向對應 high 指令 own anchor。
- 一筆 absolute HI20 僅供 `0x20000000` 地址常數，不是 RAM0 的儲存或執行 provider。
- 所有 plan 定義的全域 symbols 重新核對實際 type、size、section/value；local anchor 以真 section/value+addend 比對，不只比名稱。

`__tsl9v4160_vector_base` 是 size0 NOTYPE，指向同 section 的 `tsl9v4160_vector_captured_view` OBJECT328B，沒有再配置一個 object。Capture 是有限觀察範圍；logical extent／真正 IRQ 數／IRQ ABI／C-callable handler 語意均未證實，header 也沒有宣告可供 C 呼叫的 ISR prototypes。

## RAM views 與反例

七個 view 都與既有 `__tsl9v4160_ram[35160]` 使用完全相同的 NOBITS section index，type NOTYPE、size0，value 差值為 `0x7EBC/0x7EC0/0x7EC1/0x7EC2/0x7EC4/0x7EC8/0x7ECC`。每個值都在 carrier 範圍內，不另供資料型別、欄位 extent 或 runtime 值。

本次直接讀取已保存的 `COUNTERCASE-ABS-RAM.o`；與正常 merged object 只有 symbol section-index 的 2B 不同。獨立 RAM 檢查確實拒絕該 ABS alias，不是只讀取 parent 的 rejected=true 欄位。

`0x20000000/4/8` 仍只是 size0 ABS 地址常數，沒有 storage／contents proof；不能用上述真 carrier views 來宣稱這三處也已閉合。固定 GP `0x20004000` 的 raw GP-relative 操作也保持原樣，不能任意重定位 GP。

## 四個動態呼叫仍未知

| Call VA | 原始 bytes | 讀取 pointer 的數值位址／來源 |
|---|---|---|
| `0x84DA` | `e7000500` | `*(GP+384)`，固定 GP 下為 `*(0x20004180)`；JALR a0 |
| `0x98F8` | `8297` | `*(0x40068)`；LUI `0x40` + LW offset104 後 C.JALR a5 |
| `0x994C` | `8297` | `*(0x2000BEC8)`；s2 由 `0x97BA/97BE` pair 得 `0x2000BEBC`，LW offset12 後 C.JALR a5 |
| `0x18744` | `8297` | `*(0x20000004)`；這一處才是 RAM4 C.JALR wrapper，之後 MRET |

這些來源已由原始小範圍反組譯與 raw bytes 核對。四個 runtime pointer 的值與 target bodies 均未知；九個具名 UND 不包含對這些動態目標的完整閉合。也不能把三個 C.JALR 全部叫成 RAM4 callback。

## 全部非空 allocated sections

| Section | VA | bytes | ELF type |
|---|---|---:|---|
| `.text.tsl9v4160.image_entry` | `0x8000` | 4 | PROGBITS |
| `.rodata.tsl9v4160.vector_capture` | `0x8038` | 328 | PROGBITS |
| `.text.tsl9v4160.handler_8448` | `0x8448` | 78 | PROGBITS |
| `.text.tsl9v4160.handler_8498` | `0x8498` | 134 | PROGBITS |
| `.text.tsl9v4160.handler_979e` | `0x979E` | 442 | PROGBITS |
| `.text.tsl9v4160.handler_12c24` | `0x12C24` | 52 | PROGBITS |
| `.text.tsl9v4160.handler_16fb6` | `0x16FB6` | 76 | PROGBITS |
| `.text.tsl9v4160.vector_loop_pool` | `0x18638` | 114 | PROGBITS |
| `.text.reset` | `0x186AA` | 138 | PROGBITS |
| `.text.tsl9v4160.stub_18734` | `0x18734` | 4 | PROGBITS |
| `.text.tsl9v4160.stub_18738` | `0x18738` | 4 | PROGBITS |
| `.text.tsl9v4160.stub_1873c` | `0x1873C` | 2 | PROGBITS |
| `.text.tsl9v4160.stub_1873e` | `0x1873E` | 12 | PROGBITS |
| `.text.clock` | `0x1874A` | 234 | PROGBITS |
| `.text.tsl9v4160.handler_19bd4` | `0x19BD4` | 28 | PROGBITS |
| `.rodata.initializer` | `0x1AB60` | 128 | PROGBITS |
| `.bss.ram` | `0x20004000` | 35160 | NOBITS |

## 固定收據與界限

| 檔案／範圍 | SHA256 |
|---|---|
| vector-stage verification.json | `e6e7c69f0d84204171116d9e6c99c94087c2f55f0503cad80096a4cb858c2279` |
| clock-only baseline receipt | `1f15b4b477425f29af345c99ac3bd8e5182a8a841e379bfdf0e80e59d7b7d692` |
| merged ET_REL（C/C++相同） | `37c8c3911078cd56f6fa950b0ee7d3674c24fb1b245ecf48f22bf2dceb91b529` |
| witness（C/C++相同） | `5a4687085efa14a59dad66c5830c95a80cdb7adf2011b93cca9fa1bf72df7616` |
| 本 review.json | `e3f08c0004977599ee4172985510ea6e20febf9451c2b24c2f1dec49a6906961` |

僅驗證固定原始數值模型與局部原生 ABI bytes 一致性；尚缺 initializer raw pointer 的完整型別／被指物件、main／ROM／七 direct callees、動態 callback、BOOT/root、實體 MCU／RAM／stack／MMIO／IRQ ABI、完整最終 image 及 OTA 接受度。ID2966 對使用者硬體的適用性也未證實。

Parent 已補 README／PLATFORM.md 的 reset、clock-only、vector-platform 三階段及 4／3／9 個局部 UND 區分。本審閱重新讀取，確認四個動態 call sites 與九 UND 以外的義務、82-word capture／IRQ ABI／硬體未知界限均保留，文件跟進已解決。三份目前文件 hash 已封存於 review.json。Clock-only review 保持原快照，未改寫。

`review.json` 保留全部 section metadata、source hashes、18 pair 數值解碼、四 dynamic call sites、七 RAM views 及各語言 strict log／countercase hash。
