# A968 extern 與 witness 離線續試

**完整 original-TX builder 未完成；沒有執行韌體、模擬器或硬體。** 此目錄與既有實驗分開，未改原 `src`、manifest 或其他既有工作區檔案。

## run-01 實測

- 參考映像大小與 SHA-256 檢查通過，建立隔離快照；來源複製及更新後的 manifest guard 通過，source、manifest、額外 source inventory 三項 mutation 均被各自的 guard 拒絕，還原後 guard 通過；詳見 `run-01/guard-checks.json`。這些 guard 不認證工具鏈或所有腳本。
- 僅在生成樹中，以 C/C++ 都是外部宣告的 `extern volatile unsigned char state_byte` 取代 A968，C++ 使用 C linkage；精確在 aggregate expected 集合增加 `state_byte`，compact layout witness 表增加 `state_byte: 0x2000bed1`。原有集合等值守衛沒有移除或放寬。
- full original-TX builder 的 TX proof 完成並進入 baseline。C 和 C++ aggregate 均完成：原本 unresolved 清單等值守衛與 alias 解析守衛通過。接下來 **Selected prelink source bytes differ**，仍由既有 SHA 守衛拒絕；因此 compact strict link 與其 witness 尚未在完整 builder 路徑實測。完整呼叫與錯誤見 `run-01/attempt.json`。
- 另用 `check-witness.py` 對兩個 aggregate 做靜態檢查及獨立 GC link：兩語言的 `state_byte` 均是 undefined 且各有兩個 relocation；以絕對 witness 連結後，檢查 ELF 絕對符號值和 LUI/unsigned-byte-load 實際編碼出的位址均為 `0x2000bed1`。LUI 的 rd 必須非 x0，且 LBU 的 rs1 必須等於該 rd。改成 `0x2000bed2` 的符號負例由絕對符號檢查拒絕；保持正確符號，分別在記憶體中變異 LBU base register 與立即數，均由編碼位址檢查以預期錯誤拒絕。這些變異只測指定指令，並非完整指令流或執行語義的驗證。結果在 `run-01/witness-checks.json`。這是獨立 leaf 證據，不代表完整 builder 已經連結或 bytes 相同。

## 下一障礙與未完成

prelink digest 變化是預期中的候選差異，但尚未證明只有 A968 合理改變；不可直接更新 pin 或跳過守衛。須逐 section 對照舊新 prelink、驗證 leaf PIC 和原始 bytes，再在有證據下同步隔離 mapping 及 pin，並實測 strict undefined 清單、完整連結時的絕對符號與編碼以及錯誤位址 mutation。之後仍需通過 linked bytes、coverage、conditional link、完整 image 與 mutation 守衛；opaque spans、RAM ownership、語義及硬體驗證均未解決。獨立 leaf 所用 absolute LUI 方案未證明等同既有 PIC 需求。

## 重播

從 repo 根目錄選擇此實驗下不存在的 `run-N`，執行：

```powershell
python -B experiments/v4160-a968-extern-witness/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-extern-witness/run-N
python -B experiments/v4160-a968-extern-witness/check-witness.py experiments/v4160-a968-extern-witness/run-N 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
```

第一條目前預期非零退出，第二條依賴其已產生的 aggregate。快照只複製指定的 src、scripts、TX 實驗，未遞迴複製 work。
