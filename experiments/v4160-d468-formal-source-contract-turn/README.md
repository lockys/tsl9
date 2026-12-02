# d468 formal source contract：拒絕核准

離線只讀快照；沒有執行目標、模擬器或硬體，也沒有寫入 `src/`、manifest 或 reference。此前 `../v4160-d468-pic-feasibility-turn/` 四種 C/C++ PIC link 在假設的 linker 絕對符號下局部 10 bytes 相符；這不是正式 C 物件或 linker provenance。此處不重跑編譯，不把該數值 witness 當 fallback。

## 正式記錄和提案

固定 `src/native/receive/state_leaf_reads.c` SHA-256 `28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487`。正式 source-manifest 的**實際 record**有 `origin`、`destination`、`replacements`、`origin_sha256`、`sha256`：origin 是 `experiments/tsl9-state-callbacks/src/state_leaf_reads.v1.c`，兩份 bytes 相同，replacements 為空。source-build-manifest 的 `files` record 為 destination/sha256；`native_units` record 的 `curated_unit`、`name`、`profile` 分別是該 source、`state-leaf-reads`、`queue-consumer-a0-a5`。這些是 JSON record 欄位，不是 RAM C struct alias。`compact-layout.json` 的 `candidate_aliases` 中 d468 相關項目只有 `tsl9_events_external_d468` → `tsl9_state_leaf_entry_d468`，是函式連結別名，不是 record struct 或物件 alias。此範圍內未找到對應的純 C RAM 物件宣告／定義或可證實的 record struct aliases；未對全部預處理結果或外部程式庫作封閉世界證明。

`verify.py` 只在記憶體精確替換唯一 d468 原 block 為 `extern volatile uint16_t tsl9_d468_object;` 和 `ENTRY uint16_t tsl9_state_leaf_entry_d468(void) { return tsl9_d468_object; }`；整段以外 bytes 完全相同，無 asm、數值地址或絕對 linker fallback。這是**條件式草案**，其新 symbol 未被正式來源定義；C++ object linkage、visibility、section、編譯器 flags、與先前 witness 是否同型、原座標 link 及 alias 皆未證明。原 `REGION void` 含 noreturn 與 register/asm 表達架構返回；換成一般 C 返回型別會改變 source/ABI 合約，需要所有 C callers 的相容宣告與實際產物驗證。未更新 manifest，因此不是可接受的正式變更。

## 參考及別名邊界

固定 V4.1.60 decoded BIN 長度 76800，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`；假設 VA = file offset + 0x8000。程式按指令欄位解碼 AUIPC 的 rd、LHU/SH 的 opcode、寄存器及 signed immediate：d450 `17f7ff1f035707b1` 讀半字、d45c `17f7ff1f2312f7b0` 寫 a5 低半字、d468 `17f5ff1f035585af8280` 讀半字並返回，三者數值地址同為 `0x2000bf60`。`record_field_transitions.c` d42a 對輸入欄位運算後於 d450 比較，d45c 條件寫入；不證明唯一 writer。這些位址重疊不是 C 型別、有效存取或 object lifetime 證據。

0x13a82 的 JAL ra 實際解碼指向 d468；`state_events.c` 的 relocation 指向上述 candidate alias，後繼 bytes 讀 stack byte、存回傳低 byte、右移回傳值。這只是部分 caller，間接呼叫及外部執行環境未知。reset 0x186aa..0x186f8 完整 bytes 固定，解出 GP `0x20004000`、清零區間 `[0x20004080,0x2000c958)` 包含該半字；僅在 reset 流程執行且記憶體模型成立時為數值觀察，不能證明物理 RAM、啟動完成或後續 live 值。更廣的有限掃描及其排除項參見 `../v4160-d468-witness-provenance-turn/README.md`，不是完整 CFG。

## 驗證及限制

```
python -B experiments/v4160-d468-formal-source-contract-turn/verify.py
python -OB experiments/v4160-d468-formal-source-contract-turn/verify.py
```

兩者 `snapshot_verified: true`、`passed: false`、exit 1 是刻意拒絕 approval。負例從實際快照在記憶體改壞 source anchor、新增 d468 alias、改 reference 位移；分別要求 `source anchor`、`d468 alias set`、`pair address`，並經完整入口要求 reference SHA pin 拒絕。guard 不用 assert，`-O` 有效。輸入讀取前後比對非原子，hash pin 是本地固定值不是可信來源認證；負例有限。尚缺 linker symbol provenance/placement、有效 live RAM 與型別/alias 副作用、完整 caller/control flow、正式 C/C++ build 和最終 image；缺任何一項都不能批准。
