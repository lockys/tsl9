# 原始 NV 寫入 caller 契約

[English](readme.en.md) · [繁體中文](readme.zh-TW.md)

這份離線靜態分析追查原始 config+60→197BE callback 返回後的 caller。兩份候選 resident 的保留分支上，新的 write／timer 已知 A1..A5 出口差異，均沒有先讀後覆寫；差異在 App `19AF8→19106` 這個下一個未審閱呼叫前消失。這是有前提的暫存器投影，沒有證明整體記憶體、完整 ABI、caller replacement、實際安裝的 ROM 或硬體相容。

checker 只做 raw operand 解碼、CFG 和有限 may-def/use 集合傳播，不執行 CPU／ISA／ESIL、native／HOST、MMIO 或硬體；不連網、不填 sparse HEX 洞、不產生 opcode／image／BIN，也不跑舊矩陣。

## 實際來源範圍

原始 ID2966 V4.1.60 SHA-256 為 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。原始檔 76800 bytes；分析映射 VA base=8000，file offset=VA−8000，並非實體硬體位址證明。

|來源|Bytes|Rows|
|---|---:|---:|
|App199E2..19B16|308|106|
|write／timer／四個 Flash leaf|294|115|
|原始 FW 小計|602|221|
|每份 candidate table_init|160|61|
|每份 candidate post_init|272|87|
|每份 candidate free|212|73|
|每份 candidate initializer|228|92|
|兩份 candidate 小計|1744|626|
|合計|2346|847|

`ledger.json` 保存每列完整 raw bytes／位址／欄位，以及 candidate view→原始 HEX source 的映射、範圍和雜湊。兩個實際 candidate HEX 使用既有嚴格 sparse reader 重新讀取及核對完整檔案身份，八個保留範圍沒有補洞。候選檔不是已證實的 installed ROM。既有封存的 decoder／標準與條件式 Xwchc encoding 參考沿用不改。

## 呼叫點與所有保留分支

|候選|config+60 load|實際 JALR|返回 JAL|loop header|
|---|---|---|---|---|
|carrier|44144 `585c`|44152 `0297`|44154 `f9b7`|44122|
|carrier-dec2023|440B0 `585c`|440BE `0297`|440C0 `f9b7`|4408E|

load 是 LW A4,60(S0)，call 是 JALR RA,A4,0，返回後跳回 loop header。A0=u32(新讀 config+8 + 新讀 u16(config+12) × 遞增前 S2)，A1=block>>2，A2=新讀 [S1+32] 的暫存來源指標；呼叫前先 SW A0,0(A2)，並已遞增 S2。原始 write 不使用入口 A1。

只有在 App 欄位及 defaults 不被改寫時，block=256、count=3、A1=64，目的依序為 08077C00／08077D00／08077E00。這些是有條件的數值，並非 Flash ownership。本次 def/use 不使用 count=3 或 block=256 來裁切分支。

loop header 先覆寫 A5，再覆寫 A2。下一輪 write 分支在使用前重新定義 A1、A0、A4；A3 若仍帶著前次差異，原始下一次 write 的實際 leaf 也會先定義它。free 分支完整包含 null、out-of-range、scan、merge 和 early return，沒有將 free 當作泛用 ABI-preserving black box。free 的入口 A1／A3／A4 沒有先讀後覆寫；early return 可能讓這些值穿過 local return。

table 返回後進入 post_init 的 +C8：carrier 43C92、歷史候選 43C06。A5 立即新讀，A3 隨後由 global word load 覆寫，A2 由 LUI 覆寫，A4 由 shift 覆寫，均在使用前完成。接著經 post_init 返回、initializer 的 +D0 epilogue，再返回 App19AEE。A1 可以穿過這三層返回，但 App19AF2 的 `8545` 明示設 A1=1；下一條19AF4設 A0=64，19AF8才呼叫19106。

`def-use.json` 各有三種 profile：追蹤已知 A1..A5 差異的 bound profile、保留 config+60 未解的 profile、追蹤全部 A/T 的 profile。兩份 bound profile 都是 252 個靜態節點、零 read-before-write，並在19AF8前不再保留 A1..A5。unbound profile 在下一個+60 call 仍可能帶著 A3，必須保留為間接呼叫界線。所有 profile 都沿每個實際 branch 的兩個邊，不假設未知 callee 保存暫存器。

