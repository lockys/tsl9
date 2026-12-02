# V4.1.60 residual entry：獨立整合審查

結論：**PASS，沒有未處理的 blocking finding；target_ready=false**。本審查重新讀取實際 C11／C++17 ELF、source、raw SYMTAB 與每個 RELA 所指定的 SYMTAB，不只接受 producer 的 passed 欄位。沒有重新執行 native producer、編譯器或連結器，也沒有執行／模擬 RV32、連網、操作硬體或讀寫 D。

綁定的最終 native receipt 是 `experiments/tsl9-v4160-startup/build/residual-entry-extension-98daf685c74343d0affb82bac961a05e/verification.json`，SHA-256：

`69f33a420171620676b9beb9e01bcb68800a998764d820767330f11e2f64f074`

審查後的 gate SHA-256 為 `fbb48013a96758eebd165df80e7b10b13b442936c3aab36e3bee383c80019446`；舊 656 gate 仍為 `e4a9f183ac2d7f440e4bd87cbba2135ce161ba3570e40e09de58461dbaff6a95`。`review.json` 保存 170 個實際 input guards，包括 source proof、45-member standalone producer seal、實物、工具與編譯／連結 log。這是 W 的 stage 審查，沒有將結果改稱目的地或實機驗證。

## 已核對的實物

| 項目 | 獨立核對結果 |
|---|---|
| 舊 storage | 全 656 個非空 allocated sections 的 type、flags、address、size、alignment、entsize、raw bytes 保留；包含 NOBITS carrier 的原 metadata。 |
| 舊 symbols | 5569 個 raw symbol records 按 name／section／value／size／info／other 的 Counter 完整保留；新單元與 lld output SECTION／非 allocated attributes marker 的精確增量後，共 5592 records。沒有額外 GLOBAL、weak、ABS provider。 |
| 舊與新 RELA | 8267＋13＝8280；每筆保留 owner section、offset、type、被引用 symbol 的完整角色、**signed addend** 及 multiplicity，另比對所有 S+A 的原數值目標。允許索引重排，不允許換 symbol 後用 addend 抵銷。 |
| 新增 code | `[10C34,10C36)` 2B、`[10C36,10C7A)` 68B、`[10D2E,10D30)` 2B、`[10D30,10D60)` 48B，合計 4 sections／120B／42 instructions；無新 RO、RAM 或 canonical binding。 |
| 新單元契約 | 4 個 default GLOBAL NOTYPE／size0 自有 label；唯一 unit UND 是既有 `__tsl9v4160_ram`，整合後使用原 carrier，原 23 個 canonical UND 完全不變。13 references 的 name、signed A、numeric target 均對原 plan，4 LOW 各保留 own HI anchor。 |
| 原表 | `0x1A548` 的 68B、17 ordinals 逐 word 保留；所在原 191B RO 完整相同，未改為 symbolic table RELA。其他原 RO 一併由 656-section byte equality 保存。 |
| 最終 bytes | 新 witness 的每個已納入 code／RO section 均逐 byte 對固定來源；所有舊 witness section 最終 bytes 不變；placement 逐段對原 VA／size。來源只做相等與雜湊，不輸出 payload 值。 |
| strict link | 讀取實際失敗 log，精確 23 個 UND，且沒有 strict output。這些數值地址仍是義務，並非 resident implementation。 |

C／C++ 單元均為 2048B，SHA `449d79ffdf079e611a06756a776c93de9fdef623b8c6b894c53a66bfad730ec0`；它們與已封存 standalone producer 的實物一致。

兩語 integrated object 均為 478384B，SHA `72aa6c1ea1c081a56a3601052ced8f445a50e05fe79e311292fa7e05db4a354b`；numeric witness 均為 326940B，SHA `4a82ae55a12271b88be53f4735407dfc5d7391938d28cabb66b0a45172faff26`。這些相等是本 reviewer 重讀兩語實物後核對的結果。

## 發現、修正與獨立反例

最初靜態審查發現 S+A-only comparator 無法阻止更換 symbol 並以 addend 抵銷。parent 補上 raw S-role／signed-A Counter。另一項 name-set allocation comparator 會摺疊同名 section；parent 補上 actual count＝unique count＝expected count。後者是 integrated gate 自身的缺口；原後續 linker SIZEOF assertion 仍可能拒絕，**沒有聲稱整個原 producer 可被繞過**。

本包保留 5 個獨立生成的實際 ELF 反例：等價數值目標改成 null-symbol＋numeric A、額外同名 allocation、local 升成 GLOBAL ABS、改新 RET bits、改舊 code bits。全部被 independent checker 與目前 parent gate 拒絕。前兩個也以明示重建的原 predicates 證明原 comparator 會接受；沒有保留修改前完整 source snapshot，因此不宣稱有歷史 preimage。反例 SHA、位置與拒絕原因均在 `review.json`，完整檔在 `countercases/`。

parent 原有 17 個 actual countercases／mode 也逐檔核 hash、用 independent checker 再判為拒絕；C、C++ 實物完全相同，本包的 5 個額外 fixtures 使用共同的 C artifact bytes。review 另保留兩項 reviewer 自身的假設修正：unit 的 RAM origin 是既有 defined carrier，而非 23 UND 之一；`.comment` 有 mapping symbols，故 duplicate-section 反例改用實際 symbol-free 的非 allocated attributes section。兩者都沒有要求改 artifact。

## 尚未證明的部分

獨立解析 ELF program headers 得到 source coverage 76420B、未納入 380B，其中 294B 為 file-backed LOAD padding、193B 與來源不同、86B 沒有 file-backed LOAD。這是來源 bytes 帳目，不是功能完成比例，也不能把 witness 匯出成同內容 BIN。

四個 label 不證明原 C ABI。未知 callee 是否／如何讀取 `1A668`、`1A674`，resident ABI、IRQ ABI、ROM 行為、實體 RAM／stack 有效性與 OTA 均未被本機靜態證據證明；原 23 UND 留待各自證據，沒有 dummy 或新 provider。

## 封存回讀

在原 W 工作目錄：

```powershell
python -B apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/integration-review/checker.py --check
```

此命令僅唯讀核對 seal members、170 個 inputs 及最終 receipt SHA，不重跑 target/native producers。`--receipt <path>` 是封存前完整 independent ELF 審查的重現入口；封存後禁止改寫。`final-audit.json` 封存 4 個核心檔加 5 個反例，共 9 檔；不自我雜湊。
