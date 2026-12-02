# match projection：有值的有序觀測

`test_match_projection_access_values.py` 不修改既有投影或測試。它把實際編譯執行的 `match_projection.c` 的 callbacks 與 Python 有限原指令模型，轉成同一列序列比較：

- `step(pc)`；接著是該步的 `attempt(pc, read/write, address, width, value)`，讀取嘗試值為 `None`，寫入嘗試值是 callback 接收到的值。成功才有 `success(pc, kind, value)`；失敗則為 `fault`，不聲稱有成功讀值或提交寫入。
- `provider-in(target, registers, RAM)` 與 `provider-out(next_pc, returned, registers, RAM)` 放在同一序列，故能檢查其相對於 step/access 的順序。結尾包含 status、PC、32 registers 和完整 synthetic RAM 快照。
- RAM 是位址到 byte 的映射，讀寫採小端且寫入原子；每次 fault 按 byte 位址拒絕。如果 alias 使拒絕命中更早的存取，只證明實際較早 fault，不宣稱覆蓋較晚指令。

覆蓋 zero/nonzero payload、zero 分支 stack/slot 真正位址重疊、nonzero provider 修改 live registers 與共享 RAM、正常返回／不返回／錯誤返回，以及 baseline 每個 access 的每個 byte 之拒絕與此前成功事件。provider 後使用新的 stack、slot、global base，並將接續讀取的 byte 改成 `0x91`。四種 host 編譯為 C11 / C++17 × /Od /O2（非 Windows 為 -O0 / -O2）。在同一 oracle 下真編譯三個 mutants：寫入值由 0 改 1；額外先寫 1 再以原寫入恢復為 0；將 call-site step 移到 provider 之後。前兩者明確斷言首次差異是 `0x90fe` 的寫入 attempt 值 0／1，並檢查緊接的 success 值；第二者還斷言完整最終狀態相同，故不能靠終態 RAM 察覺。該 mutant 多出一次 callback 和 step，並非聲稱只靠值即可區分所有可能的相同終態變化。

另有一個手寫 nonzero case：直接列出所有 step、讀寫值、provider 次序、進出快照及完整終態，分別比較 Python reference 和四個真編譯版本，不由 decoder 產生預期。此單例縮小但不消除共同 decoder 或手寫預期錯誤的盲點；其 provider 和 RAM 仍是合成的。

原 BIN 的長度、SHA-256 與被使用的指令 bytes 由既有 `code_from_bin` 驗證；未執行原 BIN 或連設備。Python reference 借用既有 `python_expected`、prefix/call/tail decoder 與合成 RAM/provider，並由其分離的 trace/access 依 PC 重建序列及讀值；因此這不是獨立 decoder、獨立 CPU emulator，也不是硬體/真實 provider 的動態 trace。provider 本身是兩側同樣的測試假設，不能證明真實 provider 行為或其內部存取。step callback 只有 PC，無法觀察每個 step 即時寄存器；快照僅在 provider 邊界與結束。讀取 callback 初始輸入值不是有意義的記憶體值，故記為 `None`。不推論中斷、MMIO、非原子存取、未建模指令或其他 BIN 路徑。

在此目錄執行：

```text
python -m unittest test_match_projection_access_values
python -O -m unittest test_match_projection_access_values
```

測試使用 `unittest` 檢查而非 Python `assert`，所以 `-O` 不移除比較。編譯產物放在臨時目錄並清理；不寫原 BIN、正式 source 或既有檔。
