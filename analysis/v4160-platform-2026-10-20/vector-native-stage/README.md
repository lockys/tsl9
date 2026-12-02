# ID2966向量原生C/C++元件

`vector_native.c/.h`已以現有NDK clang分別編譯C11與C++17 RV32IMAC物件；兩個實際object逐byte相同，SHA256為`62ff2fa9dde7e667280b945cb901484ea5829047c88c4d058da2c00db40ef784`。來源固定為ID2966／SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，沒有改動D工程或父startup／clock來源。

元件配置13個section、共**1278B**：4B image-entry JAL、328B有限vector captured view、114B／57個獨立self-loop pool、22B四個local stubs、810B六個完整handler。共用入口只配置一次；table兩次指向8448不會產生第二份body。沒有額外RAM、stack或假callback配置，也沒有產BIN。

`__tsl9v4160_vector_base`是同一captured-view起點的**size0／NOTYPE address symbol**；328B的OBJECT另名`tsl9v4160_vector_captured_view`。這個82word object是原bytes有限view，並非IRQ硬體count或dispatch extent宣告。Header不宣告可供一般C呼叫的ISR prototypes，避免把未證的中斷ABI寫成程式介面契約。

## 原生重定位與義務

190筆語意relocations包括62筆vector `R_RISCV_32`、10筆JAL、66筆RVC跳轉、15筆一般／RVC條件branch、18組PCREL HI／LO pairs，以及RAM0 page address的一筆HI20。18組data pairs中8個低端為I型、10個為S型；全部low relocation回指自己的HI anchor。沒有RELAX relocation或擅自展長指令。

RAM4 wrapper保留原4B LUI＋2B C.LW＋2B C.JALR＋4B MRET；C.JALR仍回到`18746`再MRET。LUI用HI20綁原`0x20000000`的size0 ABS address symbol，C.LW固定offset4，linker assert page低12bits為零，沒有對16bit instruction套32bit LO12_I。RAM0／4／8僅為數值地址，pointer內容及callback目標仍未知。

Standalone精確保留15個真UND：

- 父reset `tsl9v4160_reset`（186AA）。
- 七個direct callees：81B0、93EE、12BC8、18D78、18E86、19272、19296。
- 七個data地址：2000BEBC、2000BEC0、2000BEC1、2000BEC2、2000BEC4、2000BEC8、2000BECC。

Data即使位於父既有35160B RAM carrier的數值extent內，本元件也沒有自行宣告storage、填入值或替代成ABS provider。父整合可另行證實與既有carrier的section-relative address alias。原GP-relative instruction offsets保持原bytes，明示要求父GP為20004000；manifest列出每一個數值地址契約。Indirect calls保留原指令，其未知runtime targets另列義務，沒有dummy handler。

## 實際驗證

`audit-vector-native.py`先在沒有實作產物時失敗，之後對生成元件執行：

1. C11／C++17實際編譯，獨立解析ELF32 sections／symbols／RELA。
2. 每個allocated byte直接對原BIN，核全部defined FUNC／OBJECT／NOTYPE及零size aliases；所有重疊來源僅配置一次。
3. 逐筆核190 relocation target的原始數值語意，並獨立從原指令重新確認18組AUIPC高／低端與62個非零vector words；不只相信generator plan。
4. 嚴格final link必須精確因15 UND失敗，且沒有留下strict ELF。
5. `ADDRESS-WITNESS-ONLY.elf`僅以原數字綁UND，不提供函式／data實作；13個section在原VMA連結後全部1278B逐byte與原BIN相同。這個ELF是靜態地址夾具，不是韌體。
6. 三個負例均被拒絕：破壞RAM4 call byte、移除vector R32 relocation、把LO12_S改為LO12_I。build目錄中的這些`.o`是標明用途的負例，不能參與整合；應只使用verification的`modes.*.object`。

目前實際收據在`latest-verification.json`，歷次完整命令／log hashes與收據在`build/<run>/verification.json`。`plan.json`提供父工程所需section原VA／bytes／hash、defined symbols、每筆relocation原PC／type／target／addend與15個UND的原數字地址。

重新生成：`python generate-vector-native.py`；重新驗證：`python audit-vector-native.py`。全程只執行host編譯／連結／ELF核對，沒有執行、模擬RV32或接觸硬體／網路。這是C/C++＋RV32 inline assembly的instruction-faithful元件，不是已恢復的高層IRQ程式；`IRQ_extent_proved=false`、`IRQ_ABI_proved=false`、`target_ready=false`、`ota_verified=false`、`native_BIN=false`。
