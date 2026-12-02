# ID2966七個direct callee：CFG與原生元件

已將七個指定入口及一個有原始tail-branch證據的相鄰tiny leaf，封存成**366B／8個獨立section**的C11／C++17＋RV32 inline-assembly元件。沒有重疊配置、沒有新增direct callee；唯一standalone UND為`__tsl9v4160_data_2000c038`。完整產品／硬體適用性、來源高層型別及callback／IRQ ABI仍未證。

來源為指定export中的`ID-2966-V4.1.60-decoded.bin`，76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，採既有base8000地址模型。全程只有host原始byte解析、r2只讀disassembly與編譯／連結／ELF核對；未執行或模擬RV32，未連網、操作硬體或修改D／父工程。

## 獨立邊界證據

`review-callees.py`重用已封存的host-only RV32 bit decoder，以每個原branch／jump及fallthrough建立有限CFG，再用r2逐instruction核原bytes與寬度；沒有使用r2猜測的function size。所有body extent內無unvisited bytes，沒有彼此重疊。Call的正常return只用於識別caller continuation，並不證明實際callback必定返回。

| 入口 | 原始extent | bytes | return／邊界證據 |
|---|---|---:|---|
| 81B0 | 81B0..81CA | 26 | RET於81C8；81BA為ROM table pointer的C.JALR |
| 93EE | 93EE..9410 | 34 | RET於940E |
| 12BC8 | 12BC8..12C24 | 92 | RET於12C1A，但其後8B仍有可達分支；12C0C有indirect call |
| 18D78 | 18D78..18E1C | 164 | RET於18E06及18E1A；第一RET後20B仍在CFG內 |
| 18E86 | 18E86..18E90 | 10 | store後於18E8E RET |
| 19272 | 19272..19282 | 16 | 有回跳的MMIO輪詢，RET於19280 |
| 19282 | 19282..19296 | 20 | 必要相鄰leaf，RET於19294 |
| 19296 | 19296..1929A | 4 | 原始JAL x0 tail跳至19282；自身沒有RET |

19282不是猜測補入的SDK leaf：19296原始指令明確要求它。其20B完整CFG獨立核對後才納入，19272／19282／19296三個extent相接但不重疊。12BC8的終點恰好接到既有IRQ入口12C24，也沒有覆蓋既有handler bytes。

## 真實外部義務

唯一AUIPC／ADDI pair位於`12BD2/12BD6`，其原始數值target為`2000C038`。本元件保留該data符號UND，不提供storage、初始值、array size或假型別。父工程可另證其與既有`__tsl9v4160_ram[35160]`的section-relative address alias；本元件不配置新RAM，也不以ABS符號冒充data provider。

兩個新增indirect-call來源都由原LUI／C.LW bits獨立解碼，並非按功能名稱猜測：

| callsite | 原load鏈 | pointer slot | link return |
|---|---|---|---|
| `81BA` C.JALR a5 | `81B0` LUI a5,0x40；`81B4` C.LW a5,124(a5) | `*(uint32 at 0x4007C)` | `81BC` |
| `12C0C` C.JALR a5 | `12BFE` LUI a5,0x40；`12C02` C.LW a5,76(a5) | `*(uint32 at 0x4004C)` | `12C0E` |

**4007C／4004C均是resident-ROM pointer slot的數值地址，不是callback body地址**。pointer值、ROM版本／body／ABI均未知。12C0C的function pointer不是從2000C038資料區讀出；2000C038是另一條獨立PCREL資料base。兩個call均保留原instruction，沒有dummy函式。原平台既有動態pointer義務仍未知，並未因七個direct callee有body就被結案。

已sealed `plan.json`的單一欄位`dynamic_pointer_obligations.ROM_call_table_slot_numeric_address=4007C`**只描述81BA**，不能套用到12C0C。這個per-site sidecar及README補全12C0C→4004C；原source／plan保持不變。Sidecar每次重算都核對上述三份sealed source／plan SHA256。

12BC8原bits另外提供有限資料存取證據：index從0開始，以12為stride，busy-slot分支將index加1並與32比較；對選中slot的caller-local direct accesses為LHU+0（2B）、SH+0（2B）、SB+2及callback返回後的SB+11。傳給ROM call的a0是`2000C038 + 12*index + 3`。因此只可界定本函式本地direct access view為`[2000C038,2000C1B8)`／384B，不能由此限制未知ROM callback的讀寫extent，亦不猜測資料record的業務名稱或型別。

本366B元件**沒有GP-relative instruction sites**；資料地址由PCREL pair形成。父既有地址模型的GP為20004000，原reset BSS清零範圍為`[20004080,2000C958)`，上述384B view位於其中。只有在原reset對有效記憶體完成清零、且尚未有後續寫入的條件下，才能推得這個資料view的初值零；runtime contents仍未知，兩個ROM pointer slot也不屬此BSS。`review-pointers.py`從原instruction bits重算以上地址與C.LW offset，結果在`pointer-provenance.json`；未改已封存source／plan。

絕對LUI／MMIO operands保持原instruction數值，沒有猜SDK名稱。所有已觀察到的直接branch、直接jump與PCREL data pair都有semantic relocation：2筆一般branch、3筆RVC branch、2筆RVC jump、1筆19296 tail-JAL，以及1組PCREL HI20／LO12_I，共**10筆**。原碼沒有新增direct call目標。

## 原生編譯與驗證

`src/callee_native.c/.h`的8個FUNC符號統一為`__tsl9v4160_call_<VAhex>`。Header只說明assembly labels，不猜測C-callable prototypes或ISR ABI。`plan.json`沿用父工程的section／defined_symbols／relocations／expected_undefined_symbols schema，含各原VA、size、SHA256、完整reloc位置與target、UND原數字地址。

`audit-callees.py`先在未生成實作時確認失敗，生成後實際通過：C11與C++17 objects逐byte相同；全部366B pre-reloc與原BIN相同；每筆relocation／FUNC symbol角色核對；嚴格final link精確因1個data UND拒絕且不留strict ELF。數字`ADDRESS-WITNESS-ONLY.elf`只將該data地址綁回原值，8個sections在原VMA連結後全部bytes再次與原BIN一致，並非可用韌體或data實作。

三個負例均被拒絕：破壞ROM indirect-call instruction、移除19296 tail-JAL relocation、把PCREL低端I型改為S型。負例使用`.negative-fixture`副檔名，不應參與任何整合。

封存身分：

- `src/callee_native.c` SHA256 `0f3255b7c061779adb73aae274dbbc3bac60485df2afa748446e5c06879a400d`
- `src/callee_native.h` SHA256 `80217b9faf1f6677314ff0ab59a5b4afea52eb47e2202ad72a3a41cbb032c20c`
- `plan.json` SHA256 `dae3ec4f1251c4ba1c73f18b91139e9aa5b11cde4a636a6c3041ca1249ac4b5d`
- C／CPP object SHA256 `3771f6426c19340de89b9b4c4bea1f70fa68dbb794e6abd8766c338324f946c1`

收據為`latest-verification.json`及`build/24059d76f44f4af49f6a3c04c9e95d43/verification.json`，包括工具／來源hash與完整commands／log hashes。這些source與plan可供父工程直接hashpin；本輪不再修改它們。重算順序為`review-callees.py`、`generate-callees.py`、`audit-callees.py`。

未追無界closure、未產BIN，`source_types_or_IRQ_ABI_proved=false`、`target_ready=false`、`ota_verified=false`、`native_BIN=false`。
