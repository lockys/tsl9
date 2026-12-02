# ID2966 core-flow原生元件

三個有界body已生成並通過C11／C++17 RV32編譯與獨立ELF稽核，共**194B／3個sections／27筆semantic relocations**。原始來源固定為export中的ID2966 BIN，76800B，SHA256 `0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667`，採既有base8000地址模型。全程沒有原始或重建RV32執行／模擬、網路、硬體操作或D／父source修改，未產BIN。

## 有界CFG與實體配置

| FUNC symbol | 原extent | bytes | 原控制流 |
|---|---|---:|---|
| `__tsl9v4160_call_8180` | 8180..81AA | 42 | RAM0 indirect call、兩個direct calls、回跳8198；沒有normal RET |
| `__tsl9v4160_call_9250` | 9250..9290 | 64 | 14個direct calls，恢復RA/SP後tail-JAL→17BF6 |
| `__tsl9v4160_call_17bf6` | 17BF6..17C4E | 88 | 三個indirect ROM calls、兩個direct calls，恢復frame後tail-JAL→17B92 |

原bits CFG與r2逐instruction bytes／size交叉核對，三個extent均無holes。9250／8180合計106B的18筆direct-control operands已重新數過；17BF6另外有3筆direct control及3組PCREL pair，因此總計21筆direct transfers＋6筆HI／LO＝27筆。所有branch／jump都有relocation，沒有遇到第一個RET就截斷的做法，也沒有替不返回的loop或外部tail創造RET。

17BF6的88B有明確末尾tail-JAL→17B92；本輪只納入caller body，**17B92保持UND、不遞迴追其body**。本輪三個sections與既有startup／clock／vector／main／callee共26個baseline native allocations沒有overlap。這是對`cfg-review.json`所列baseline hashes的檢查；父工程加入其他平行元件後仍須重新做整體overlap稽核。

## UND的不同角色

Standalone精確保留22個真UND，plan分成三類，不把數值地址當implementation provider：

- **19個direct-call／tail目標**：8E88、90B0、9958、9A42、9B4E、9F12、9F4C、12C58、12D92、131C2、14C8A、154A6、17002、17040、173A2、1798A、17B92、18834、1973C。
- **2個materialized code-entry addresses**：176F8及178F8。它們分別由17C22/17C26及17C30/17C34的PCREL pair形成；原pointee有可辨識的程式prologue，但其完整body／ABI本輪未供應。前者傳入未知ROM callback，後者作為90B0的a0 argument。這兩項不是本輪新增的direct call，也沒有被做成descriptor常數或data provider。
- **1個RAM data address**：2000C8AC，由17C14/17C18 PCREL pair形成。storage、值、型別與extent不由本元件提供；父工程可另證其與既有RAM carrier的section-relative address binding。

三組low relocation均回指自己的HI anchor；沒有RELAX relocation、ABS code／data偽實作、新RAM配置或擅自展長原指令。Header不猜C-callable prototypes、IRQ ABI或callback型別。

## Per-site動態pointer與argument證據

以下是caller所期待的數值slot／寄存器資料流，未證ROM callback的實際register-preservation ABI：

| callsite | 原load來源 | pointer slot | 原argument來源 |
|---|---|---|---|
| 819C | 818C建立s2=20000000；8198 LW a5,0(s2) | RAM0 `20000000` | 此處未重新建立完整argument契約；runtime registers未知 |
| 17C0A | 17BFA建立s0=40000；17BFE C.LW a5,72(s0) | ROM `40048` | a0=GP+376=20004178（17C06）；a1=0（17C04）；a2=3（17C02） |
| 17C1C | 17C0C重新C.LW a5,72(s0) | ROM `40048` | a0=2000C8AC（PCREL17C14/18）；a1=0（17C12）；a2=115（17C0E） |
| 17C2A | 17C1E LW a5,128(s0) | ROM `40080` | a0=176F8（PCREL17C22/26）；其他argument在此未重新建立，先前callback effects未知 |

三個ROM call與RAM0 call皆保留原指令及正常caller continuation，但pointer實際值、target body及ABI均未知。40048／40080是table slot地址，並非已取得的函式body地址。不得因a1=0、a2=3／115的形狀就命名或假定某個SDK memory函式；**a2=115不等於已證callee memory-access extent**。

另有17C2C將callback返回a0的低byte寫到GP+379（數值2000417B）；17C38 direct call90B0的a0是178F8 materialized address；17C40 direct call1798A前設定a0=1、a1=0。這些都是原指令資料流，業務／BLE功能及runtime結果沒有推定。原平台所有既有動態pointer義務仍保持未知。

## 編譯／驗證與封存

`audit-core-flow.py`先在尚未有實作時失敗，生成後實際核對C11／C++17 objects逐byte相同、全部194B pre-reloc等於原BIN、每個FUNC role／relocation及21個direct-control原始operands。嚴格final link必須精確因22 UND失敗且不留strict ELF。

`ADDRESS-WITNESS-ONLY.elf`僅以22個原數字綁地址，不供應function／data實作；原VMA的3個sections全部194B逐byte再次相同。這是靜態數值夾具，不是韌體。三個反例也均被拒絕：移除8180 loop backedge relocation、修改materialized code-address addend、破壞ROM callback instruction。

可供父工程不可變複製的四檔：

| 檔案 | SHA256 |
|---|---|
| src/core_flow_native.c | `20f6f64e552947addce5687f303bdb6ebe92c2f208eb4e1ebb322c9d8cac052a` |
| src/core_flow_native.h | `b5f58c5c2197105a10be1832ea84b9697e35f145bd65d210ef951e83f1ba6f0a` |
| plan.json | `d51e449a9392496b70791071208229f1612cd476c1a62964589b6163894ce6e3` |
| cfg-review.json | `aa554fee7984003aa7cf8fe5871e14e23782f9e1e1b82c57978539ff61da04c9` |

plan的`CFG_review_sha256`與上表CFG hash相同。實際C／CPP object SHA256為`be85ab27d9c37f3afa0b9534ab3b316553d6e3a77b72cb23d2e5cce19815932a`。完整收據為`latest-verification.json`及`build/4f6b8d55e07c4d00beac87e021eb1990/verification.json`，包含原始工具／來源hash、commands與log hashes。

可重算順序：`review-core-flow.py`、`generate-core-flow.py`、`audit-core-flow.py`。本輪不再修改上表四份sealed source／plan／CFG。這是instruction-faithful C/C++＋assembly元件，不代表高層source型別、IRQ extent／ABI、實體平台、ROM、stack或OTA已閉合；`target_ready=false`、`ota_verified=false`、`native_BIN=false`。
