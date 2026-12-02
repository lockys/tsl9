# V1.31 缺字讀取至首個 zero store：控制流與中斷邊界

## 範圍與證據

此研究條件式串接 ID2966 V4.1.60 APP 與公開 V1.31 SDK candidate，並非已安裝 resident 的證明。原始 APP 與 HEX 的 SHA-256 分別為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`、`11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`；逐記錄 sparse HEX 及指令 operand gate 見 [trap-path](../v131-trap-path/README.md)、[source](../v131-startup-source/README.md)。下述是有界靜態指令及條件式推論，不是 CPU 執行紀錄。

## 正常指令邊，而非後覆蓋捷徑

在 seed 寫入成功、RAM 可執行且指令 fetch 確實見到原 bytes，第一段正常返回、第二段前 34 words 正常複製等條件下：

1. 第二次 call `0x6de6e` 到 RAM `0x20000010`，link `0x6de72`；最後一次 guard `0x20000010` 對 inclusive end 成立。
2. `0x20000016`（來源 `0x40286`）讀 `[0x6eb2c,0x6eb30)`；HEX 四個位址皆無記錄。若讀完成，`0x20000018/1a` 分別增加 destination/source，再於 `0x2000001c` store 讀得的 word 到 `0x20002ef8`；loop 跳回 guard，guard 失敗後以 live RA 返回。
3. `0x6de72` 從 live SP+12 **重新讀** RA，`0x6de74` 加回 SP，`0x6de76/7a` 無 link tail 到 RAM `0x20000022`。zero helper 重設 bounds，經 `0x20000032` inclusive guard，到 `0x20000038` 首次寫零至 `0x20002ef8`。因此順序包含缺字讀、對應 store、loop/return、stack read、tail、zero guard，不是讀後直接接 zero。

若讀或 store 不完成、控制被改變、stack read 出錯、RAM code 或上下文被改寫，不能強行接上述正常邊；也不能排除某個未證實 handler 恢復後到達 zero。HEX 無記錄不等於物理讀取失敗或必定觸發 trap。後覆蓋不消除先前讀取義務。

## 啟用狀態與向量

APP `0x18704/08` 建出 `0x1888`，`0x1870c` 為 `CSRRS x0,mstatus,t0`：**OR** 舊值，設定 bit 3、7、11、12；不是將 mstatus 覆寫為 `0x1888`。按標準欄位命名，這包含 MIE、MPIE、MPP 欄位；既有其他 bits 不可假設為 reset 值。此為指令意圖，非 CSR 實際讀回，也不單獨證明某個中斷已使能或會被接受：privilege、個別 enable/pending、PFIC、clock call `0x18720→0x1874a`、後續異步事件與 CSR 實際語意均未在本檢查封閉。不能以「啟動時中斷預設關閉」排除中斷；也不能宣稱實際發生中斷。

`0x18710..1c` 構造並寫 `mtvec=0x803b`，其後 clock 正常返回及無其他改寫的條件下才可說候選路徑繼承該值。所驗 entry/init/seed 有界指令不另寫 CSR；這不是對 clock 或所有 handler 的全域證明。候選 QingKe V4 mode 3 官方規格描述以絕對地址表項分派例外／中斷；APP 表 base `0x8038`，前四 words 為 `0x8000, 0, 0x18738, 0x1873c`，後二目標分別為 MRET 與自迴圈，slot 5 是 `0x8448`。但同步 load fault 的 mcause 到 slot 映射在所查規格和 SDK 中仍未閉合；**不得把 mcause 5 當 slot 5，也不得僅憑 HardFault 名稱斷言 slot 3**。參見 [官方手冊及 SDK 範圍](../qingke-mode3-sync-exception/README.md)。即使讀取真的 fault，選定 handler、重試、返回或停住仍未知。

## runner 的直接同步邊？

有一條 **host model 的同步程式依賴**，但不是硬體事件同步或真實 ISA 路徑的獨立證明：`experiments/tsl9-resident-entry-reference/src/resident_entry.c` 的 `copy_words` 透過 `RI_READ32` callback；`initialize` 僅在第二次 `copy_words` 返回成功後才進入 fresh RA read 與 `RI_ZERO`。`analysis/resident-entry-reference-2026-10-21/composition/test-composition.c` 的 strict provider 遇缺字回 `RI_HALT`，測試斷言 second_words=34、zero_words=0、fresh_ra_reads=0；另選的 synthetic provider 回傳 unknown-mask word 才可走至第一 zero store，該 store 的 assertion 要求先前 unknown word 已寫入同一目的。這是同一 host 呼叫鏈及測試不變式，沒有在 runner 中建模異步中斷、PFIC 仲裁或同步 fault handler；`RI_HALT` 是 provider 決策，不是硬體 fault 證據。既有編譯 mutation 收據敘述見 [composition](../resident-entry-reference-2026-10-21/composition/README.md)，本次未重跑該歷史 build。

## 本次可重跑驗證

`python -B analysis/v131-trap-path/check.py` 及 `python -B analysis/v131-trap-path/test_check.py`：通過，後者 5 tests。`python -B analysis/v131-copy-interrupt-boundary/test_boundary.py`：3 tests 通過；繞過外層 hash 對 MSTATUS、MTVEC、handoff、load、store、RA restore、tail、zero store 共 8 處記憶體內變異逐一驗證拒絕，並檢查 CSRRS、任意舊值保留及 sparse 缺口。這些 mutation 驗證 gate 靈敏度，不是測量實機或所有可能突變。未補字、執行目標、連網、連接硬體或變更無關檔。
