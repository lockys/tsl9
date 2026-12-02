# 10402 formal source：離線 link-proposal

先封存 `snapshot/` 的 formal unit、caller、兩份 manifest、compact layout、既有 witness leaf 和本次 C leaf；`probe.py` 固定每份 SHA-256，並逐 byte 比對真實 ROOT 的五個對應檔案，只在記憶體變換，沒有寫 candidate 或改動 `src`。各輸入先讀一次並保留 immutable bytes，完成檢查後重新讀取以偵測變動；提議新增路徑及其祖先以 lstat 拒絕 symlink/reparse 和既有檔案。ROOT 由腳本位置 resolve，信任該位置及 ROOT 本身；這不是防禦惡意並行修改的原子快照，檢查間或結束後仍有 TOCTOU，讀取期間無並行修改仍是信任假設；hash 不是外部認證。本次符合唯一性和緊鄰檢查：完整 10402 原 block、兩側標記及完整 10408 block 均精確而唯一，且相鄰；完整來源 hash 也固定。caller source 的 10470 relocation anchor 唯一，pinned BIN 的 10470 JAL 確認 rd=ra、target=10402。這不是完整呼叫圖證明。

`receipt-v2-normal.json`、`receipt-v2-O.json` 的 candidate 僅為資料，精確列出兩個定界檔案的 byte offset、移除/新增 hex、大小及 hash：

* `src/native/receive/state_leaf_reads.c` offset 14770：原 187 bytes asm block 替換為 44 bytes `ENTRY int tsl9_state_leaf_entry_10402(void);`；其餘 bytes 保留，15175→15032。
* 新增提議 `src/native/receive/state_leaf_10402.c`，完整 bytes 為 `snapshot/leaf.c`；目前路徑不存在，應再次檢查才可考慮套用。

reference BIN 固定 SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，10402 bytes `03d501058280`，caller `eff03ff9`；startup 186aa bytes `97c1fe1f93816195` 僅供對照。既有隔離實驗 `../v4160-10402-pure-c/` 的 gp `0x20004000`、witness `0x20004050` 與 relax 證據只支持條件式 link-proposal；不是 live gp、地址 provenance、RAM 可用性或完整韌體整合的證明。此處沒有編譯或連結新 candidate，也不執行 target、硬體或 source generator。

尚未解決：`src/source-manifest.json` 的 origin/curated hashes 與 mapping；`src/source-build-manifest.json` 的 unit inventory/hash、flags；generator 與 guard 的來源、授權及變更；witness 定義、placement/relaxation；aggregate/image 和 runtime。未改 manifest 或放寬任何 guard。輸出不是完整變更集，也不能直接套用。

重播（probe 即使定位成功也恆為 `passed: false`、exit 1）：

```sh
python -B experiments/v4160-10402-formal-source-candidate/probe.py
python -O -B experiments/v4160-10402-formal-source-candidate/probe.py
python -B experiments/v4160-10402-formal-source-candidate/test_probe.py
python -O -B experiments/v4160-10402-formal-source-candidate/test_probe.py
```

測試透過私有函式參數注入隔離的暫存 root、snapshot 和 BIN，不修改真實 `src`；逐一測試五個實際檔案變更/刪除、snapshot 不符、BIN caller bit flip、既有檔案及 dangling symlink/祖先 symlink（Windows 權限不足 1314 時跳過 symlink）。normal/-O 均要求精確 diagnostic JSON、無 candidate、exit 1 和 false，正例核對完整 candidate、offset、bytes 和 hash。測試自身成功為 exit 0。此證據不證明候選可編譯、位元組等價或 runtime 行為。
