# Reachable code：獨立實物整合稽核

PASS；`blocking_findings=[]`。只讀稽核的本輪完整receipt為 `experiments/tsl9-v4160-startup/build/reachable-code-extension-f9e3d9060b7d455e9fe0a1301b219abe/verification.json`，SHA256 **`00231f94565e68b5a8d85df6a5c5fbc1a0e2d18a104a39d18415b604e3a67cc6`**。`review.json.native_receipt_sha256`精確綁此receipt，不能套用其他stage。

實際結果為656alloc／8267RELA／23個真named UND。新4個code區間共1572B、518條原始指令；另有2B RO `F1 FF`。4個新code global都保持NOTYPE0／size0，RO為私人OBJECT2；沒有新增FUNC、canonical alias、resident實作或callback ABI閉合。已封存producer的33個members逐byte核對，ROOT中的C/H/plan與其相等。兩語言unit與整合object／numeric witness均逐一解析，實物C/C++ hash相等。

獨立checker不呼叫producer、父verifier main、編譯器或linker。它自行解析ELF32 SYMTAB／RELA／PHDR，重算原指令的88個direct control與36組own-HI/LOW，共160筆新語意RELA；不以receipt的passed代替檢查。每個新direct target均是舊24,025或新518個captured指令起點。新指令每一個byte、寬度與immediate-only template均核原ID2966 source。

`118CA`與`119C0`的JAL用真 `__tsl9v4160_gatt_code_11252` 加signed addend **−346**。實際old symbol是`.text.tsl9v4160.gatt_ingress_110f8`中的GLOBAL NOTYPE0/size0、section value346；S+A回到同section offset0的110F8。不跨section湊offset，不新增alias／storage，也不將其升FUNC。

舊651個section的type／flags／size／alignment／raw data全部保留；舊5478個raw SYMTAB occurrence（含local、FILE、SECTION、重複項、info及visibility）均保留，新增後5569項。僅允許實際新unit與已知lld SECTION／attributes normalization產生的精確差額。舊8107個semantic RELA occurrence的完整Counter與新160個相加，精確等於8267；包括same-site multiplicity，沒有用集合去重。所有舊linked bytes仍相等，23項canonical在actual partial中仍為UND；witness把它們作ABS數字義務，並非真provider。strict ELF不存在，strict錯誤名精確為這23項。

## 17-word fixed table 的限定契約

`11544`原LBU input+2取得fresh u8；`11548/1154A`以unsigned upper bound16拒絕較大值。`1154E/11552`形成1A548，scale4／LW／addbase後在1156E JR。17個原word的7個unique target逐項等於原指令起點，並核實際witness target bytes與配置地址。

表 `[1A548,1A58C)` 68B在舊`.rodata.tsl9v4160.observed_fragment_1a547` OBJECT191的offset1。舊191B、metadata與RELA未改；這17word實際沒有新增ADD32/SUB32。它是**original-VA fixed table**，不是一般symbolic相對表或任意搬移承諾。此normal-entry guard未證任意未知resident／動態interior ingress不存在。

## 審查修正與反例

初稿發現兩個gate缺口並已由parent在新verifier修正：未列plan的GLOBAL／ABS／weak provider可被unit-derived metadata當成expected；AUIPC的OP-IMM low未限制ADDI。最終版先精確限制standalone／merged global definitions，再核metadata差額，normal low要求funct3=ADDI。完整artifact與實際反例確認修正，舊verifier未改。

每語言獨立重新檢查父verifier保存的14份實際ELF byte-mutant（包括unplanned GLOBAL／ABS、control addend、缺LOW、−346錯成+346、fixed-table byte等），全部拒絕，並核fixture檔案hash。另以實際整合／witness bytes在記憶體內做5項變異：舊global visibility、舊local occurrence、舊semantic addend、把新private label改名為原901A canonical、舊fixed-table section VA移4；全部拒絕。後5項不寫fixture檔、不執行或link目標。合計28份file fixtures與10項in-memory byte-mutant。這些是特定gate的欄位變異，不宣稱通用ELF validator或韌體執行測試。

`preparation.json`保留整合前source-review snapshot；最終實物結論以`review.json`為準。

## 實際 image coverage／LOAD padding

以下均由兩份最終witness的section及program headers對原76800B重算，不沿用前輪數字：

| accounting | 舊651 actual | 新656 actual |
|---|---:|---:|
| admitted非RAM sections | 650 | 655 |
| 原source已配置bytes | 74726 | 76300 |
| source未表達bytes | 2074 | 500 |
| gaps內file-backed LOAD padding | 1988 | 414 |
| padding與原source不同bytes | 1782 | 309 |
| source無file-backed LOAD bytes | 86 | 86 |

實際新增1574B source storage，移除1473B先前的padding內容差異。剩餘30個未表達區間逐項有原VA／size／source hash、LOAD覆蓋／padding hash／mismatch／uncovered統計。例：`[10D2E,10D60)`仍50B未表達，其中48B LOAD內容與source不同；`[1AB37,1AB44)`仍13B、`[1AB46,1AB50)`仍10B，不因新2B物件而填整個hole。52B header空隙、2B於19CA6與末32B合計86B仍無file-backed LOAD。

未表達指沒有admitted native-source section，原始BIN中的bytes實際存在；原source值為0也不自動等於已證padding。coverage不是功能比例或release readiness。全原檔／resident／memory／IRQ／Flash／OTA契約仍未閉合，沒有組BIN、objcopy、target execution／emulation、網路或硬體操作，也沒有修改ROOT／D。

唯讀重播，會只讀本輪receipt、原source、sealed producer與actualELF：

```powershell
python -X utf8 -B apk-analysis/tsl9-v4160-reachable-data-2026-10-21/integration-review/check-integration.py --check
```

`seal.json`有`passed`及`members[{path,bytes,sha256}]`；唯讀重播通過後停止本scope寫入。