全部 A/T profile 顯示 A7 和 T0..T6 仍可逃逸到下一個未審閱呼叫，所以這不是任意 caller-saved clobber 的許可。它只對照既有封存 native review 中實際觀察到的五個差異，沒有使用 PSABI 常識代替來源證據。

## Frame 與來源保存差異

原始 write 保留32-byte frame，在 callback entrySP−20 保存 A2，197D2才新讀回來源；新的 write 使用16-byte frame，以 S0保留來源，另在 entrySP−12 保存入口 S1。兩者 RA slot 都是 entrySP−4，入口 S0 slot 都是 entrySP−8。

原始 source reload 前，已審閱 leaf 的 writes 只涉及 40022004、40022024、40022010、40022014 等 MMIO words。只有保存來源 word 與這些 words、其他保存位置及外部寫入不重疊時，原始新讀來源才等於新程式保留的來源。後續目的256-byte writes 也不能破壞需要恢復的 frame words。

保留的 resident caller 全部明示 SP 存取都在各自目前 frame 內，沒有讀取 callback 的 entrySP−20 來源 slot；但任意 pointer alias 或後續未知函式可能觀察私有 frame 殘留，不能從這點宣稱全域不存在觀察者。結論明確排除不良 config／heap／source／destination／frame／MMIO alias、外部寫入及私有 frame residue 觀察；要求兩個 frame 都有效、相同 live GP、相同新讀觀察及正常返回的原始／native polls。

## config+60 並非檔案內的 literal pointer table

|VA|file offset|原始 bytes|實際作用|
|---|---|---|---|
|19A80|11A80|`17070000`|AUIPC A4,0|
|19A84|11A84|`1307e7d3`|ADDI A4,A4,−706|
|19A88|11A88|`bac6`|SW A4,76(SP)|

record base 是 App SP+16，因此 SP+76 是 record+60。計算得到19A80−706=197BE，runtime word 的 little endian 表示才是 `be970100`；本分析沒有證明某個原始檔 offset 是可直接替換的四-byte literal pointer。完整 pair+store 是19A80..19A8A、10 bytes。前一條19A7E／11A7E 的 `bac4` 保存+56；下一條19A8A／11A8A 的 `1167` 是 LUI A4,4000。它們都包含在完整 App308-byte 原始證據中，只供後續真實 assembler relocation／placement 規劃，沒有修改 image。

已審閱來源中直接呼叫 timer19764 的位置是197E2，A0=1；沒有列舉整份 FW 的所有潛在 caller，也不能把這個局部結論套到未知 timer caller。

## 重跑與精確未解界線

```sh
python3 -B check.py --project-root ROOT
python3 -B check.py --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin
python3 -B check.py --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin --candidate-root /absolute/analysis/wch-resident-candidate-2026-10-21
./check.sh --project-root ROOT --firmware /absolute/ID-2966-V4.1.60-decoded.bin --candidate-root /absolute/analysis/wch-resident-candidate-2026-10-21
```

Windows 可直接使用 Python。預設只讀封存 metadata，actual source counts=0；提供 FW 才重讀602 bytes／221 rows，提供 candidate-root 才另重讀兩份 HEX 的1744 bytes／626 rows。candidate-root 需與 FW 一起提供，可使用既有 D reference，不複製檔案。來源配置支援 W／D／P alias。

九個控制只翻轉真實 raw 的一個 bit，要求只有指定欄位改變：pointer ADDI immediate、App A1 destination、write source-save offset、computed call register、loop jump target、buffer load offset、post_init A3 destination、free A3 destination、initializer result source。實際 source gate 全數拒絕。另兩個 counterfactual def/use 控制顯示，移除 App19AF2 的 A1 kill 會讓 A1逃逸；移除43C94的A3 kill會在43CA0／43CB6／43CCC先讀到A3差異。沒有執行或輸出修改的指令。

bound profile 的第一個未審閱邊是19AF8 `eff0efe0` →19106，link return19AFC。更廣泛的記憶體／caller replacement 證明仍需要該 callee 及 frame residue 觀察者的實際證據。若 config+60 binding／保存條件不成立，界線更早，就是44152／440BE的computed call。未知呼叫沒有被當作安全保存契約。

所有舊 seal 與實作保持不變；完整 ABI、fault／IRQ／非同步等價、whole OTA、installed ROM、輪詢必定終止、硬體相容及新硬體功能都沒有因此被證實。
