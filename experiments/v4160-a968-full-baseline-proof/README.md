# A968 完整 baseline 調查：fail closed，尚未完成

這不是正式 baseline 證明，也不是 candidate 整合。`investigate.py` 不論 verifier 成功與否皆以非零退出；不能拿它核准衍生 tree 或刷寫。未修改 `src` 或舊實驗，未執行韌體或硬體。

## 實際結果

在系統新建暫存 tree，從既有 `v4160-a968-source-path-integration/tree` 複製四個目錄；不複製現行 dirty/untracked `src`。來源 manifest、正式 verifier、generator、ELF parser、固定 build manifest 的 bytes 與既有固定 hash 相符。原 snapshot 缺少 13 個 generator data spec，因此從當前工作樹逐一讀取、比對 `v4160-a968-data-spec-baseline/local-observed-pins.json` 的既有 pin 後放入副本；固定 build manifest 也從當前工作樹讀取但先比對既有 pin。**這些 spec pin 是本地觀測而非獨立歷史認證**，見該實驗 README。來源記錄中的 origin 是先前重建/實驗來源，不是已經由本步證明的歷史上游原廠來源；信任根並非外部簽章。

normal 與 `-O` 各自實際運行未修改的 generator：173 records、125 code units、13 data units，輸出逐 byte 等於既有固定 manifest。各自實際運行未修改正式 verifier：500 個 origin/curated × C/C++ 編譯 job、250 組比較並通過其 audit，包含 functions、allocated sections/flags、relocations、unresolved 等；見 `normal.log`、`optimized.log`。本次只編譯與靜態檢查物件，不執行目標。原 verifier 比較的是選定 facts：function bytes 的 hash、名稱、binding、size，allocated section 資訊，以及 relocation 的 owner、offset、type、addend 和 target name 等；並未全面比較 symbol visibility、defining section 等 ELF 身分，並非完整 ELF 或 linked identity 證明，也不證明 linked firmware 或實機行為。暫存 tree（含 verifier receipt）隨程序刪除；log 內的 receipt 路徑不是持久憑證。receipt 只是可自述的本地紀錄，並非外部 compile 證據；此實驗基線僅限 full fresh，不接受 receipt replay 作基線證明。

## 尚缺，故拒絕成功

- 固定的 13 個完整 spec 只有當時本地觀測，未找到獨立歷史完整 bytes 認證；generator 輸出一致不能反推其他 spec 欄位已獨立核准。
- 尚未 pin 每個實際可能使用的 script/data、編譯器和 resource tree；目前只驗上述固定項及 verifier 本身涵蓋的 sources/includes，未排除並行修改。Python、OS 和本調查腳本亦未獨立認證。
- receipt 未獨立 pin、保存及做篡改/replay 測試；derived tree 冒充 baseline 的拒絕尚未實作。ordinary manifest pin、origin、curated、額外 C 檔已有下述指定錯因負例，但尚非全部要求。不可自行更新 pin 或放寬 guard 以補齊。

負例測試只複製到新建且由測試持有的暫存 root；複製前逐層以 `lstat` 檢查來源及目的地的現存 ancestors，拒絕 symlink、Windows reparse point 與特殊檔，目的地本身已存在時一律拒絕。缺失的中間目錄逐一建立並重新檢查，複製後也再次檢查。這些檢查不是原子操作，只信任沒有並行修改的環境，無法防止 TOCTOU，並非 OS 沙盒。此限制同樣適用調查腳本；其 snapshot 檢查並非完整 reparse 防護。真 symlink 測試僅在平台不支援或指定權限錯誤（Windows 5、1314；POSIX EPERM、EACCES、ENOSYS、ENOTSUP／EOPNOTSUPP）時跳過，其他 OSError 會拋出；mock reparse 與目的地 link 案例不依賴建立真連結。mock tree 內部檔案 reparse 負例固定檢查完整錯誤並確認 copytree、copy2、read 與 open 均未呼叫；目的地 ancestor 與既存葉節點則分別檢查精確 ValueError 或 FileExistsError。

## 重播

```powershell
python -B experiments/v4160-a968-full-baseline-proof/investigate.py 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -O -B experiments/v4160-a968-full-baseline-proof/investigate.py 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
python -B experiments/v4160-a968-full-baseline-proof/test_investigation.py
python -O -B experiments/v4160-a968-full-baseline-proof/test_investigation.py
```

前兩條預期 exit 1，包含成功 audit 後的明確 `FAIL CLOSED`；後兩條預期通過。負例在獨立 tree 實際呼叫原 verifier：origin、curated 各自 `Source hash`；額外 C 檔 `Complete curated C/C++ inventory`。另在完全隔離的臨時 ROOT 實際修改 source manifest、verifier、build manifest、generator、ELF parser、spec pin 檔及每個 spec，再呼叫複製的 investigate 入口，確認各自固定 pin mismatch。這些不是 receipt 或 derived tree 冒充負例；目前兩者均未驗證，不能聲稱有 guard 拒絕。要完成任務，須先取得可追溯的獨立 spec/完整依賴信任根，設計及驗證不可冒充 baseline 的 receipt 和負例，再從全新 tree 重跑。
