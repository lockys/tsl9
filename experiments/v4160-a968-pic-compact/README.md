# A968 PIC compact 前置審計診斷（未完成）

此實驗停在必須先通過的完整審計之前；**沒有同步 digest、引入 witness、重建 compact 或執行 strict/witness link**。也未執行韌體、模擬器或硬體，沒有產生完整映像。未修改 `src` 或其他實驗。

從 repo 根目錄重播：

```powershell
python -B experiments/v4160-a968-pic-compact/diagnose.py
python -B experiments/v4160-a968-pic-compact/diagnose.py --self-test
```

診斷預期退出碼 1，表示前置審計尚未通過，不是測試成功；輸入、解析或依賴錯誤輸出結構化 JSON 並退出 2。自動測試成功退出 0，涵蓋正常物件、僅取前 50 bytes 的截斷、各種重名、特殊索引、分別修改 audit/parser 並驗證在任何 exec 前因各自 pin 不符而拒絕，以及已解析輸入變更；此測試不代表其他截斷位置或其他依賴均已驗證。自測會使用系統暫存目錄寫入測試檔，結束時自動清理，並非完全不寫入。命令不覆寫既有 `diagnosis.json`；該檔是舊版實測輸出，不代表新版結果。舊版曾執行 `metadata()`，新版不執行它，因其依賴尚未認證。基線物件 SHA-256 對照既有固定 pin；aggregate 摘要依解析器實際讀取的 raw 計算，僅供記錄，不是信任根。

繼承的 alloc audit relocation 對照也使用帶標籤的 section identity，區分一般名為 `UND` 的 section 與 SHN_UNDEF；自測以記憶體負例確認該變更被檢出。符號多重集合診斷以唯一 section 名稱正規化一般索引，特別區分 UND、ABS、COMMON；XINDEX、其他保留索引及所有重名 section 均拒絕，保留 name/value/size/info/other 及重複數量；兩個模式各有 45 種 removed 和 50 種 added 符號條目，包含編譯器局部 mapping symbols 重編號。完整清單見 JSON；這些差異尚未逐一歸因，也不能直接當作允許差異。既有 audit 沒有比較全部 ELF headers、非 alloc section、所有 section metadata 及全部 relocation；本診斷也尚未完成這些檢查。不可據此宣稱「沒有未預期差異」，故明確 fail closed，既有 guards 均未繞過。

下一步需逐項審核符號變化並以可驗證的正規化規則覆蓋全部 ELF metadata、sections 與 relocations（包括非 alloc 和空 section），建立精確且受測的允許差異，再於隔離副本同步 prelink digest 與 `state_byte` witness；之後才可驗證兩語言 strict/witness link、缺 witness、錯址和其他區段篡改，以及全部 linked selected bytes 和 0xa968 的 14 bytes。

載入前以標準庫 SHA-256 同時驗證 audit.py 與副本 elf32.py 的固定本地 pin，且僅執行已驗證的 bytes；這些 pin 只偵測本地變更，並非外部信任或來源認證。metadata guard 不再執行，其他工具與腳本未認證。物件 digest 取自已解析的 raw，但不提供整批輸入的原子快照；仍假設執行期間沒有並行修改。結果不證明執行語義或可刷寫性。

## 唯讀符號分析

從 repo 根目錄執行 `python -B experiments/v4160-a968-pic-compact/symbol_analysis.py`；完整 JSON 輸出至 stdout，腳本不寫檔。若需保存，請自行導向**全新**檔案，勿覆蓋既有資料。腳本檢查兩個物件 SHA-256 與診斷記錄，並重算多重集合差異；不符時退出非零。每個條目含物件、section、原始屬性、解碼的 binding/type/visibility、配對及直接 relocation。聚合物件中的輸入 constituent object 不能從符號表確定，明確標為未知。

僅在真實同名 section、其他屬性與數量皆相同且唯一配對時，將 local STT_NOTYPE mapping 符號歸類為後綴變動；ABS 與無唯一配對者不強行歸因。`state_byte`、PIC anchor 與檔案符號分開標記；anchor 也列出兩側 relocation 上下文。這些是符號表觀察，不證明 sections、連結結果或執行語義等價，也不是允許清單或完整審計。
