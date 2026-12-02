# Tool index 提案（turn 52，未套用）

本目錄僅為審查草案；沒有修改全域檔案、執行 refresh、compiler、linker 或能力／服務偵測，也沒有宣稱補丁適用或重新索引成功。未更動既有 receipts、src 或舊實驗。

## 來源與擬議修改

補丁以 `C:\Users\locky\.agents\reverse-skill` 為根目錄；兩個目標是：

1. `skills\scripts\lib\ToolDiscovery.ps1`：`Get-ReverseToolCatalog` 的 `rax2` 與 `python` 之間新增 `clang`、`ld.lld`；只用以下兩個明確路徑，不提供 command/PATH fallback：
   - `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe`
   - `C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\ld.lld.exe`
2. 同檔 `Resolve-ReverseToolSpec` 的 path 分支：這兩個名稱不呼叫 `Add-ReverseProcessPath`，避免 NDK 目錄影響後續其他工具的 PATH 查找。`Get-ReverseToolReport` 新增兩個 switch，分別跳過版本執行及 capability state。
3. `skills\scripts\refresh-tool-index.ps1`（canonical，而非其他副本）：傳遞兩個 switch；跳過 capability loop，Markdown 與 JSON 標記 `capabilities_skipped`、`versions_skipped`。跳過能力探測時 report 的 Ready、註冊、服務、HTTP 均為 null，並標記 `CapabilityProbed`；JSON 每個 tool 投影 `ready`、`service_online`、`mcp_registered`、`capability_probed`，保留 null 而不強制轉成布林值；靜態 bootstrap metadata 仍從定義讀取。只有跳過版本時版本才為 null。未帶 switch 時保留既有探測行為。
4. `-NoVersion` 必須明確指定兩個不同、尚不存在且非預設的輸出檔，父目錄必須存在；只接受 Windows 完整限定的磁碟絕對路徑或一般 UNC 路徑，拒絕相對、磁碟相對、根相對、PowerShell provider／裝置路徑及部分 UNC 名稱，以免 .NET 與 PowerShell 目前目錄不同造成路徑漂移。這是強化防護而非原子寫入或隔離保證；不可在不受信任或有並行寫入者的目錄執行。

路徑依據為 repository `experiments/callback-901a-original-link/check.py` 及 `experiments/v4160-six-leaf-link-real/result.json` 的歷史記錄；此輪沒有檢查檔案存在、二進位身分、版本或功能。提案要求兩個候選為 `Leaf`；這僅確認檔案存在，不驗證身份、信任或可執行性。既有 schema 的 available 和 is_executable 只是解析器的候選標記，不能作為可信或實際可執行的證據。

## 審查及 hash

此輪以文字人工核對 PowerShell 分支與 unified diff 結構；未執行解析器、patch 檢查或任何新工具，因此語法、hunk 適用性、BOM/換行相容性都仍待確認。受「不要執行其他工具」限制，**本輪未實際計算 hash**；以下是使用者另行允許後在 PowerShell 中以內建 cmdlet 計算本機 SHA-256 的方法，不執行被雜湊的程式：

```powershell
$root = 'C:\Users\locky\.agents\reverse-skill'
$proposal = '<repository絕對路徑>\experiments\v4160-tool-index-proposal-turn52\proposal.patch'
$targets = @("$root\skills\scripts\lib\ToolDiscovery.ps1", "$root\skills\scripts\refresh-tool-index.ps1")
Get-FileHash -Algorithm SHA256 -LiteralPath ($targets + @($proposal)) | Format-Table Path, Hash
```

記錄已審查的 patch 與兩個目標三個 hash。使用受控快照（限制其他寫入者、保留已審查 bytes），就在實際套用前重新計算 patch 和兩個目標的 hash，逐一對照已審查值；任何不符即停止並重新審查，不可只驗證備份或 check 時的 hash。hash 比較和受控快照仍不能消除檢查與讀取／寫入之間的 TOCTOU 競態。也應審查 `Get-ReverseToolReport` 的其他呼叫者，以及 JSON 消費者是否接受新增欄位。兩個 switch 各自獨立：只用 `-NoVersion` 仍會做服務偵測；只用 `-NoCapabilityProbes` 仍可能執行版本工具。必須兩者同時使用，才依提案跳過版本工具執行及 capability／服務探測；此時仍會做檔案存在檢查、`Get-Command` 查找及既有的其他路徑 PATH 調整，但依文字控制流程不會呼叫版本工具或 capability／服務探測。

## 未來 apply（須先另行批准）

以下是操作計畫，不是已執行的結果。先確認 patch 程式及其路徑符合當時的工具政策；下例 `git` 只是示意，必須自行確認來源，不能因示例而假設已索引或可用。

1. 在 `$root` 外建立專用備份目錄，以保留原始 bytes 的方式複製上述兩個目標；記錄備份與原檔 SHA-256，並驗證一致。也備份現有 `skills\tool-index.md`、`skills\tool-index.json`，若之後可能 refresh；先記錄哪些原本不存在。
2. 閱讀完整 `proposal.patch` 和當前目標上下文，確認 BOM、編碼、行尾及路徑；確認 hash 自審查以來未變。使用已確認的 patch 工具從 `$root` 執行僅檢查模式，例如 `git apply --check <proposal絕對路徑>`；若失敗，停止，勿強制套用。
3. 另獲批准後，在受控快照中、實際套用前再次核對已審查 patch 和兩個目標的 hash，然後才以相同工具及根目錄套用，隨即逐行比對兩檔與備份，確認只包含提案內容。任何不符停止並依下方回復。
4. 若之後另獲批准測試，先以 PowerShell parser 僅解析兩檔而不執行，再考慮使用兩個 switch 及指定的**新暫存輸出路徑**執行 refresh，檢查 Markdown skipped、JSON flags、nullable report、靜態 metadata、Leaf 與拒絕預設／既有輸出路徑，並以適當觀測手段確認沒有服務連線或工具執行。這個測試仍會執行 refresh 腳本及本機查找，並不屬於本次授權；不要預設它安全或成功。不要直接覆蓋 canonical index。

## 回復（須先確認目前狀態）

如果已套用，先比對目前檔案與套用後預期內容並保留其副本；若其間有其他人的修改，勿直接覆蓋，先人工合併。確認可以回復後，以先前驗證過 hash 的原始備份逐檔複製回兩個目標，再重新計算 SHA-256 與備份比較。如果另行 refresh 過 canonical index，也按其原始存在狀態與備份回復；對原先不存在的檔案只在確認沒有後續資料後才移除。若未套用，不需要回復全域檔案。
