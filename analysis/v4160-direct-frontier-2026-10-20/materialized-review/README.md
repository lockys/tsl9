# ID2966 direct-frontier：62 個地址用途與有限讀取證據

本輪完成最新 actual ELF 的 60 materialized-only＋兩個 mixed 符號盤點，並新增三項有界證據：19BF0 三個 caller 的條件式來源讀取範圍共 296 B；1808E 六項相對表共 24 B 與必要 case code 56 B；1AB58 僅 offset1..7 的七個 observed read bytes。最後一項沒有可用的 canonical base provider，原 base 仍為 UND，沒有補成 8 B。

## 固定輸入、實際引用與 ROM 分列

原 BIN：`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 B、model base `0x8000`、end exclusive `0x1AC00`，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

Baseline receipt：`experiments/tsl9-v4160-startup/build/table-extension-fbd62902b4e24698974e11070d800cfb/verification.json`，SHA256 `6dbec284574b0cc03d3ec089e9220c4f5b96a5ce49e385f1a2cc2674594e3f25`。C／C++ 實際 `native-extension.o` 同 SHA256 `5d6b36e2c1ea29d3749b8e556f3f582ff8fff26499c5124ced31c0d8ab475524`。

自行解析 actual ELF，核對 453 allocated sections／5765 RELA／145 UND，與 spec 的 82 direct-only＋60 materialized-only＋mixed2＋ROM1 一致。62 個地址均保持 UND NOTYPE、value0／size0；96 筆 HI 引用均有同 section、指向自身 HI anchor 的 own LOW12I。每筆原 AUIPC／ADDI 的 register、immediate 與 numeric address 都重新解碼；actual code／非相對表 RO 與原 BIN 比對，相對表的 ET_REL ADD/SUB fixtures 另行區分。

[raw-ledger.json](raw-ledger.json) 保存所有來源 PC／section、實際 relocations／anchor、raw pair 與 r2 context；[contexts.txt](contexts.txt) 為可讀索引。[review.json](review.json) 逐一保存 62 地址的 confirmed observation、分類與未知。前輪 caller 證據以固定 hash 引用，本輪新增 actual reference 另列，不沿用舊 stage 的 UND／provider counts。

兩個 mixed 分開處理：`EDF2` 的直接引用為 `EED2` JAL、`F0AC` JUMP，另有 F080／F08E 取址；`1552A` 為 `180FA` JAL，另有 `15624` 取址。raw JAL immediate 與 r2 均算回原目標。它們不能當純資料，也不能以另一個 `__call_*` 名稱抹去原 NOTYPE 身分；未來真 helper FUNC 與原地址 view 應分別表達。

ROM 另列：actual ELF 的 reset `18730` 以無 link JUMP 指向 numeric `40000`；只有該地址義務，沒有 resident ROM body／ABI 證明。本輪 new84 又觀察 `8E72 LUI`、`8E76 LW t1,88(a4)` 取 numeric slot `40058`，`8E86 C.JR t1`。這個 slot 內容、目標與 ABI 仍未知，不能因 ELF 只有一個 ROM UND 就稱所有 ROM 間接依賴已解。

## 19BF0：三個 caller 的條件式 exact source interval

[copy-source-proof.json](copy-source-proof.json) 核對 actual453 已提供的 `.text.tsl9v4160.direct_successors_19bf0`，182 B，SHA256 `7ad28bf9e3e203cdaf62539ed4dad2cb81ffe938f457ae43203a5868877836bb`。完整靜態 CFG 沒有外部 call、未知 indirect 或未檢查的向外邊。此處依可見 byte／word 讀寫稱為 copy helper，沒有藉名稱推定 SDK 或完整 C ABI。

| Caller source pair／call | 原始 source | 實際 N | Exact source end exclusive |
|---|---|---:|---|
| `129A4/129A8`／`129B0` | `19CA8` | 96（129A0 immediate） | `19D08` |
| `12AEE/12AF2`／`12AFC` | `19D08` | 94（12AF6 immediate） | `19D66` |
| `12B0C/12B10`／`12B1A` | `19D68` | 106（12B14 immediate） | `19DD2` |

目的地址 D 保留 caller 的真實式子：第一個是 caller 已減 112 後的 current SP；後兩個為 current SP+4。沒有自行把 SP 換成一個方便的 ABI 值。

範圍證明的**數值條件**是 `32 <= D`、`D+N <= UINT32_MAX`、正常 helper entry／原始指令，且無 code／register corruption。它們避免 end addition 溢位與 aligned-end−32 下溢。實體 RAM 是否有效、SP／caller ABI 是否滿足及實際寫入結果均未證；這些與來源端 interval 結論分開。

原碼路徑與讀寬如下：

- source／destination modulo4 不同，或短長度路徑：每次 LBU 1 B，再以 destination cursor 與 end 的 unsigned 比較決定迴圈。
- 相同 modulo4 的對齊路徑：最多三次 1 B 前綴，讓兩端同時對齊；本輪 N 均大於三，不會因前綴先越過 end。
- `19C3C` 在 cursor >= alignedEnd−32 時離開 unroll；否則兩者都 4-byte 對齊，差距至少 36 B。unroll 有九筆 LW：舊 source offsets0..28 的八筆，再 source+=36 後讀 −4，實際第九筆為 offset32..35；destination 同樣前進 36。
- 剩餘 aligned words 以 4 B LW 處理，最後 0..3 B 回到 byte tail。

Host 以 quotient／remainder 建立 interval 分割，逐三個 N、16 種對齊組合核對 source union 恰為 `[0,N)`，不是執行原始 instructions。三個實際 source 均 mod4=0，對應實際子集另存；unroll guard／advance／第九 word operand 的 mutation 被同一 raw checker 拒絕。

三份原始 bytes 共 296 B，對舊453全部 code／RO storage 計算為零重疊。`19D66..19D68` 及 `19DD2` 後的 gap 不補；carrier 只保存所證原始 bytes，不宣稱完整原物件型別／extent，也不把目的 RAM 的物理有效性混入 source-read 證據。

## 1AB58：真七 B，base provider 仍缺模型

[offset-read-proof.json](offset-read-proof.json) 核對 `F9F2` fresh LBU、`F9F6 AND7`、`F9F8` zero escape、`F9FA` base formation、`FA04 LBU`。正常 guarded path 的 index 是 **1..7**，read width=1，實際 bytes 只有 `1AB59..1AB60`（end exclusive）七 B，raw `334c667f99b2cc`。沒有讀 offset0 的證據。

靜態 CFG 顯示 source load／mask／guard 支配該讀取；actual453 已知直接入口掃描沒有繞過 guard 的入邊。檢查範圍不含任意未知 indirect entry 或全 image alias。非 u8／zero-index source 與 mask／guard mutation 均被拒絕。

七 B 與舊 storage 不重疊。原 base `1AB58` 本身不在任何 actual453 allocated storage；它恰為舊 `1AB50` 8 B carrier 的 one-past 地址，這只是數值關係，不能證原同一 object、byte0 已 capture 或可把它算作舊 RO 內部 offset。

本輪只唯讀檢查 `verify-table-extension.py`：`existing_code_views` gate 限 `kind=='code'`、NOTYPE0 與 `0<=offset<bytes`；新 provider 也須對應實際 section offset。以新七 B fragment 的 anchor `1AB59` 算原 base 需 −1 addend，但目前沒有已審查的 data-fragment／canonical-address-anchor 模型，可同時保留舊 `__address_1ab58` 引用身分並正確綁該算式。現 generic 不能直接套 existing-code view 解決這項義務。

因此保留原 `__tsl9v4160_address_1ab58` 為 UND，不做 ABS、不冒負值 canonical provider、不改成 code、不補 byte0、不擴成 8 B object，也不改 generic／verifier。下一步若要整合七 B，需另行設計真 fragment 與不讀 gap 的合法地址算式模型；本輪只交 read proof。

## 1808E：新必要分派與 56 B cases

[dispatch-proof.json](dispatch-proof.json) 綁定 sealed84 main triage 與四份必要 followup；不是將它們冒稱 baseline453 已 linked storage。`18062` 從 numeric RAM `2000C926` fresh LBU；`18066` limit=5，`18072 BLTU a2,a4,1809E` 排除 index>5。正常 fallthrough 當次域為 0..5；後面的 REM6／writeback 不用來縮小先前讀取或宣稱生命週期 invariant。

`18076/1807A` 得 base `1AB04`，scale4／ADD／LW／add-base／JR 的 raw operands 與 r2 全核。中間只改 flags／a0，不 clobber table base 或 target register。單表 `1AB04..1AB1C` 六 words／24 B，所有 pre-JR 地址均偶數，四個真 targets 為 `18090`、`180C6`、`180D4`、`180E2`。這些表項保存 `target+addend-base` 的 ADD32／SUB32 語義，不能把 raw offset 當任意搬移常數。

新增物理 code：`18090..1809E` 14 B、`180C6..180F0` 42 B，共 56 B／20 instructions；共享 `1809E` continuation 與 followup 已捕獲的 54＋40 B 沿用一次。全部 targets 都作 roots，linear 不 hardcut；沒有其他必要 nested domain、沒有新增未知 indirect、沒有新增 call 或向外 callee 義務。Producer 可將整體 coalesce 成 `1805A..180F0` 150 B，但必須保持逐 instruction union／原始 VA，這不變成本報告的原始函式／ABI 宣稱。

[dispatch-relationships.json](dispatch-relationships.json) 提供範圍、原邊、followup boundary row／hash 與 shared storage 介面。guard bypass scan 同時檢查 known jump／branch／direct call，範圍只限 actual453＋sealed84／四 followups＋本 cases，結果為空。表24 B 對 actual453 code／RO 零重疊。此局部表落在原 image 已有 bytes 內，不能因此消除另一個 `1AAE8` index 的生命週期缺口。

## 新84候選 consumer 與仍未知的資料域

Review 把 11 組 candidate raw PCREL 與 actual ELF 的 96 組分列，並以 sealed84／followup 的真 raw+r2 rows 保存來源。

- `1A430@EFAC`、`1A454@EFEE`、`1A478@EFF8` 最終存為 RAM `2000BF88` 的 pointer。可見 setter 把 17 寫 `2000BF86`、counter 位在 `2000BF84`。但 `EE30` consumer 重新 LHU counter／limit，`EE54` 只證當次 `counter<limit`；`EE7E` 載 pointer，`EE86 LHU(pointer+2*counter)`。若 limit 仍17，局部最多讀34 B；沒有 RAM writer／alias／ROM mutation 全生命週期閉包，不能將三地址按相鄰36 B 猜成三個完整物件。未產 carrier。
- `F4D0@F68C/F6BE`、`F578@F6F0/F722` 以 a5 交 `F47E`；`F498 C.JALR a5` 在選定路徑使用原輸入，證 code-pointer 用途。未證目標 ABI 或完整執行域。
- `1805A@18164/18186` 另有 `18156` direct use；原 NOTYPE mixed 身分與新真 helper 分開。`EE30@EFE0` 是交9124的 key；`1AB04@18076` 是上述新表。

Baseline 新取址 `D50A` 作 key 傳9124／90B0；`EDF2`／`1552A` 保 mixed。其餘逐地址 ledger 保留原已核 consumer，特別：`D7A4/D7B0/D7BC/D7C8` 仍只有傳參9124鏈，沒有12 B object證明；`1AAE8` first LW 早於 REM7／writeback，u8 域需1024 B但只剩280 B，缺744 B不補；`1AB48` 的 fresh u8 scale2 LHU 域亦沒有無條件生命週期上界。新的表閉合不替代這些缺口。

## Replay、封存與界限

在此 W snapshot 依序執行下列 host scripts，會重寫相應本目錄輸出：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/inspect-materialized.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/prove-copy-sources.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/prove-offset-read.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/inspect-dispatch.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/classify-materialized.py'
```

工具／script／decoder／原始資料 hashes 與 r2 commands 均保存於 JSON；移交後不保證固定 W 路徑直接可 replay。CFG worklist、dominator 與閉式 interval 算式均是 host 靜態分析，沒有 CPU stepper、原 RV32 執行或硬體模擬。

本輪未改 ROOT／D／舊 sealed scope、既有15個有限表／528 expressions、generic 安全 gate 或分支規則，未網路連線、生成 BIN 或操作 hardware／flash。Native 整合與其 actual ELF checks 屬另一 scope；本證據不證完整功能、callee／ROM ABI、硬體適用、可執行／燒錄／OTA。所有機器檔及 README 由 `seal.json` 封存，完成後停止此 scope 寫入。
