# R52 C/C++ 主分派器

目標仍是能由原藍牙 OTA 寫入原硬體的 BIN。本輪已新增 [原生分派器](../../experiments/tsl9-contract-model/src/target_dispatch.c)，成果仍是未完成 final link 的 ET_REL，沒有可燒錄 BIN。

| 範圍 | 原始證據 | 重建與驗證 |
| --- | --- | --- |
| mode reader | 8294..829E，3 指令／10B，LBU 2000BFB1 | 既有 state_bfb4−3 地址引用，不新增 RAM |
| dispatcher | 14AF8..1524E，654 指令／1878B | 保留 79 條 JAL，21 call／58 tail，69 distinct target |
| mode table | 1A33C..1A358，7 signed words | 逐 ordinal 對原始 base＋offset 與編譯後相對表達式 |
| bits table | 1A358..1A378，8 signed words | ordinal 4/5/6 仍各自指向 1515C |
| shared C544 | 原既有 206B 私有本體 | strong hidden alias 共體，不複製實作 |
| 1051C | 三個 AUIPC/ADDI 地址操作數 | opaque／角色未明；不讀內容、不宣稱 callback |

[完整規格](native-specs.json)、[新鮮反組譯比對](candidate-evidence.json)、[主 ELF 審核](staged-readonly-audit.json)保存地址與編譯證據。[分派控制流](independent-dispatch-flow/contract.md)與[跳表／共體審核](independent-dispatch-tables/README.md)另由獨立 reviewer 核對。

不能將原暫存器語義簡化為布林：mode>6 的路徑 a0=0 後 tail105C8；common RET 的 live a0 有些是 table-entry 地址；15070→1835A 未重載 a0。只讀取分派本體與兩個明列表，不讀尚未授權的下游或其他 data。

兩語分派 unit 均 8608B／70 UND／121 reloc；platform C/C++ 為 83692／83812B，42 public＋16 hidden／121 UND／736 reloc。新增 2 實體函式與 60B RO；原 244 函式名稱及本體、15 aliases、353B RO 與 82-slot／62 pointer relocation 向量契約保留。20 個舊 component raw SHA 不變，TX 容器因新 alias 改變但原函式逐位元保持。

主 4 次編譯共 444 body checks（包含 image-entry JAL），另列 TX alias RED/GREEN 4 次、68 舊本體檢查。RET stub RED 正確失敗，mode reader 保持通過；缺 alias RED 只在 alias 契約失敗。初始 path lookup 與 C++ 私有名稱問題已修正；初始 GREEN 的 same-section JAL 被 assembler 直接解析為 120 reloc，現用 explicit R_RISCV_JAL 保留完整符號證據。歷史輸入／失敗輸出保留，沒有放寬 oracle。

121 未定義＝42 layout/data＋69 直接下游＋9 callback 地址＋1 opaque 地址。UND 增加是展開分派邊後顯露依賴，不是可燒錄進度百分比。未配置猜測 RAM/ROM、未加入 dummy，原 initialized data、opaque1A334、RF lookup 與 callback table 內容未讀。

[原機條件](native-target-status.md)列出 final link／硬體／BOOT／OTA 缺口。原來源固定 V4.1.00，不能代表 V4.1.60 原機。全程離線、未執行或模擬 target、未操作硬體。
