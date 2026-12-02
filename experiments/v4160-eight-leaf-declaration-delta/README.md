# 10408 declaration delta：限定來源觀察，不是 tree 核准

先前 `v4160-10408-split-proof/proof.py` 已獨立記錄精確替換 `ENTRY int tsl9_state_leaf_entry_10408(void);`；其 baseline 是正式 source（hash 28678f…），不是七 leaf tree 的不同 source hash。`v4160-eight-leaf-aggregate/probe.py` 沿用同一宣告，且要求七 leaf 完整來源 hash 與唯一 old block。tree-delta 的空白要求與此既有設計不同：它的 audit 實際比對宣告後仍故意把 `tree_delta_passed` 設 false，並非宣告意外產生。此處只確認這個已記錄的狹窄變更，不改舊 guard，也不批准其餘 tree。

`audit.py` 以本地固定 SHA-256 比對七 leaf 舊來源、eight run-work-01 實際來源、hidden witness leaf、較早 split proof 和獨立 pure-C leaf；精確驗證唯一原定義、唯一宣告及整份 source 的替換關係。split proof 的獨立 expected 是先前實驗證據，hash pin 是本機 pin，不是外部歷史信任根。pure-C 的 `get_witness` / `witness`、`.leaf` 與 aggregate 的 `tsl9_state_leaf_entry_10408` / hidden `tsl9_witness_10408` / 專用 section 是不同包裝，不可混同。test 對錯名、void、static、缺失、重複及各來源 pin 施加負例；不修改舊 run。檔案系統讀取非原子，不防並行替換或對工具/程式本身的惡意修改。

## 語義與 ABI 界線

七 leaf 原定義是 `REGION void`，`REGION` 含 C++ `extern "C"`、used/noinline/noreturn/aligned，body 用 `lbu a0, 82(gp); ret` 與 unreachable 表示架構層返回，不是可依 C `void`/`noreturn` 語義直接呼叫的普通函式。原 BIN `03c521058280` 與 caller 0x139aa JAL 的離線證據見 `v4160-10408-pure-c/README.md`；unsigned byte 零擴展至 a0，與純 C leaf 的 `int` 回傳模型相符，但實際 gp、RAM 和執行並未證明。`ENTRY` 在 C++ 展開為 `extern "C"`，在 C 為空；新宣告為外部連結、無參數、回傳 int，沒有舊 REGION 屬性。C/C++ 呼叫者如直接使用此函式必須看見相容的 `int f(void)` 原型與 C linkage；保留舊 `void` 原型或假定 noreturn 是不相容的。原 tree 的實際 caller 是 `state_events.c` 內以 relocation 指向 `tsl9_events_external_10408` 的手寫 JAL，`compact-layout.json` 將其別名映射至 leaf；並非透過此宣告進行 C 型別檢查。此宣告位於另一 translation unit，不是對外 header，不能宣稱提供 public prototype 或驗證其他 caller。ABI、symbol、relocation 和 linkage 的實際產物仍需獨立檢查。

既有 build attempt receipt 保存實際 aggregate 命令及 148 inputs、72 aliases、16 undefined；build script 對新增 leaf 施加 `-fno-pic -Oz -mrelax` 的意圖不等於本次逐命令核驗所有實際 flags。既有輸出是標為 NOT-FLASHABLE 的 ET_REL 候選與本地 receipt，不是 source/工具鏈 provenance 或原座標最終 image 證明。完整 flags、其他 leaf、caller relocations、aggregate delta、最終 image 和硬體均未解決。此 audit 即使 declaration 通過仍 `passed: false`、exit 1；不產生或覆寫 run。

```
python -B experiments/v4160-eight-leaf-declaration-delta/test_audit.py
python -O -B experiments/v4160-eight-leaf-declaration-delta/test_audit.py
python -B experiments/v4160-eight-leaf-declaration-delta/audit.py
python -O -B experiments/v4160-eight-leaf-declaration-delta/audit.py
```
