# 四 leaf 隔離 aggregate（部分完成）

本實驗複製 `../v4160-a968-b3e4-pic-aggregate/probe.py`；只在新 work 複本更動來源及 guard 設定。保留原 A968/B3E4 hash、source marker、manifest 和 inventory 檢查。固定 SHA-256 驗證 `../v4160-b3ee-b3f8-pure-c/leaf.c`，以逐項唯一匹配刪去另一個 declaration/definition 並改名，拆為兩個獨立 PIC translation unit；保留 `extern volatile uint16_t`、hidden 和 C ABI。從副本 `state_leaf_reads.c` 以唯一 marker 刪除 B3EE/B3F8 asm 定義。只在副本更新 manifest、source hash、native unit/inventory 數、object 數與 undefined exact set。

## 實測

`run-01/attempt.json`：真實 C11/C++17 `--compact-map --source-tx` aggregate 均成功，各 144 objects、72 aliases、12 unresolved。`guard-checks.json`：source、四 leaf、manifest、額外 source 及還原檢查均通過。參考 BIN 經 size/hash 驗證後快照，aggregate 並不讀取它。probe 在 aggregate 成功後仍刻意以非零退出，`failure.json` 記錄尚未實作的完整驗證；不能將 probe 退出視為全項通過。

`python -B audit.py`（亦以 `-OB` 實測）讀取本次兩語言 unplaced 與 alias-linked objects。沿用既有 B3E4 audit，另外核對 A968、B3EE、B3F8 symbol、section、hidden undefined witness、精確 HI/LO reloc 與 anchor、AUIPC/load opcode/register、所有指定 caller JAL ra relocation，及 B3EE/B3F8 linked alias 位置和型別。B3EE caller 是 `.text.tsl9_events_139ea+0`，B3F8 是 `.text.tsl9_events_139fe+4`。`test_audit.py` 在兩種 Python 模式實測四個 B3EE/B3F8 relocation 記憶體 mutation 均被精確拒絕。audit 使用本 run 的 ELF parser 和既有實驗的 audit 模組；並非完整 ELF 格式或全部指令審計。

## 限制及重播

尚未將四個 witness 在本 aggregate strict link 至原始地址，亦未比較本次 aggregate 全部 pinned selected bytes；不能用單 leaf 過往結果代替。未建立完整映像、未執行韌體或硬體。工具及副本 guard 不是外部信任根，假設無並行輸入變動。實驗輸出不可刷寫。

從 repo 根目錄選擇本目錄下一層不存在的 work：

```
python -B experiments/v4160-four-leaf-pic-aggregate/probe.py --tool-dir 'C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin' --reference firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin --work experiments/v4160-four-leaf-pic-aggregate/run-NEW
python -B experiments/v4160-four-leaf-pic-aggregate/audit.py
python -B experiments/v4160-four-leaf-pic-aggregate/test_audit.py
```

audit 目前固定讀取 `run-01`，不是自動讀取重播 work。
