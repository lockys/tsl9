# ID2966：66 個 materialized-only、兩個 mixed 與 1564E 有限分派

本輪靜態審查確認四份 caller-local readonly carrier 共 56 B；另證明 `1564E` 分派的 253-word／1012 B 有限相對表，從全部 174 個實際 targets 取得新增 case code union 3408 B／1391 instructions。68 個地址的用途 ledger 均保留原符號身分，沒有因取址、相鄰 bytes 或表面像 code 而推定完整物件、ABI 或硬體功能。本 scope 沒有生成 native provider。

## 固定 baseline 與可重播證據

來源 BIN：`exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 B、model base `0x8000`、end exclusive `0x1AC00`，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

Actual baseline：`experiments/tsl9-v4160-startup/build/table-extension-7698075fa486487aae0a3d0803f3e3e5/verification.json`，SHA256 `55ce65555d340f7d82b766c4ee2bc962f909fe7f26416b36d788faef5169d546`。C／C++ 實際 `native-extension.o` 同 SHA256 `4f3c17ada935b9a5f9b7a843dc545814d57ef603c5d8a4035e8b4adf7775b017`。自行解析 actual ELF 核對 392 alloc／4636 RELA／116 UND，以及 spec 的 47 direct-only、66 materialized-only、兩個 mixed、ROM1。

[raw-ledger.json](raw-ledger.json) 保存 68 個原 UND NOTYPE0、93 筆真 AUIPC／ADDI 與 own LOW12I anchor、完整 relocation 欄位、來源 section、原始 numeric 計算與 r2 raw context。[contexts.txt](contexts.txt) 提供可讀索引。每對 raw HI／LOW 的 register、immediate、數值地址均獨立核對；每個 LOW 在同 section 指向該 HI 自身的 anchor。Code／非相對表 RO bytes 與原 BIN 比較，相對表 ET_REL 的 ADD/SUB fixtures 另外處理，未誤當原始 table bytes。

兩個 baseline mixed 的直接引用也解碼原始 JAL immediate 並用 r2 核對：`E76A → AB02`、`13CBE → 137C0`；同符號另有取址引用。這些是原 ELF 的 mixed 身分，不能把它們算作純資料或以新 `__call_*` 取代原地址符號。若稍後提供 body，仍應保留原 NOTYPE0 view，另有真 section-backed helper FUNC。

[review.json](review.json) 逐地址保留 confirmed observation／分類、原 bytes／PC、bounded context 來源、image 剩餘 bytes 與未知。前輪已核 caller 語意透過固定 hash 的舊 review 引用，原 pair 有重複時再比對 raw bytes；本輪新增 references 另列，不把舊 stage 的 counts 或 provider 狀態冒充現況。

## 四份 readonly：56 B 的正式局部 coverage

| Base | Bytes／end exclusive | Read | 可證 index 來源 |
|---|---|---|---|
| `19EA8` | 16／`19EB8` | `CC34 LBU` | `CC20 C.ANDI a4,15`，0..15；後續 a4 保留至 base+index |
| `19EB8` | 16／`19EC8` | `C9C8 LBU` | `C97E C.ANDI a5,15`，0..15；分支路徑不改 a5，直到位址 ADD |
| `19EC8` | 16／`19ED8` | `C9EC LBU` | 同一次 C97E masked register，另一條分支路徑 |
| `1AB50` | 8／`1AB58` | `F8D4 LBU` | `F8BE` fresh LBU，`F8C6 SRLI a3,a4,5`，0..7 |

[readonly-proof.json](readonly-proof.json) 附四份原始 raw bytes／SHA、read-width=1、所有 critical no-clobber instruction paths、normalizer dominance 與當前 actual392 的直接外部入口檢查。`C94E..CC54`、`F860..F97C` 的靜態 CFG 正常入口皆由對應 normalization 支配讀取；critical paths 沒有外部 call。整個 actual392 已捕獲 instruction boundary 的直接 jump／branch／call 入邊亦檢查，沒有能繞過該 normalization 直接到讀取的已知入口。此結果不排除任意 indirect mid-block entry、code corruption 或全 image alias。

`1AB50` 使用的是重讀的 byte；更早對另一筆 LBU 的非零檢查不能套到這一筆，所以保守讀取域包含 index0。mask／shift 的有限集合檢查不是 RV32 stepper；raw mask、source-load、shift mutation，以及非 u8 source 負例由同一 checker 拒絕。

四份 carrier 與 actual392 storage 無重疊，三份 16 B 彼此相接但不重複配置。建議保留原地址 NOTYPE size0 view，另提供只含這些觀察 bytes 的 OBJECT carrier。不補到鄰接地址，不宣稱原始完整 object 型別或 extent。

## 68 地址的用途：本輪新增與仍未知

所有地址的精確 HI／LOW PC 與 93 組 context 見 machine ledger；以下是影響下一批 capture 選擇的結果。

| 地址組 | 觀察與界限 |
|---|---|
| `AB02 137C0` | baseline 已有 direct＋materialized mixed；分開保留兩種引用與 NOTYPE 身分，不能當純資料 |
| `954E 95BC` | caller 將地址放 a0 交 `94EE`；原碼 `94F8 mv t1,a0`、`9506 C.JR t1` 證 code-pointer 使用。新 case 又有 `16242 → 954E`、`16252 → 95BC` 直接 tail；target ABI 仍未證 |
| `99E8` | 以 a1 交 `94EE`，`9502` 存入 RAM pointer 欄位；新 case `1639E` 取址後 `163A8` tail 至 `9124`。不能把 stored pointer／key 直接等同已證 callback ABI |
| `A3CC A4D8 AAD8 B29A D810 E0BA EEE0 F468 FB1E FB5E FE08 17CF4 181A0` | 直接或經 local continuation 作 a0 傳 `9124`／`90B0`；後者可見 key 比較。`DED0 → D810` 是新49 followup 的額外直接用途；`15F4E → FE08` 是本 case 的額外直接用途，保留 mixed 身分 |
| `AAE2 AAF2` | 以 a4 交 `AB08`，原碼 AB1C 存 s2，選定分支 AB36 搬 a0／AB38 call90B0；沒有對目標 bytes 的 caller-local load，不能猜 data extent 或 callback ABI |
| `19CA8 19D08 19D68` | a1 傳給 actual392 已有的 `19BF0` helper。可見 alignment-dependent byte／word copy 路徑；本輪未證全路徑讀取上界。19D08／19D68 call 的 a2=94／106 仍只列引數，不直接產 94／106 B carrier |
| `1AB58` | F9F2 fresh LBU，F9F6 AND7，F9F8 zero escape，FA04 LBU；正常局部路徑 index1..7，讀取 `1AB59..1AB60`。不納入正式 56 B carrier；若未來要提供 base-address view，必須明說 offset0 未在此路徑讀取，不假完整 object |
| `19EA8 19EB8 19EC8 1AB50` | 已提升為上述 56 B 正式 caller-local readonly proof |
| `1056E 1059C 105C4 105D0 105EC` | 經 `1083C` trampoline 的 code-pointer 使用保留；另有 a3→107C6 引用。沒有藉此證目標 ABI／所有 callers 的完整域 |
| `D7A4 D7B0 D7BC D7C8` | 仍只經 D8E2／D90E 作參數傳 9124，沒有已證直接 load/store；相鄰 12 B 不是 12 B data object 證據 |
| `174EE 1979A 197BE 197F0` | stored pointer 欄位可見，後續 target code/data／record ABI 未證 |
| `19DE0 19DEC 19DFC 1A0D8 1A69C 1AB1C` | 未知 ROM／indirect callee 的引數；附近長度常數不能當成讀寫 extent 證明 |
| `19ED8 1A018 1A078` | 真 indexed LBU 用途已見，row／column／RAM index 全域仍未閉合；不用相鄰間距補成 table |
| `1AAE8` | 沿前輪 writer 結論：first LW 在 REM7／writeback 前，u8 全域需 1024 B，image 只剩 280 B，缺 744 B 不填；未知 ROM／alias／lifetime invariant 保留 |
| `1AB48` | fresh u8 index scale2 後 LHU，無無條件 lifetime bound；raw 域需 512 B、source 剩 184 B，不拿其他路徑 AND3 倒推第一次讀取 |

其餘沿原 caller 的未知間接參數／key 用途逐筆記錄；不能依 address prefix 或 raw bytes 外觀把未 capture 的取址目標自動升為 FUNC 或 OBJECT。

## 1564E：單一 253-word 有限域與全部必要 cases

`15630 ANDI s2,s2,255`；`15634 LI a5,252`；`15638 BLTU a5,s2,1578C`。正常 fallthrough 當次 index 為 0..252，並非借用全生命週期輸入假設。`1563C AUIPC a4`／`15640 ADDI` 得 base `1A6F4`；`15644` scale4、`15646` ADD、`15648 LW a5,0(s2)`、`1564C` add-base、`1564E C.JR a5`。全序列 raw opcode／register／immediate 與 r2 解碼雙核。

因此本次讀表恰為 `1A6F4..1AAE8`，253 words／1012 B；結尾碰到未知 `1AAE8` 的起址，沒有把後者缺失 bytes 納入此表。每個 word 保存 raw_u32、signed 顯示、pre-JR address、清 bit0 後 target 與 ADD addend。所有 pre-JR 地址為偶數，174 個 unique targets 均確認在已知或新 CFG 的真 instruction boundary。

重建時每個相對 word 必須保留 `(target + addend - table_base) mod 2^32` 的 ADD32／SUB32 語義，不能任意搬動原始 raw constants。unsigned guard 改 signed 的負例被同一 proof core 拒絕。已知直接 bypass scan 為空，但只涵蓋 actual392＋sealed49＋本次 cases，沒有宣稱全 image／任意 indirect entry 不存在。

新增物理 code：

| Start | End exclusive | Bytes |
|---|---|---:|
| `15650` | `1578C` | 316 |
| `15798` | `163AC` | 3092 |

總共 3408 B／1391 instructions。`1578C..15798` 12 B 已在 sealed49 原碼中，沿用一次；原 `155D0..15650` entry code 亦沿用。從全部 174 targets 出發，不因先前 span／4K 視窗而截掉 cases；linear fallthrough 不 hardcut。family `155D0..163AC` 只作 inventory 選擇，明示向外 tail 留真義務，不聲稱整個原函式 extent。不再出現未知 indirect 或其他必要 nested finite table。

[dispatch-proof.json](dispatch-proof.json) 保存逐 root CFG／r2／table entries／raw negative；[dispatch-relationships.json](dispatch-relationships.json) 是 producer 的共享與連結介面，包含原 PC／raw edge、physical ranges、old storage、new49 fragment offset 與 PCREL。

**義務數量必須分清 snapshot 與引用種類：**新增 code 有 38 direct call sites、32 unique call targets，其中 22 落 actual392／sealed49 已知 code，10 在該 snapshot 未捕獲。再把 91 個 explicit family-outward tails 計入，全部直接控制共有 96 unique targets：30 位於 actual392 storage（29 有 exact public provider，另 FD6A 需 view）、12 位於 sealed49 code、54 在此 snapshot 尚未捕獲。不能把「10 個 call targets」當成全部 gap，也不能把已知 bytes 一律稱 actual linked provider。

FD6A 是唯一需要的新 old-code view：原 section `.text.tsl9v4160.post_table_code_fd6a`、offset0、54 B，section hash `296eb9e4520ca4e911163a82f68439e871acbc79722290529c4d4c079311095b`；boundary raw `8d47`。baseline 所 hash-pin 的 `post-table-code-cfg.json` 內 FA62 graph 提供真 instruction row。應新增 `__tsl9v4160_existing_code_fd6a` 的同 section NOTYPE0 view，不配置 bytes、不改 ABS、不假函式 ABI。其他 shared storage／先前 `existing_code_section_relative_view_no_storage` 角色保持。

原碼只有一組新增 case PCREL：`1639E/163A2 → 99E8`，之後 tail9124，保持 address-only 語意。三舊 opaque `954E/95BC/FE08` 新增直接用途，沿原 NOTYPE 身分；producer 另外捕獲它們的 followup body 可解上列 54 項中的三項。此 dispatch snapshot 故意只以 actual392＋sealed49 判定已知 storage，未把那三份後補 body 冒充已在 baseline ELF；D810 followup 亦另屬 producer scope。

## Host replay 與封存界限

在本 W snapshot 依序執行下列 host scripts，會重寫本目錄相應輸出：

```powershell
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review/inspect-materialized.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review/prove-readonly.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review/classify-materialized.py'
& 'C:/Users/locky/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe' 'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review/inspect-dispatch.py'
```

Tools／decoder／script hashes 與命令保存於 JSON，原路徑固定 W snapshot，移交後不保證原路徑可直接執行。CFG 工作清單與 dominator 是 host 靜態圖分析；有限算式不是 CPU stepper。normal call 的 continuation 不證 callee ABI 或實體執行結果。

本輪未執行 RV32、模擬 CPU／硬體、呼叫網路、改 D／父 source／舊 sealed scope 或產生 BIN。未證完整韌體語意、ROM ABI、硬體適用、可執行／燒錄／OTA。其餘原49的未知間接轉移維持未知，不被本表 cases 的空 indirect 清單取代。機器檔已 freeze，README 與 `seal.json` 完成後停止所有 scope 寫入。
