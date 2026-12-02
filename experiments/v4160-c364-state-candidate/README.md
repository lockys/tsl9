# V4.1.60 C364：隔離的 C11 entry-to-epilogue 候選

僅依 `../v4160-bf13-c364-clear-evidence/` 已驗窗口建一個 **host address-space / callback 模型**，不接入產品、不修改 BIN、不執行 target。這不是原生函數、原 ABI、機器碼或硬體行為的等價證明。`0xc3ac` 及以後的相鄰片段不在候選控制流內；重用的證據仍驗完整 `[0xc364,0xc3d4)` 窗口。

## 模型契約

`c364_candidate(bus, entry_value)` 的 bus 各 callback 在使用時必須有效；每次 `read8` 都獨立呼叫、取得當次 unsigned byte，不快照也不快取。先讀固定 BF10，非零時 call EF76、a0=0；再用 **當時 s0** 加 22 讀，非零時 call BD6E、a0=0；再用當時 s0 加 23 讀，非零時向**固定 BF13** 寫 byte 0。所有位址用 `uint32_t` 模 2³² 計算，初始 s0=0x2000befc。傳入非零 `entry_value` 不影響 call 的 a0；沒有主張原 return value。

call 接受可修改的 `s0` 指標，兩個 call 各可改變它與任意 bus 記憶體，無須假設 callee 保存 s0；只在 call 執行且正常返回時才繼續。讀與寫也可在 bus 實作中有副作用、映射/alias 或間接改值；例如 s0 改變後，最後讀取地址與固定清零地址不同。bus 可以用同步事件排程模擬 IRQ/並發在各訪問間介入；模型不保證能涵蓋指令間每個中斷點。測試用 volatile byte 做 fresh read，但 `volatile` **不是同步或 atomic**：真正 C 執行緒並發須由 bus 提供適當同步，不能有 C data race。多個位址的底層 alias 由 bus 映射決定，而不是由 candidate 假定不存在。

這裡不實現 CPU fault、輪詢、IRQ、stack/ra、實際暫存器或 native ABI。只有 bus 提供正常返回的訪問/呼叫且其後控制流仍可繼續時，才會到達候選末尾；阻塞或不返回不會自動轉成成功。測試用 `longjmp` 模擬兩個 call 不返回以驗證後續事件不發生，不聲稱可重現所有 fault、poll 或被破壞的 stack/返回地址。呼叫與 memory callback 的其他副作用並非被證明不存在；原始 epilogue 恢復與返回目的地只由靜態證據描述，不由這個 C 模型執行。

## 重播與驗證

Windows x64：開啟 MSVC x64 Developer Command Prompt，確保既有 `cl`、Windows SDK 和 Python 3 可用，設 `C364_CLANG` 為可用 clang.exe 完整路徑（需支援 Windows MSVC target）；`C364_CL` 可選擇覆蓋 cl。從 repository root：

```bat
set "C364_CLANG=C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe"
python -B experiments\v4160-c364-state-candidate\test.py
python -B -O experiments\v4160-c364-state-candidate\test.py
python -B experiments\v4160-c364-state-candidate\test_integrity.py
python -B -O experiments\v4160-c364-state-candidate\test_integrity.py
```

runner 分別 pin `evidence.py` SHA-256 `470757c5975065a6dfd8037516ad23ef48ef53d639c39ecdb0bf983f3343ce50` 和 `test_evidence.py` SHA-256 `062d8152c08b198cf6b33d558db21a52c991a1311fec6eabf4cce061df892cda`，對各檔只讀一次，直接 compile 經核驗 bytes。證據測試原 loader 的 evidence 讀取在載入期間被限定為已驗 bytes，module factory 返回先前已驗並執行 `run()` 的同一 module（loader 會在此 module 重新執行相同 bytes）；不信任現有 `sys.modules` 或 pyc。獨立以 profile 追蹤 8 個指定函數的實際 call/return，各 ID 必須依序恰好一次，而非依賴測試自身的計數或輸出。重用完整 BIN 長度/SHA、窗口 bytes、36 指令與 PC-relative 目標驗證。`test_integrity.py` 從 source bytes 編譯載入 runner，實際變異測試來源並以變異後 hash 為控制，驗證空 suite、漏呼叫及重複呼叫皆被拒絕；另測 hash 變更、第二次讀取劫持、假呼叫、`sys.modules` 污染，以及 runner loader 和 evidence loader 各自的真正 stale timestamp pyc 對照（包含 Python `-O`）。這些是受控本機測試，非惡意 Python 執行環境的安全沙盒。判斷不依賴 Python `assert`；輸出及暫存 object/exe 放系統臨時目錄並自動移除。

對 C 候選和 harness：clang 18 MSVC target 的 C11 syntax check、MSVC `/std:c11 /Zs /W4 /WX`；兩者均產生 host object/exe 並執行（clang object 用 MSVC linker）。每種 compiler 同時跑一般與 `/DNDEBUG`（clang 對應 `-DNDEBUG`）；未指定 C 最佳化選項，Python `-O` 也不代表 C 最佳化。各模式另編譯三個刻意錯誤負測：`C364_INTENTIONAL_BUG` 把 store 寫到 s0+23；`C364_INTENTIONAL_STORE_ON_ZERO` 在重定向後讀值為零時仍 store；`C364_INTENTIONAL_SKIP_REDIRECT_STORE` 在重定向後讀值非零時不 store。各自必須成功編譯並在指定的不一致讀值事件比較失敗，否則 runner 失敗；它們不是正常候選。

事件日誌逐條核對類型、地址和 byte/a0，並使用不受 NDEBUG 影響的 `CHECK`：8 種旗標組合、非零 entry、兩個 call 重定向 s0、首次 call 改變兩次後續讀取、兩個 call 各改 BF13、直接 alias、固定 store 不同於讀地址、重定向讀值為零而固定 BF13 非零時不 store、重定向讀值非零而固定 BF13 為零時仍 store、callback 清零使 store 被阻止、間接讀取副作用，以及兩個不返回路徑。這些是有限 host 例子；不能由控制流或事件測試推導原 target、ABI、callee 行為或全部並發情境。
