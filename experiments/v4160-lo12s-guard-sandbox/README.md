# LO12_S guard 沙箱（尚未正式整合）

## 結論

**不建議現在直接修改正式 guard。** 這是可供審查的狹義候選，不是完整整合驗證。`baseline.py` 是 `experiments/tsl9-original-layout/build-v31.py` 的逐 bytes 副本；`candidate.py` 只有 `validate_original` 增加 type 25 分支。測試逐 bytes 比對 baseline，並檢查刪除此分支後 candidate 與 baseline 完全相同。沒有往回 patch 或修改任何既有檔案。

原 guard 的 type 23 使用 HI 的 PC；type 24 的 symbol 指向 HI，從 HI relocation 取得最終 symbol 和 HI addend；type 25 不能用 store PC 或把 LO symbol 當目的地址。isolated 模型只證明指令位元算術，anchor-evidence 只證明另一個實物 ET_REL 的狹義結構；兩者都不是 guard 或完整 linker。候選對相鄰 AUIPC/S-store 以唯一 HI 的位置算低 12 bits，清除 S immediate [31:25]/[11:7] 再寫入，其餘位元不變。HI 本身仍由原 type 23 分支處理，最終仍整個 owner 與原 image 比較。

候選刻意限縮：僅在 reader 已確認的 ELF32 RISC-V 中，當 `e_flags` 含 `EF_RISCV_RVC`（bit 0）時採用 2-byte PC 對齊及壓縮 prefix；不含此 bit 的輸入一律拒絕，即使其實可用 4-byte 對齊。其他 e_flags 不因這個檢查而獲驗證。type 25 的 owner 必須是 code role（`info=18`），來源 section 必須是 `SHT_PROGBITS` 且 flags **恰為** `SHF_ALLOC|SHF_EXECINSTR`（6）；readonly data 即使包含相同位元組也不能當作 code。anchor 須為非零 local NOTYPE、`other=0`、size=0，LO addend 必須為零；從原始 ELF symtab section header 的 `sh_info` 和全部原始 symbol binding 校驗 local/global 分界，並核對 anchor 原始 metadata；HI/LO 同一 owner、相鄰，owner source offset、owner PC 及指令位置均 2-byte 對齊，且落在可識別的 16/32 位指令邊界及 owner 內；唯一 HI type 23。scanner 使用 relocation 前的 owner bytes，因此同 section 未知 relocation 一律拒絕，已知 relocation 只要可能覆蓋 owner 起點到 LO 結束的區間（包含從前一 owner 跨入）亦一律拒絕；AUIPC rd 非零，整數 store funct3 為 0/1/2 且 rs1=rd；原始 target、target 加 HI addend、HI PC 均須落在 unsigned 32-bit。未知/不符合者拒絕，不聲稱其他 ELF 型態不合法。非相鄰但合法的 pair、RELAX、LO 非零 addend、跨 owner pair 等均不支持。此限制不修改 type 24 的既有策略。

## 可重播驗證

Windows Python 及現有 Android NDK 27.1 Clang/LLD，無網路或安裝；僅編譯與連結，不執行任何 RISC-V 程式或模擬器。temporary objects、linker script、ELF 和合成比較 bytes 在此目錄的短生命週期子目錄中建立，結束清除。需要既存 reader/helper、原始 source object、image、span specs 與模型；缺失時失敗。

```text
python -B experiments/v4160-lo12s-guard-sandbox/test_guard.py
python -B -O experiments/v4160-lo12s-guard-sandbox/test_guard.py
python -B -m unittest discover -s experiments/v4160-pcrel-lo12s-isolated -v
python -B -O -m unittest discover -s experiments/v4160-pcrel-lo12s-isolated -v
python -B -m unittest discover -s experiments/v4160-lo12s-anchor-evidence -v
python -B -O -m unittest discover -s experiments/v4160-lo12s-anchor-evidence -v
```

上述六次本機正常與 `-O` 實跑均通過；anchor suite 的 `test_optional_local_evidence` 在本機有執行通過，但上游測試設計允許本地 object/source 不存在時 **skip**，其他環境不可把 skip 算作實物證據通過。原 strict 測試直接由副本 AST 載入原本的 `need`、`lookup`、`original_value`、`derive`、`validate_original`，使用原 reader/helper、原 spec 與原本 C/C++ source object、firmware；source 與 firmware 檢查 spec 內 hash，基線及候選所有 owner 的最終 payload 相同；未知 relocation 和實際 source byte 被翻轉兩負例都以指定原因拒絕。這是 **validate_original 範圍**，不是 CLI `pins`、`source_proof`、resection、audit_link 或全鏈重播；C/C++ 的既存 object 同 hash，不能冒稱兩個獨立產物。

