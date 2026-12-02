# B0B0 真實 ET_REL / LO12_S 適配小原型（非正式）

**正式整合未通過，也未嘗試假裝通過。** `test_real.py --formal` 與直接執行 `guard_prototype.py` 固定 exit 1；`test_real.py` 不帶 `--formal` 的 exit 0 僅表示以下局部實驗成立。`guard_prototype.py` 是最新 sandbox candidate 的副本，新增唯一特殊 unresolved `destination` 的 reference-BIN 解碼 mapping，外加 CLI 禁用；測試逐 bytes 驗證其餘程式碼不變。不是 monkeypatch 正式模組，不修改原 guard，不聲稱正式整合。它是試驗定義，不可當作可接受任意 plan 的通用安全 API。

## 為何原 `derive()` 不能拿 leaf 直接跑

`build-v31.py` 實際讀的是 `spec-v28.json`：固定 source 為 `tsl9-control-gates/build/component-v1/UNRESOLVED-STARTUP-CONTROL-GATES.o`，先從 `span_specs` 的遞迴 `{name,start,end,bytes,original_sha256}`、帶十六進位後綴的 source symbol、或 initializer contract 推導 owner。每個 owner 由實際 symbol 的 `st_shndx`、`st_value`、`st_size` 映射到 source section/offset 和 original PC；接著強制 2878 owners、33690 code bytes、1750 data bytes、完整 allocated section 無洞無重疊、168 唯一 unresolved references、97 groups。relocations 不是由 spec 建出的理想列表：`validate_original` 實際迭代 ELF reader 的每筆 relocation，`lookup` 從 `(section,offset)` 找 source owner，再由 symbol/anchor 尋目的原址並比較整個 owner 與 BIN。未定義全域符號原方法只解析名稱最後的十六進位後綴；新 leaf 的真實符號是 `destination`，不能以這方法解析。

直接對本次**實際編譯的 leaf**呼叫原樣保留的 `derive()`，以 `All2865 code and13 data owners` 失敗；v28 的 span list 也沒有 `tsl9-record-helpers/spec-v1.json`。它的固定 source object/hash、owner/region/group/import 數量及完整 allocation 契約與這個單一 ET_REL 不符。以單 leaf plan 取代整個 aggregate、只改常數或以假 fixture 達標都不是原契約。要正式支持新 unit，必須重新構建並 pin 實際 aggregate、其 source proof/所有 owner 和 relocation、region inventory、原座標 mapping、完整驗證及 resection/audit/link，且證明 `destination` 的真實 data owner；目前均未完成。

## 可重播的狹義結果

