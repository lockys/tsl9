# R35 獨立 Timer 原生驗證

核對結果通過，沒有發現阻斷目前模組移植的指令或relocation錯誤。這是本機編譯與靜態ELF證明，沒有執行原BIN或新IRQ，也不是板上／藍牙燒錄驗證。

## 來源與重現

- [fresh static](static-evidence.json)：raw／canonical／r2的161條、502B Timer closure；原檔SHA固定在該收據。
- [RED snapshot](red-baseline-manifest.json)、[GREEN snapshot](green-baseline-manifest.json)、[platform snapshot](platform-baseline-manifest.json)保存精確來源／副本SHA，platform含16檔。來源不從產品讀回再當oracle。
- [獨立auditor](audit_native.py)使用固定原碼及自行從canonical整理的metadata，分別用`--red`、無選項及`--platform`編譯兩語。只AST載入既有R33 ELF parser／primitive checker的函式定義，先以已封存收據確認其SHA，不執行該舊auditor的主流程。
- NDK Clang18／ld.lld，RV32IMAC+Zicsr、ILP32、freestanding、no-relax，C11／C++17。每份收據記錄工具SHA、flags、精確source／object／stack-usage路徑及SHA；只做`ld.lld -r --no-relax`。

RED每語六個body均編出4B MRET、六個byte契約失敗、0reloc；兩語合計12失敗。GREEN未放寬期待長度或normalization mask。父流程保存的LLVM `c.jal`擴成4B問題以真正2B `.insn cj 1,1,target`修正；本獨立查核從實際opcode確認funct3=001／quadrant01（C.JAL implicit ra），不能以C.J x0通過。

## 原生產物

| 產物 | bytes | SHA256 |
|---|---:|---|
| unit C／C++ | 4144 | aafad0b1bb5615e27db40d7a50110d8617eeea47752ff8bda29d023e77a877b2 |
| 六物件C | 18616 | a269bde8ef700141849adf822869b2ee8e6a4c6281dde5cf70f6073c62f6a4ec |
| 六物件C++ | 18736 | 8d465adf045bebb235da9b29688caef6dc743b39481523afde6cf5a2f24d0275 |

unit：2 exports、2 data UND、46 relocs。平台：13 exports、9 layout/data UND、134 relocs，沒有unported handler UND，沒有非空SHF_ALLOC|SHF_WRITE。函式皆原生C ABI名稱；private helper只由asm符號呼叫，不把`void(void)`宣告當成已證明的原ROM／一般C callable ABI。

Timer18組HI20均精確指向`__tsl9_timer_state + 原field offset`，LO12 I／S均回指同函式內自己的HI instruction、addend0；保持原register/opcode/width。四個clock JAL ra及兩個stop C.JAL都對到已定義private function的section/value。其餘所有byte（含內部branches、MMIO、frame、MRET、fresh讀取與signed DIV）逐byte一致；Clock26B和stop34B全byte一致。

平台slot36／45以R_RISCV_32指向實際CAN／Timer定義；20個zero slot無reloc，全部62個非zero slot逐一核對symbol resolution。53個default primitive、4B image JAL x0仍正確；R34全部74個函式及unrelocated328B table保留，四個不應改變的SC／reset／IRQ／events raw objects亦與R34同語言SHA相符。平台完整relocation records保存在JSON中。

## 明確限制

- normalizing只移除JAL／C.JAL、AUIPC／I／S的立即數；同時必須通過對應relocation的唯一site、type、symbol、addend與anchor檢查。其他byte一律不遮罩。這證明可重定位的指令結構，不能代替final link或執行結果。
- 9個UND是7個既有reset／layout義務，加`__tsl9_can_rx_slots`及`__tsl9_timer_state`。沒有提供假RAM或假main來強制產生ELF。Timer field互相alias、其他程式對同一RAM的使用和初始化，尚未閉合。
- C.JAL的最終相對距離必須可編入12-bit even displacement；JAL及PC-relative data也須由真正final linker驗證range。部分連結的符號關係不能證明最終實體位址或可開機。
- Timer原frame未保存ra／一般caller-saved registers。原core自動IRQ context、PFIC路由、nested IRQ與ROM/callback額外stack仍未知；`.su`對naked asm不能推得完整stack安全。
- ROM104／124僅有cached官方候選原型，沒讀callee ROM、沒證明resident版本；98D6 ownership和992A callback prototype／lifetime均未知。Timer record NULL／bounds原有風險、unsigned absolute deadline與signed DIV照原碼保存，未自行修成新的行為。
- cached SDK的Timer3候選命名不是硬體型號、pin接線、真正時基或功能用途證明。原始502B相符也不能宣稱還原完整原始碼、整機韌體或OTA安全性。

[最後live audit](final-audit.json)重新核對55個來源guard、26個物件SHA及ELF、snapshot副本與本目錄Markdown連結。編譯期產品R34 guard對照封存prior-product；現行R35產品209files／manifest 2e032b6d56dc65bed51f76ece90f961fd9031cec453039a2e5e9d4989080f403分開確認。這個階段轉換沒有被當成source drift，也不放寬其他guard。

沒有網路、安裝、API、BLE／CAN I/O、Flash、target execution／emulation，沒有解碼排除範圍13E6A／13EFC／13F00。
