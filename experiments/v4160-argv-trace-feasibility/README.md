# Windows Python subprocess argv trace 可行性（受控實驗）

**這不是 OS tracing 或 firmware audit，也不能證明任意程序樹的完整性。** 此實驗僅觀察受控 Python 的 `subprocess.Popen`，不涵蓋 native subprocess、直接 OS API 或繞過／移除 hook 的程式；不操作硬體。

## 安全狀態：停用

**目前不可重現並行驗證。** 外部 `verify.py` 對 root 的 `communicate(timeout=120)` 在逾時時沒有安全且有界的整棵程序樹清理；Windows venv 的 launcher PID 可能與實際 Python PID 不同，單殺 Popen PID 不能解決此問題，pipe 也可能保持開啟。尚未實作／驗證 Windows Job Object 隔離、assign race、巢狀 job 及清理，因此 `verify.py` 和 `child.py` 的所有入口均 disabled、fail closed：無論 argv 或環境變數為何，包含 root／middle／leaf、缺參數，以及 import 和 runpy，均在任何 child 邏輯作用前失敗，不寫 ready、不等待，也不啟動子程序。`child.py` 保留的原邏輯目前不可達。不得以名稱匹配或手動殺其他程序作為替代。

解除停用前必須實作可信的整樹隔離和有界等待，並以 venv launcher 與非 launcher 實際強制 timeout 測試、精確 poll 確認所有本次程序退出及不影響外部程序；未通過不得啟用。此版本尚未執行這些整樹測試，也不宣稱 timeout 安全。

## 歷史重現方式（目前會失敗，不會啟動驗證）

原先在 Windows 的 repo 根目錄，以現有 venv 和另一個已安裝的解譯器分別執行 normal、`-O`：

```powershell
python -B experiments/v4160-argv-trace-feasibility/verify.py
python -O -B experiments/v4160-argv-trace-feasibility/verify.py
py -3 -B experiments/v4160-argv-trace-feasibility/verify.py
py -3 -O -B experiments/v4160-argv-trace-feasibility/verify.py
```

停用前的歷史 Windows 執行曾四次成功（不是逾時清理測試）：`python` 為 `C:\Users\locky\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`（3.11.15），`py -3` 為 `C:\Users\locky\AppData\Local\Python\pythoncore-3.14-64\python.exe`（3.14.4）。其他機器上須自行確認 `python` 確為所需 venv，且 `py -3` 指向另一個可用解譯器；不可用時應明示未測。

原設計輸出 JSON 含平台、Python 版本、事件、各層獨立回報和 Popen PID；目前入口立即非零退出，不產生驗證結果。原設計每次使用新的臨時事件目錄，結束後刪除，可將 stdout 導向檔案。原設計以 `PYTHONOPTIMIZE` 將 `-O` 傳給正常繼承的 Python；`-I`/`-E` 會忽略它。驗證使用明確例外而非 assert。

## 停用前的設計與邊界

以下描述原設計及其歷史驗證範圍，不表示目前實驗正在執行，也不代表整樹回收已完成。

原設計的驗證器為每次 root 和每個 leaf 預先產生不同 nonce，透過命令列傳遞；各程序從 stdout 回報自己的實際 PID、argv 或 nonce，父程序另回報該次 Popen PID。驗證器以完整命令列的 nonce 對應 hook 事件和父程序的 invocation，並用實際 PID 核對事件 parent；**不假定 Windows venv launcher 的 Popen PID 等於執行 Python 的 PID**。這是可信受控測試程序之間的關聯協定，不是對抗惡意程序的認證或防竄改機制。

原設計中，24 個 root leaf 由 24 個執行緒同步呼叫 Popen，測試並行建立與獨立事件檔。可信 leaf 以 nonce 在獨立臨時目錄原子寫入含實際 PID 的 ready 標記後等待共同 release；root 收齊全部標記、核對 nonce 和 PID 唯一性並確認所有 Popen 尚未退出，才原子寫入 release。leaf 和 root 部分等待有期限，失敗不 release；原有清理並不保證整樹或有界完成，因此已停用；之後再核對 ready PID 和 leaf 回報。這證明受控 leaf 在該同步點重疊存活，並非 OS 層追蹤或惡意程序證明；Popen PID 可與實際 PID 不同。另有五個 middle，各產生兩個 leaf。所有 34 個 leaf 的預定完整 argv 均與實際收到值逐一比較（含空字串、空白、引號、反斜線、Unicode 和 Windows 特殊字元）；預期可見的 26 個也與 hook argv 精確比較。其餘 8 個應各自無事件。各 middle 建立事件仍可見：正常繼承 middle 有兩個 leaf 事件；分別使用 `-I`、`-E`、只移除 `PYTHONPATH`、只移除 `ARGV_TRACE_DIR` 的 middle 皆無 leaf 事件。最後一種情況 hook 載入但不寫事件。總數固定為 33 事件（24 + 5 + 2 + 一次建立失敗 + 一次 exit 7），任何遺失或額外事件均失敗。每個事件使用獨立 UUID 檔案、獨佔建立，避免多寫者 append 衝突；這不保證持久性或任意負載下不丟失。

原設計的 hook 包裝 `Popen.__init__`，成功記錄 Python 傳入的 args、parent PID、Popen PID、cwd 和 shell；找不到 executable 時記錄失敗並重新拋出。exit 7 是成功建立，不是建立失敗。`args` 並非 OS 原生事件；Windows 命令列轉換及解析只由本例 leaf 的實收 argv 驗證，不代表任意 executable 的解析語義。事件檔可能遭竄改、寫入失敗或因程序中止遺失，記錄本身也可能影響行為；未測 shell、任意 args 類型或真實建置。外部驗證器的 root 建立不在 hook 範圍。
