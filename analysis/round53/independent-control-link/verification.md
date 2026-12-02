# R53 獨立 ELF／build 證據

[單元 checker](audit_native.py) 使用 frozen exact C／H／verifier snapshots，在本 prefix 實際編譯 freestanding RV32IMAC/Zicsr C11／C++17、`ld.lld -r --no-relax`；沒有執行或模擬目標。原始八個 bounded code spans 與 relocation inventory 由本 worker 獨立推導，控制邏輯深查由 peer 負責。

## 真實 RED／GREEN

[RED 收據](red-evidence.json) 兩語皆實際 exit1、各8 body fail；每個函式為 RET stub。1252B，SHA `d3b634d2d3533c2211661f0d9aa57635e2823b9f42b75d7fb444bb3b36de3403`，6 exports、0 UND、0 relocations。這是拒絕缺實作，不視為通過。

[GREEN 收據](unit-evidence.json) 兩語皆實際 exit0，3876B，SHA `3fcb1eca877fc15a9e568e318e6ab5ec4f24966474d3546cac41b474b74afe49`。八完整本體284B／104指令，6public／6UND／24relocations；type17×8、HI23×8、I-LO24×6、S-LO25×2，沒有 allocated非執行資料／RAM。

每個 JAL rd／width／target／addend 都獨立核對；local10568→8282與107BC→106B8保留實際 type17 fixup。每組 HI/LO 的原 PC-relative 計算、symbol addend（−4／0／+512）、base register、LO own-HI anchor 均驗證。S form 僅 mask split immediate，保留 rs2／base／funct3／opcode；其他 bytes 必須完整相等，沒有用 clamp／額外 guard 或成功值取代原指令。

單元的105C8、8202、9102、RF1049A alias、既有state、opaque1041A為六個 UND；平台只會把已存在或本輪真實定義者閉合。105C8持續未重建，1041A只有地址、角色未知。

## 23 物件與 RF alias

[平台 checker](audit_platform.py) 及 [完整收據](platform-evidence.json) 的獨立實編結果與主方相符：

| 語言 | bytes | SHA256 |
| --- | ---: | --- |
| C | 86436 | `4ab13d83cbda7278190640645354e78579145b1ebb82ac7abd343a2b3cd842f6` |
| C++ | 86556 | `2762a7da2aed89d7fdad372ad848467f5b728de6c7a8dc2dcbf4f37191816682` |

48 public＋17 hidden／118 UND／760 relocations；239 physical bodies／256 FUNC names。舊231 physical／16 aliases／413B RO／vector82／62／IRQ／resetMEPC 全保留。21個舊raw SHA相同，只有RFtimer alias container改變；舊dispatcher30個ADD32/SUB32表達式也完整保存。

RF alias為 strong GLOBAL／FUNC／HIDDEN，與舊 private `tsl9_rf_cancel_1049a` 同section／value／size20／bytes。獨立重編 exact prior RF source，舊object SHA符合R52 artifact；missing／present probes兩語實際exit1／0。沒有複製20B本體，也沒有以dummy來補未重建函式。

舊736 relocation中僅14條引用從 UND 轉成真實本輪公開定義，符號／site／type／addend及原caller bytes保留；新增24個為本輪module。所有相同原位置的引用保持 linkable symbolic expression，不把原AUIPC immediate直接當新位置可用。

僅檢查原八個code spans；未fresh讀1049A下游原body、1041A／1051C／AEEC／opaque1A334、初始化資料、RF lookup 或 callback table。原有向量／branch table只從已封存ELF及relocation metadata作保存核對，沒有重新讀原table內容。結果不證明實體ROM／RAM、ABI／stack／IRQ／時間單位、BOOT／OTA或可燒錄BIN。
