# V4.1.60：0x14a96 局部條件語義

這是 shared-frame continuation 的純 C 模型，非獨立原廠函式、非原位 BIN 等價或可接入的實作。它只計算三個暫存器／PC 的投影；不是整個 dispatcher。既有 1441c、149fc 語義實驗均未涵蓋本片段。`src/native/tx_candidate/full-image-payload.json` 將它列為 opaque，並非已還原 C。

## 靜態來源和邊界

原始 `firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，長 76800 bytes，完整 SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。以已知映射 0x8000 解碼；[0x14a96,0x14a9e) 對應檔案 [0xca96,0xca9e)。驗證器確認 JSON 整個 [0x14056,0x14c8a) 與固定 BIN 完全一致。

離線命令：`C:\Users\locky\Tools\radare2\bin\r2.exe -q -a riscv -b 32 -m 0x8000 -c "pd 6 @ 0x14a96" <BIN>`。逐條原始 bytes：

```
14a96  0507       addi a4,a4,1
14a98  8507       addi a5,a5,1
14a9a  e39ee590   bne a1,a4,143b6
```

在條件性的 RV32 指令語義下，兩個加法模 2^32；第三條比較完整 32-bit 位元模式，不相等跳至 143b6，相等落至 14a9e。靜態相鄰證據：143b6、143ba 各 `lbu`，143be `beq a2,a3,14a96`；143c2 為不相等的落點。143a4..143b4 設置部分寄存器；14a9e 開始 `lui a5,0x40`。本模型在跳轉／落下之前停止，不模擬兩邊的讀取或覆寫。此處只記錄一個直接前驅，沒有證明所有入口或可達性。

輸入 a1/a4/a5 是進入片段時的任意位元模式，**不主張**實際 caller、來源、指標有效性、範圍或 memory 內容；前驅 loads 能成功且比較相等才可沿該已見邊進入。條件排除非同步中斷、異常及觀測中間狀態，保留其他暫存器及記憶體影響未知。模型返回的 PC 是續接位置，非函式返回值。若觀測中間狀態，重排兩條相互獨立的加法可能可區分；單看最終投影不能證明其次序。

## 驗證與限制

`python -B experiments/v4160-opaque-next-semantic/verify.py` 使用現有 host compiler 探測器，在暫存目錄各編譯 C11 與 C++17，分別實際呼叫 1,048,576 次（因 a1 重複，僅 1,048,572 個唯一輸入三元組）：所有 65536 個 `a4=0xffff0000|i`，交叉四種 `a1={a4+1,a4,0,0x7fffffff}`、四種 `a5={0,1,0xffffffff,0x7fffffff}`；加法在 uint32_t 回繞。這是明確有界的 input space，非所有 2^96 狀態的窮舉。每種語言亦編譯四個 mutants，必須正常回傳 1 並輸出 oracle mismatch，編譯失敗或 crash 不算：飽和而非 wrap、顛倒 equality、錯用有號大小比較、把 a5 更新錯置到僅跳轉路徑。後者測的是錯誤條件次序造成的遺失更新，**不是**聲稱純粹重排兩個獨立加法可在此投影下被偵測。原指令 `bne` 本身沒有 signedness；有號 mutant 測的是誤把不等比較換成 signed less-than，不代表原指令是 unsigned ordering。

另外以分開的 translation units 真正編譯、連結並執行 C model + C++ test 與 C++ model + C test；兩者同樣執行上述有限案例。`model.h` 的 `extern "C"` 宣告亦由 C++ model 定義繼承。每個語言的四個 mutant 都必須 exit 1、stdout 為空，stderr 分別精確為 `mismatch 65535 0 0`、`mismatch 0 0 0`、`mismatch 0 2 0`、`mismatch 0 0 0` 加上平台文字換行；任何其他輸出均拒絕。

驗證器只比較 JSON 中唯一指定的 `[0x14056,0x14c8a)` payload range，不檢驗 JSON 的其他 range。`model.c`、`test.c`、共用 `model.h` 先讀取 bytes 並計算 SHA-256，再複製到系統暫存目錄編譯；結束時比較原始 bytes。來源、helper 和 compiler SHA 均為本次觀測身份、不是外部信任錨；helper 的 Python bytes 會直接執行，可能執行任意程式，必須事先信任；既有 `verify_host.py` 以固定 SHA-256 檢查後載入，其 `host_executable(path)` 讀取執行檔 header 並比對 Python 主機架構，且每個正向和 mutant 執行前後都檢查並比較結果。編譯器選擇來自既有 `portable_verify.py`，必須由使用者信任；記錄其版本、路徑、觀測 SHA、完整 argv、stdout/stderr 與 host check。GCC/Clang 使用 C11/C++17、`-Wall -Wextra -Werror` 及 C 專用 `-Wstrict-prototypes`；MSVC 使用 `/W4 /WX`。編譯或連結成功時 stderr 也必須完全為空，任何警告或其他 stderr 均拒絕；編譯失敗（包含不支援必要 flags）即停止，不能當成 mutant 測試通過。結果印到終端，不在 project 寫入 build artifacts；`python -B -O` 行為相同。測試完成訊息與最終狀態分離：即使全部完成，程序仍無條件以 exit 1 fail-closed。可用 `python -B experiments/v4160-opaque-next-semantic/test_verify.py` 測試這些邊界。

這不是沙箱或供應鏈驗證：編譯器及其子程序、環境、系統暫存目錄均須可信；本地 SHA 不證明其可信。檢查與執行間存在 TOCTOU，並行修改後復原亦可能逃過前後比較；須避免其他程序同時修改來源、工具及暫存檔。host header guard 只辨識格式和架構，不能證明執行檔無惡意或安全。沒有保證上述條件時不要執行。

Oracle 是人工從靜態解碼推導的合成測試，非執行原韌體、模擬器或硬體的 differential test；無法證明 BIN 行為、frame 完整性、ABI、caller、記憶體或硬體條件。純 C 取代 opaque 的 blocker 包括原位 codegen／地址及控制流、共用 frame 與其他片段、完整 image layout/link/provider 和未知執行環境；無條件 fail-closed，不產生可部署映像，不修改 src 或既有 run。
