# 選定 outer → leaf 的離線組合

原 BIN：`firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin`，76800 bytes，SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。每次組合都檢查完整 hash，另固定三個下游指令窗口；hash 不證來源或載入位置。假設 RV32 little-endian、壓縮指令、BIN offset 0 對應 PC 0x8000，無非同步變更、例外或其他 agent 寫入。

## 可檢查的邊界

* 從假設入口 0x14d2e 執行既有 outer 模型：mode 3、輸入半字 540，經 0x14d34、0x829e 和表項 0x1a6c4 到 0x153da，再到 0x10944。其他邊緣不支援並中止。
* 新增的固定原位窗口 0x10944..0x10959：保存 frame、指標傳給 a1 和 s0，AUIPC/ADDI 產生 0x105c4，JAL 到 0x1083c，連結 0x1095a。其 32-bit 指令按固定原始 bytes 實施明列效果，非通用解碼器。
* 同一份 registers 和 byte RAM 繼續經既有 caller 解碼 0x1083c..0x10846：callback a0 為相同輸入指標，ra 為 0x10848。leaf 執行原 BIN 12 bytes，檢查只讀取 input+3、返回 sentinel，且除 a0 外無暫存器修改，再只轉移 a0 結果、保留實際 caller ra；執行 0x10848 和 0x1084a 後在 0x1084c 或 0x10866 停止。leaf 模型以獨立合成暫存器和 sentinel 執行，因此這是檢查過的語義組合，**不是全程單一 CPU 執行**。

合成記憶體需包含四個輸入 bytes、兩個完整 16-byte stack frame 及 mode byte；sp 對齊、不下溢，input+3 不回繞。為避免未建模 alias 影響，輸入四 bytes 不可與這兩個 frame 任何 byte 重疊；即使某些 alias 可能安全也一律拒絕。既有 outer 模型拒絕 RAM shadow ROM、未映射和未對齊存取；這不定義真實晶片 RAM 範圍。失敗以例外中止，不能跨越未支持的邊緣；執行期間已寫入的 RAM 不會回滾，例外發生後呼叫者的 RAM 可能已改變。範例 sp=0x4000、input=0x5000、mode 位址=0x2000bfb5；並非觀測到的設備狀態。

## 限制與缺口

選定入口、mode、指標及記憶體皆合成；未證真實可達性、完整 ABI、外部事件或實體裝置行為。branch 之後、0x1095a 之後及其他 caller 不在範圍。結果不是外部程式/C 實作的獨立比對。既有 `outer_input_probe`、`caller_abi_probe` 和 `test_leaf_semantics` 的手寫解碼、記憶體與指令語義可能有共享缺陷；固定 bytes/hash 只能防變造，不能證解碼正確。尤其 leaf 使用 sentinel 而非真實 ra，依靠已檢查 leaf 非 a0 暫存器不變及 C.JR 語義來組合；不涵蓋中斷、fault 或其他返回行為。既有 caller decoder 沒有通用完整 ISA 驗證；本次固定窗口限縮其輸入，不是獨立 ISA oracle。

測試遍歷 byte 全 256 值、兩個 branch：攔截每次 leaf 呼叫，確認只呼叫一次，傳入 RAM 與 outer 的呼叫者物件同一（非只比較內容），輸入指標為 0x5000；在 leaf 入口核對小端 stack words 0x3fe8=0x5000、0x3fec=0x1095a、0x3ff8=0x1234、0x3ffc=0x7770，並檢查返回的 RAM 物件和 ra。另測未映射、stack/input alias、地址回繞、ROM shadow、錯誤路徑和各片段變造。變造首先被完整 hash 拒絕，另獨立測試各固定窗口 guard；不宣稱枚舉所有負例。

```text
python -B experiments/v4160-105c4-closure-next/test_outer_to_leaf_composition.py
python -B -O experiments/v4160-105c4-closure-next/test_outer_to_leaf_composition.py
```

兩種模式各 4 tests 通過；不使用可被 `-O` 移除的 assert 作為防護。另在記憶體中將 `caller.leaf.execute(LEAF, ptr, memory)` 替換為 `caller.leaf.execute(LEAF, ptr, dict(memory))`，單獨執行 `test_all_bytes`：於 byte 0 的 leaf 攔截處以 `leaf must receive outer shared RAM` 失敗；未修改磁碟上的模型。這驗證該 copy mutant 被測試攔下，並非獨立硬體或 ISA 證明。未連設備或執行目標 BIN。