`fixture.c` 是純 C、無 inline assembly；以 `-mcmodel=medany -mno-relax -O1 -ffreestanding` 分別用 C11、C++17 編譯為真實 ET_REL。各有 HI type 23 offset 2、LO type 25 offset 6，LO 的實際 local anchor value=2，非零。9 個目的地址/addend 組合各經實際 `ld.lld --no-relax` 連結，共 18 組成功：HI PC=0x10002；涵蓋 delta=-0x801/-0x800/+0x7ff/+0x800、低位 signed 符號、0/0xffffffff 位址、正負 HI addend。當前 fixture 的編譯器原始 HI addend 是 0；非零 HI addend 測試是**修改沙箱內 ET_REL RELA 記錄**後交給真正 linker，不是聲稱 compiler 自行產生。為了讓 guard 的既有 `original_value` 從符號名取得測試目的地址，解析後僅在記憶體改目的 symbol 名；linker 對 object 的真實符號以 script 指定同一地址。每組比對真正 linker text、候選完整 owner payload、isolated 模型 HI/LO 字、signed 低位與還原 target；基線對 type25 拒絕。比較 bytes 取自 linker 產物而非原 firmware，因此不是原址成功整合證明。

針對每組另做指定錯誤原因的記憶體負例及 ET_REL bytes → reader → guard 負例：清除 `e_flags` 的 RVC bit（包括保留其他 flag）、section 改為 readonly data 或 writable executable、code role 改為 data 或缺失、`sh_info`、完整 symbol binding partition、anchor metadata、RELA type/offset/addend、opcode、對齊、owner、地址範圍等。前兩類分別以移除單一新檢查的反事實驗證：raw ELF 經重新解析後，即使最終 bytes 與 linker 相同也必須拒絕；含 RVC 加其他 flag 則仍可通過。對抗例覆蓋真正 pair 與僅 prefix 的 relocation、以及由前一 owner 跨入 prefix；前兩例另以只移除 overlap check 的反事實版本證明最終 bytes 可以一致，而完整 guard 仍拒絕。9 × 2 組必須全部連結及 guard 比對成功才計入 18 pass，linker failure 不得跳過。既有模型另測 4096 種 LO 值、wrap、原始 bytes；anchor-evidence 的本機已 pin 物件與負例也各自通過。

## 仍未證明

* 沒有以待整合的純 C 真實 component 生成完整新 aggregate，沒有檢查新 symbol/owner/relocation inventory、manifest、固定 hash、所有原座標 resection/audit、或實際整合後原鏈 replay。候選不應視為安全可直接移植的結論。
* 移植時必須一併保留 reader 的 ELF32/little-endian/RISC-V 前提、RVC bit、code owner role、section flags 與 owner/relocation 不重疊等約束；不可只複製 S-immediate 算術。`e_flags` 宣告 RVC 不證明實際處理器、attributes 或所有 prefix 指令合法。scanner 只用低位辨識 16/32-bit 長度並拒絕更長編碼，並不驗證 16-bit opcode、保留編碼或 ISA extension；2-byte prefix 是有條件的窄假設，不是對任意指令序列的合法性證明。
* 只測一種 compiler 產生的相鄰 `sb` pair（兩種語言模式），其他 store 型態允許但尚未由 linker 樣本單獨驗證；測試未證明所有可能的 malformed ELF 或所有 32-bit relocation 值。
* 本沙箱未執行目標、ISA 模擬、燒錄、網路、安裝或提交；不證明完整 firmware、ABI 或硬體行為。

## 檔案與身分

* `baseline.py`：SHA-256 `580d5179f7bdc80768551ecd050e051b62e7c34ebb005031a5352f0886cbb8c2`。
* `candidate.py`：僅供沙箱試驗；不得當成正式已整合檔案。
* `fixture.c`：純 C 輸入。
* `test_guard.py`：嚴格基線、實際 compiler/linker、負例及範圍驗證。
* 測試執行前 pin spec、clang、LLD、reader、helper、model；reader/helper/model 以已核對的 source bytes 直接 `compile`/`exec`，不讀 stale pyc。clang `047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6`，ld.lld `fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f`，reader `112e90f7a1786bd1e388718e80086ba937035364d926c89cd5875eba68ce543a`，helper `1f6e3673c24a5d85c62d55ec8d8390b80225577010d81c8aba5c4b6750e208b5`，model `b8e382e5a84e9cbc9e1cf4117b54c0105d4eb6fd8ba44775a414a010454a29c7`。這些只辨識內容，不保證來源、相依動態庫或 TOCTOU 可信；其他兩個獨立 suite 的 Python import 不在此 source-bytes 保證之內。
