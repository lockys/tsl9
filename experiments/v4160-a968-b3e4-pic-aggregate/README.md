# A968 + B3E4 隔離 aggregate（未完成）

`probe.py` 由 `../v4160-a968-pic-aggregate/probe.py` 複製並修改；僅在新 work 副本精確移除 A968、B3E4 原定義，固定 hash 核驗兩個 leaf 輸入，將 B3E4 leaf 的函式與資料名稱改成專用名稱。兩 leaf 單獨加 `-fpic`；副本內同步 source hash、manifest pin、inventory、object 數及 unresolved inventory，不改原始 workspace。工具鏈和副本 guard 並非外部信任根，假設執行時輸入沒有並行變動。

`run-01/attempt.json`：真實 `--compact-map --source-tx` aggregate 在 C11、C++17 各 142 objects、72 aliases、10 unresolved，返回 0。`run-01/guard-checks.json`：source、兩 leaf、manifest、額外 source 的負例與還原檢查通過。probe 因後續驗證未完成而刻意非零退出；`failure.json` 記錄此事。參考檔 hash/大小驗證後僅快照，aggregate 本身不讀取它。

`python -B experiments/v4160-a968-b3e4-pic-aggregate/audit.py` 唯讀檢查兩語言 unplaced object：B3E4 唯一全域函式定義、hidden undefined state、PCREL HI/LO relocation 與同 leaf section offset 0 的 LO anchor、AUIPC a0 / LBU a0,(a0)，以及 caller offset 4 的 JAL ra 和 alias relocation。另檢查 alias linked relocatable object 中 alias 與 leaf 的 section/value 綁定；這不是最終映像連結證明。依賴 run-01 副本 ELF parser；檢查在正常及 `-O` 模式均有效，未涵蓋所有 relocation、symbol 或 ELF metadata。

`python -B experiments/v4160-a968-b3e4-pic-aggregate/test_audit.py`（亦可加 `-O`）對兩語言以記憶體 mutation 驗證同名錯誤 anchor、指令 opcode/register、JAL relocation/rd、alias section/value/type，並逐一核對精確拒絕原因；不修改 run。

**未完成**：未將 `state_b3e4_byte` strict link 綁定 `0x2000bef4`；未證明 A968/B3E4 的連結原位 bytes、所有 selected bytes 或完整映像。B3E4 單 leaf 的先前證據見 `../v4160-b3e4-pure-c/README.md`，不能替代本 aggregate 的連結證據。aggregate 不是可刷寫映像；未執行韌體或硬體。

重播需 NDK 工具鏈及 pin 的參考 BIN，選擇本目錄下一層不存在的 work：

```
python -B experiments/v4160-a968-b3e4-pic-aggregate/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-a968-b3e4-pic-aggregate/run-NEW
```