- 嚴格讀取原 `record_helpers` curated source 與 origin、manifest 中指定項、真實 profile flags，分別重編 original、移除唯一 B0B0 定義的 split、及既存純 C leaf。leaf 在實際 profile 加 `-mcmodel=medany -fno-pic -ffixed-x11` 至 `-ffixed-x14`，C11，無 inline asm。用 pinned LLD `-r --no-relax` 對 baseline、split+leaf、leaf 各 partial-link，呼叫既存 pinned partial-relink 比較器逐項檢查其列出的 selected facts。**未把 combined 物件傳給原 aggregate guard**；此比對不是所有 section metadata 等價，亦不是 aggregate proof。
- 用真正 leaf ET_REL、原 pinned ELF reader 和 pinned `record_helpers/spec-v1.json` region 產生單 owner plan；section 必須唯一、code flags=6，symbol 必須是 default-visible strong FUNC、source offset 0、size 10；region `[0xb0b0,0xb0ba)` 的 hash 與實際 BIN slice 一致。HI/LO 的 symbol 和 RELA metadata 實際核對，不以符號名稱造地址。這個計畫只涵蓋 leaf，未涵蓋 combined 的其他 owner/relocations。
- 這次物件 `.text.tsl9_record_dispatch_provider_b0b0` section index 3；HI type 23 source offset 0、symbol index 7 為 `destination`，`st_shndx=0`、`st_value=0`、size 0、info 16、other 0、addend 0；LO type 25 offset 4、symbol index 2 `.Lpcrel_hi0`，`st_shndx=3`、value 0、size 0、info 0、other 0、addend 0。值由 reader 實測及檢查，索引不是跨 build 的保證。first HI PC 為 region start `0xb0b0`，非 store PC。
- HI 指向 undefined symbol，不是已證明的 data owner。prototype 依固定的 reference BIN ID、SHA-256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667` 和長度 76800，每次讀實際原始 10 bytes，檢查 AUIPC/SB 寄存器和 c.ret，再用 HI PC 解碼 `0x2000beeb`。只以該解碼地址作狹義 unresolved witness，並驗 plan 不能提供不同地址。按此值實際 LLD final link；linker 的完整 10 bytes、prototype `validate_original` 的完整 owner payload、BIN slice 三方相等；沒有用人工 `EXPECTED` 陣列當 reference。此次 BIN slice 記錄為 `97170020a38da7e28280`，此字串不參與測試判定。
- 此數值只證明原址指令的靜態 store effective address；不證明 RAM owner、可寫性、C 類型/原 private ABI、硬體或執行效果。leaf 與原 `void(void)` region 的 C 型別並不一致。

## 負例和界限

真實 ET_REL raw bytes 經 reader 重解析再送 prototype guard：wrong HI target、LO anchor、HI/LO addend、anchor `st_shndx` / offset / `st_other`、RVC flag、readonly section、unknown relocation、LO offset、HI opcode 都拒絕。重名 section 由 reader 拒絕；owner source offset 與錯誤 reference map 亦拒絕。`plan_for` 額外檢查實際 HI/LO 形狀；並非所有非法 ELF 形狀均被測試。

獨立實際 LLD 對錯誤 destination、修改 raw HI addend 的連結產生不同於原 BIN 的 bytes；錯誤 raw anchor 要求 linker 失敗或結果與 BIN 不同，且 guard 拒絕。錯誤 linker `--defsym` 不在 ET_REL，guard 自己仍從 BIN 解析而不是假裝可以看見 linker CLI。非零 HI addend 是 raw object mutation，並非 compiler 自發產生。沒把此鏈視為 ABI 或完整系統測試。

## 命令與結果

只在此目錄內建立並清除 temporary 編譯/連結檔；不執行 target ELF、不模擬、不連網、不安裝。依賴與工具以 `test_real.py` 和既存 pinned verifier 所列 SHA 識別；雜湊非可信來源證明，工具 resource headers/動態庫及 TOCTOU 未完全固定。Python helper、reader、上游測試與 model 均從 hash 核對後的**同一 source bytes** `compile/exec`，不讀可能 stale 的 pyc；本目錄的 `test_real.py` 載入也使用 source bytes（但不宣稱其 source 有獨立 hash pin）。`-B` 禁止一般 import 自動新建 pyc；唯一刻意建立 timestamp pyc 的負例在本目錄 temporary fixture 中，結束時清除。依賴缺失或改動 fail closed，不以 skip 當成功。

`guard_env()` 在呼叫 `derive()` 前，依已 pin 的 v28 cfg 列舉所有 11 個 `span_specs` 和 initializer contract，要求每項均有 cfg 的實際 SHA-256 pin，並以本目錄 `DERIVE_SIZES` 中獨立記錄的長度及該 pin 核驗讀取內容。cfg 本身沒有長度欄位；這些長度不是從 cfg 取得。guard 的 reader、helper 和 firmware 亦在載入時核對長度及其 cfg hash。guard 使用封閉的記憶體 snapshot，`derive()` 和 reference 驗證讀到的正是已驗證 bytes，未列入的路徑一律拒絕；prototype 的 AST 同樣取自 delta 核對過的同一份 bytes。這不表示整個編譯流程所有上游動態依賴已快照：既存 partial-relink verifier、compiler resource headers/動態庫及工具執行前後的 TOCTOU 仍在界限之外，hash 亦非可信來源證明。

`test_pins.py` 以記憶體讀取注入逐一移除所需 pin、替換每個 spec/contract 為長度相同且 JSON 解析等價的不同 bytes，驗證拒絕；也測試 prototype 檔讀取時 old/new 交替及 snapshot 不重讀。真實 timestamp pyc 對照先證明一般 import 在原始碼同長度、同 timestamp 時信任舊 bytecode，再證明已註冊模組名稱的 source-bytes loader 執行新 source。沒有改動真實依賴檔，expected aggregate failure 之前已完成所有 dependency 核驗。

四個 suite 均核對實際開始及成功的測試 ID multiset 與固定清單完全相同，拒絕空集合、單項、重複、額外項、skip、expected failure 和 unexpected success。回歸測試以同目錄臨時腳本實際執行 `-O` CLI：對 real/pins 使用替換過的輕量 test bodies，測試重複選擇、等數量注入及各種狀態；對 5/7 runner 則在載入已 pin 的測試後注入等數量 duplicate/不同身份，確認即使 unittest 顯示 OK，runner 仍 exit 1。這些是 runner 完整性測試，不取代原本的真實測試。

```text
python -B experiments/v4160-lo12s-b0b0-real-component/test_real.py
python -B -O experiments/v4160-lo12s-b0b0-real-component/test_real.py
python -B experiments/v4160-lo12s-b0b0-real-component/test_suites.py
python -B -O experiments/v4160-lo12s-b0b0-real-component/test_suites.py
python -B experiments/v4160-lo12s-b0b0-real-component/test_pins.py
python -B -O experiments/v4160-lo12s-b0b0-real-component/test_pins.py
python -B experiments/v4160-lo12s-b0b0-real-component/test_real.py --formal  # 必須 exit 1
python -B experiments/v4160-lo12s-b0b0-real-component/guard_prototype.py    # 必須 exit 1
```

本機普通及 `-O`：real suite 各 3 tests、0 skips；pin isolation 各 8 tests、0 skips；isolated model 各 5 tests、0 skips（其中 1 個讀真 BIN，餘為合成運算）；anchor suite 各 7 tests、0 skips（包含 1 個本機 optional real object evidence，其餘為合成或 pin 負例）。runner 明確要求固定測試身份及無 skip，環境缺 optional 實物時整體失敗。`--formal` 及 prototype CLI 兩種模式都 exit 1。不同測試的 subtests 不另充作 test 數量。
