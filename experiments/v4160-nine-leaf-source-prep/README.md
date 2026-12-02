# Nine-leaf bounded candidate transformation check

僅離線、記憶體內 source 檢查；**passed:false、exit 1**。沒有輸出 tree、build、編譯、韌體或硬體執行；tree/build 尚不可用，也沒有批准八 leaf tree。

從既有固定 SHA 的七 leaf inventory 取 source entry，核對七 leaf 完整 source SHA，再依 `v4160-eight-leaf-tree-declaration-proof/audit.py` 的精確 10408 原 block → declaration 規則，在記憶體導出八 leaf source；不讀取或信任八 leaf tree inventory。導出 source 的 SHA `77de179c174f9bc97ab28bacb93ebc6d31040c00e8140d8d37a5d50188b918f5` 是**本地觀測 pin，非外部核准**。這裡只使用 reviewed 八變更模型的 source 部分，沒有重新驗證完整 tree 差異或 build policy。

確認 10402 唯一原始 asm block 緊鄰原有 10408 declaration，並驗完整 source SHA；只將前者替換為 entry declaration，其他 bytes 原樣不變。新增的候選 leaf 只存在程式記憶體，採 C++ extern C、hidden volatile unsigned short 與 16-bit 靜態斷言，且核驗既有 `v4160-10402-pure-c/leaf.c` pin；包裝並非該檔的逐 byte 副本，也未在這裡編譯。reference 全檔 SHA/長度、10402 六 bytes 與 10470 JAL bytes、rd 和目標均重新驗證。這不證明實際編譯產物、witness/gp 配置、執行行為或整圖。

測試對真實導出 source bytes 做缺 block、重複、七 leaf 錯 base、10408 污染、鄰接污染、其他變更，以及 candidate 額外變更、leaf signed/wrong width 和 reference 改動；檢查精確錯因。測試只使用記憶體資料與臨時空目錄，不修改原始 src 或舊 run。Python、檔案系統、讀取期間無並行修改仍是信任假設。

```
python -B experiments/v4160-nine-leaf-source-prep/test_probe.py
python -O -B experiments/v4160-nine-leaf-source-prep/test_probe.py
python -B experiments/v4160-nine-leaf-source-prep/probe.py --out experiments/v4160-nine-leaf-source-prep/NEW-RUN
python -O -B experiments/v4160-nine-leaf-source-prep/probe.py --out experiments/v4160-nine-leaf-source-prep/NEW-RUN-O
```

有效的新建 direct-child `--out`：probe 僅在該目錄寫入 `failure.json`，同時將相同 JSON 印到 stdout，exit 1；`bounded_candidate_transformation_check:true` 不是 tree 或 build 通過。既有路徑（含 symlink）與非 direct-child 路徑會拒絕，不寫入該路徑。路徑驗證或目錄／報告寫入的 I/O 錯誤會在 stderr 輸出機器可讀 JSON（`passed:false`、`reason`、`optimize`），exit 1；不保證有 `failure.json`，寫入失敗可能留下新目錄或不完整檔案。這不是所有失敗皆有 receipt 的保證：argparse 參數錯誤按慣例輸出 usage 到 stderr 並 exit 2，而非 JSON。測試的子程序繼承父程序的最佳化等級並使用 `-B`。
