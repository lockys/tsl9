# V1.31 reference：config保存與storage callbacks

本機保存的 **V1.31 reference candidate** 確實支持record+44／+56／+60的ts／read／write假說：實際slot400A4是`43C7E`，其callee將64B config複製到resident自有RAM `200031EC`，再從該副本取callback。這補上了candidate機器碼中的消費邊，**不證它是原TSL9 resident，也不關閉原23 UND或原callback ABI**。

唯一candidate來源是固定commit `ec059e0b18046b111ee850e44f105fcd095e775c`的已保存HEX，SHA256 `11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5`。checker重新用sealed strict HEX parser解析，核主segment `[40000,6EA66)` 191078B，SHA256 `133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22`，沒有補洞或下載。原ID2966仍綁SHA `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`。

## 保存方式與時機

原app `19A7E/19A88/19A9E`將1979A／197BE／197F0存入相對SP+16 record的+56／+60／+44；`19AE2/19AE6`讀nominal400A4，`19AEA` a0=SP+16，`19AEC`間接呼叫，返回非零時在19AF0停迴圈。原app中沒有該resident callee。

candidate `43C7E..43D62`顯示：

- input record+8非零時，`43CBA/43CC0`先讀+56／+60並拒絕null，該失敗路徑返回6。
- `43CCE..43CD6`請求清resident `200031EC` 的64B；`43CDA..43CE8`請求由input config複製64B至該處。後者真正callee是RAM20000332。
- 複製後global+12為0時在43CF4/43CF8設256；之後callback storage地址為+44=`20003218`、+56=`20003224`、+60=`20003228`。
- `43D34/43D38`在初始化返回前立即呼叫保存的+44，`43D3E`將a0低16位存到200031A4。然後43D4C呼叫後續初始化43B3E，其中43C04呼叫44022，開始下述storage初始化。正常callee返回後此initializer返回0。

因此後續family使用的是resident RAM副本，不必保留原stack record本身。惟config的嵌入pointer仍需指向live storage；重新初始化、其他writer、任意alias、callback自行留存寄存器值與IRQ交錯尚未閉合。複製後43D2A仍讀input record byte22，故source至少需保持到這項本地讀取；不能把copy完成瞬間當作一切source依賴已結束。

## 具體load／call與參數

| copied field | load → call PC | a0／a1／a2與返回後行為 |
|---|---|---|
| +56 read | 4404A → 44056 | SNV base／1 word／SP+12；忽略返回值，接著檢查該4B buffer內容。 |
| +56 read | 4412C → 44136；441BE → 441C8 | SNV base／u16(blockbytes)>>2／新配置block buffer；忽略返回值。 |
| +56 read | 44262 → 4426C | record-id算出的selected block address／同word count／新block buffer；後續解析buffer。 |
| +56 read | 4441A → 44422；444FA → 44504 | selected／saved block address、同word count、resident保存buffer；忽略返回值並保存selected address。 |
| +60 write | 440B0 → 440BE | base+blockbytes*i／blockbytes>>2／FF初始化的block buffer，首word設為目的地址；返回後循環，最後free。 |
| +60 write | 4431C → 4433E | saved selected address／blockbytes>>2／saved buffer；返回值未檢查，立即free並清saved address／buffer。 |

44022初始化的write loop每次重讀copied cfg+14的u8 block數，並非不可變snapshot；正常原始設定的3不可冒充全生命週期不變性。上述buffer在正常callback返回後立即被使用或釋放，沒有建立async retention協定。

原1979A將`a0=input_a2(buffer), a1=input_a0(address), a2=uint32(input_a1(wordcount)<<2)`交原slot4004C，正常返回時固定回0；這與candidate read callsite的word單位相符。candidate該slot實值是RAM20000332，依**歷史自己的**load mapping（flash402B0→RAM20000040）對到flash405A2的58B forward-byte-copy helper，不能使用main V1.40的405E2位置。helper先保存／清MMIO4002420C、FENCE.I，nonnull且正length才逐byte copy，返回時a0/a1/a2保留；實際MMIO、memory可用性仍未證。

原197BE保存address/buffer但忽略input wordcount，經18E98／18EC4／18EF2／18EB6與19764；sealed原flash-chain已證固定64word／256B program，正常返回固定0，不等硬體成功。原config先向原slot40048請求zero64B，沒有明示寫block+12；**只有在採reference helper語意時**，該欄始值為0而reference default成256。這時word count64與原固定256B wrapper吻合；若block欄變更，不能宣稱仍相容。原本地建構的SNV base為08077C00，nominal block數3；不是OTA W分區或頁碼契約。

## +44 callback的返回與上下文

初始43D38沒有重新準備a0/a1/a2作tsCB引數：byte-copy正常返回後，它們仍是resident destination、原cfg pointer與64。這只是實際寄存器殘值，不能把header的`uint16_t(void)`當作已證原機ABI。

後續function `43EDC..43F46`在pointer非null時於43EF6再次呼叫+44。舊sample以LHU讀200031A4；新a0存s0。原機器碼先按**unsigned32**新／舊值選max/min，再各截成16位後相減；舊值0或signed差值<=20時直接返回且不更新sample。其餘路徑可呼叫copied+48（43F30）、直接641B0，再將s0低16位存回200031A4。只有新返回也zero-extend16的額外條件成立時，該式才等價於一般u16絕對差。沒有證明callback在哪個IRQ／task context觸發，或physical溫度／校準操作成功。

## 證據邊界與重播

報告保留875個fresh r2 source rows與原bytes，每個區間都核連續指令寬度／source來源。標準r2原`fld/fsd/invalid`顯示未被竄改；另外按已保存LLVM primary `HasVendorXwchc`定義解析compressed byte／halfword指令，明標profile條件。當前本機header是V1.40，名稱／prototype只作candidate支持，V1.31消費行為以本輪機器碼為證。

10個reference／original raw-operand變異均由同一欄位gate拒絕（slot、config copy量／helper、callback field、word shift、default block、原SP field store等），不是只比全檔hash。沒有target執行／模擬、native/provider／BIN產生、網路、硬體或ROOT／D修改。

這是有界selected consumers，不是全resident所有alias／writer／callsite的陰性證明。candidate entry原有inclusive copy／capture缺口與後續zero-overwrite條件仍在；靜態映射不證它可在原機初始化。要關閉原canonical，至少還缺原機resident實物對應、實際slot／ISA、callback clobber／stack／IRQ、Flash ownership及成功條件。

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/rom-storage-callbacks/check-reference.py --check
```

`seal.json`採`passed`與`members[{path,bytes,sha256}]`；只讀重播後停止寫入。
