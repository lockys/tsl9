# R34：獨立event／RTC及platform原生驗證

[單元證據](unit-evidence.json)及[五元件platform證據](platform-evidence.json)已完整解析並封存，C11／C++17均通過。RTC五段原碼的靜態契約仍見[contract](contract.json)及[23條fresh證據](static-evidence.json)；native結果沒有取代原碼／SDK／硬體證據。

獨立審查後續API另含context restore8440與EXTI5..9候選16D22，均以原BIN完整body比對，沒有追入新的未知callee。這不是977C handler；977C仍保留unported。

## 凍結來源與真正RED

[RED清單](red-baseline-manifest.json)、[GREEN清單](green-baseline-manifest.json)各3檔（event來源／header／verifier）；[platform清單](platform-baseline-manifest.json)另凍結14檔，包含五元件及三verifier。每次copy均核對來源前後與副本SHA。

[stub-red](stub-red.json)是實際C11／C++17編譯，兩語言各1932B、3exports／0UND／0relocs，每語言7個MRET-only body都不符，共14個byte failures。GREEN同一單元auditor核對7個完整body、0 failures。沒有用編譯失敗當RED，也沒有改產品或放寬期待值。

## 7個body與四個symbolic JAL

| Function／原範圍 | bytes | 核對方式 |
|---|---:|---|
| context restore8440..848E | 78 | 全body原bytes一致 |
| EXTI16D22..16D6E | 76 | 全body原bytes一致 |
| RTC19928..19944 | 28 | 除3個JAL立即數外原bytes一致，另證target／rd |
| EXTI clear18BDA..18BE4 | 10 | 全body原bytes一致 |
| RTC wait18FC6..18FD6 | 16 | 全body原bytes一致 |
| RTC clear core18FD6..18FEA | 20 | 全body原bytes一致 |
| RTC clear thunk18FEA..18FEE | 4 | JAL立即數可relocate，另證target／rd0 |

不能只抹掉JAL差異就宣稱等價：獨立auditor同時要求4筆R_RISCV_JAL、addend0、實際defined函式section／value吻合。RTC三call的rd=ra，18FEA的tail rd=x0；強制32-bit以保留原call／continuation邊界。其餘opcode／register／MMIO寬度／poll branch皆逐byte相同。沒有未知callee、C prologue、泛用interrupt attribute、null guard或新timeout。

因此原RTC順序／a0清後值／poll正常a4、a5及無frame契約保留於naked asm本體。這些函式由C/C++建立symbol／section，但不能當一般C函式呼叫，也不證明真機自動context。context restore消費既有128B frame且從slot0設MEPC，並非自己建立frame；EXTI每次fresh讀pending，先ack再更新GP byte。兩項完整硬體前置條件仍由各自原碼契約限制。

## 產物與既有元件保存

| 檢查 | C11 | C++17 |
|---|---:|---:|
| event unit | 2332 bytes | 2332 bytes |
| unit defined exports／UND／relocs | 3／0／4 | 3／0／4 |
| 更新後vector unit | 10528 bytes | 10528 bytes |
| vector unit defined exports／UND／relocs | 2／8／63 | 2／8／63 |
| 五元件platform | 15340 bytes | 15460 bytes |
| platform defined exports／UND／relocs | 11／9／88 | 11／9／88 |
| 原R33函式body逐byte保存 | 67 | 67 |

event unit兩語言SHA `980fffa7c5a1748005584ff2ca92bbb3c509643adb36a0f704dbde89a492c1e3`。platform C SHA `c926a6e76895c8cf758d7da25079cc2a64aef40bca52224fed359d0d0c1f0517`；C++ SHA `738722f1b0c08744a36f84e48c01ee2d4f3eae7beccc771a32f39dcb2f2c3f16`，皆與主stage相同。精確compiler／flags／recipes／link commands／object SHA在收據。

prior三個raw platform objects完全相同；新platform保留原R33全部67個函式body（13舊platform＋53default＋image entry）。328B unrelocated table仍全0，20個zero words／62個R_RISCV_32 mapping逐slot重驗。8440兩slots、16D22及19928四slots現在指向三個真正defined IRQ函式；其餘mapping保留，53default bytes與BB／LLE原bytes仍過。

88筆relocations分成21個reset／clock、62個table、1個image JAL、4個event JAL。沒有RELAX或writable allocated section。9個UND為7個layout／runtime／ROM linker義務，以及真正未重建的977C、12A34；沒有空handler或dummy main／vector消除缺口。向量unit的8個UND包含三個新IRQ，在platform內才被真正解決。

## Auditor修正與驗證限制

[audit_native.py](audit_native.py)與[audit_platform.py](audit_platform.py)為獨立fixture／ELF解析；重用的是先前已pin SHA的純函式定義，不執行舊module body。首次平台重用單元check時錯把全平台relocs當成4筆，已限定於七個event sections，同時整體仍要求88；這是auditor範圍修正，沒有改產品或弱化counts。

巨大JSON兩次超過工具輸出上限的嘗試未作證據；縮減重複compile commands及重複relocation lists後重新執行，最終完整JSON才寫入收據。完整native ELF仍逐項解析，table／四JAL／21舊relocations的proof均保留。

沒有native執行、模擬、MMIO、網路或實體硬體操作。SDK候選名稱不等physical MCU／PFIC／ROM身份；原IRQ register behavior也不足證明中斷保存、nesting、stack、RAM callback初始化、linker／image layout、boot／OTA相容性。這是native component closure，仍沒有可燒錄BIN。

最終[唯讀稽核程式](final-audit.py)及[收據](final-readonly-audit.json)另核對目前live sources／實際產物／links。靜態與單元驗證時產品為199files／13e8…；完整platform驗證及最終稽核時，主流程已完成授權R34交付204files／fd08…。舊manifest仍由prior-product保存；此預期manifest轉換與native來源是否改動分別核對，未將過期guard直接當成目前產品身份。
