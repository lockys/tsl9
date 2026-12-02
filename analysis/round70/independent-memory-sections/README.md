# R70：reset memory layer 的獨立設計審查

候選設計能補足一部分**可重定位物件的 storage／reset-copy 義務**：獨立保留 136B opaque initializer，以單一 35152B `SHT_NOBITS` RAM 容器表示原 copy destination 與 BSS，並把有來源的 RAM 符號綁到 section-relative offsets。它不能因此證明 recovered C types、initializer 中的 pointer／relocation 角色、ROM provider、實體 RAM 容量或可開機。

本包固定 R69 389 files／259 inputs／218 UND。只讀既有 reset native source、報告與 compiled ELF metadata；沒有讀原 BIN／canonical／initialized data／ROM，沒有編譯、連結或執行 target。沒有使用可選 toy experiment。來源身分與實際 ELF metadata 見 [evidence.json](evidence.json)，正反條件見 [design.json](design.json)，合成 metadata 反例見 [validation.json](validation.json)。**本包審查設計，不宣稱尚未接收的 R70 實作已通過。**

1. 實際平台是 `target_reset_fidelity.c` 的 138B reset entry，另有 4B private MRET。GP pair→`__tsl9_data_start`；SP pair→仍未知的 `__tsl9_stack_top`；copy source→`__tsl9_data_load`；copy end 與 BSS start 都是 **GP+136 立即數**；BSS end→`__tsl9_bss_end`。原 clock/vector/runtime 已有定義，ROM tail 仍指向 UND。保留的舊 `target_reset.c` 有不同寄存器／邊界符號，不能拿它為目前平台增加 reset reloc 或替代入口。
2. 原 Runtime 數值範圍是 copy `[20004000,20004088)`、BSS `[20004088,2000C950)`，合計 35152B。NOBITS 的合法意義是 section 佔有 memory size、沒有對應 file payload；單一容器可讓既有 alias 共用 backing。它不是回復出原來的單一 C object／struct，也不證明外部 ROM 可以使用全部範圍。整段不能稱「原來的 BSS」；前 136B 是 reset 稍後寫入的 initialized-data destination。
3. `data_load` 必須是另一個 **A、非 W／X 的 PROGBITS** section 的 offset0，長度恰 136B；`data_start` 是 RAM NOBITS 的 offset0；`bss_end` 是同一 RAM section 的 one-past offset35152。原 source VA `[1A7E0,1A868)`、Runtime carrier base8000 對應 file offset127E0、count136；本包只核算這個已保留的數值關係。父方的 `.incbin` 必須以 immutable whole-carrier 身分與明確 offset/count 約束，不能用同長 zero／FF padding、C initializer 或其他版本 bytes 代替。
4. `.incbin` 是 byte retention，不會產生 initializer 內部的 ELF relocations，不會辨認 pointer fields、ABI、signedness、ownership 或有效生命週期。若 bytes 中含原數值位址，原樣保留也不代表可把 RAM／code 任意搬移。現階段 ET_REL 的 section-relative 地址與 `sh_addr=0` 不能升格為最終 VMA／LMA；原地址契約、copy source 可讀性與最終 loader／ROM 行為仍須另證。
5. RAM alias 只能由 retained numeric-origin allowlist 建立；每個既有 symbol＋addend 的目標必須一致，不能因名字像地址便綁定。已知 point 在容器內，不代表已知 access span／heap extent 也在內。boundary symbol 可 one-past，供存取的點與已知寬度則須嚴格在內；opaque RO、ROM、callback 或低 RAM0／4／8 不得被此 RAM layer 吸收。alias／`STT_OBJECT` metadata 不是原 C 型別證明。
6. 舊 native platform 的「沒有 allocated writable sections」guard 不能直接照抄，也不能全面關閉。只在新 memory layer 放行**唯一精確 35152B、WA／非 X、至少 word alignment 的 NOBITS**；initializer 保持非 writable。原 code／RO／vector／reset bytes、relocations、aliases 與 old component identities 需另行保存。
7. 未知 `__tsl9_stack_top` 與 `__tsl9_rom_entry` 保留 UND；SP 的 observed point20010000、不知 extent 的 heap2000418C、BSS 至 SP 的 14000B gap 都不授權新配置。RAM0／4／8 不在此容器，GP384 位於 BSS 但 zeroing 不是 provider；HAL cache 從 RAM8 寫入 GP384 也不能為 RAM8 提供內容／ABI。opaque Flash data、resident ROM、IRQ/PFIC、clock／板身分與 OTA completion gates 均未解除。

可驗收的進展是：正確 backing／opaque source retention／已證 RAM references 在 ET_REL 中被精確定義，與「已提供值／型別／provider」分開。預期 remaining UND 必須等於原 218 UND **減去精確允許的 storage/reset-source 符號集合**；不要憑估計數量接受。非該集合的 unresolved 必須全部保留並在 strict final link 致命拒絕，不能用絕對值、零、stub 或 `--unresolved-symbols=ignore-all` 填補。

能反駁錯誤實作的條件包括：initializer 少／多 1B、data_load 指到 RAM、RAM 改為 PROGBITS、RAM 容器短 4B、alignment 不足、alias／access 跨界、把 provider／stack 定義為 absolute、出現額外 writable allocation、原 opaque data 被悄悄定義，以及舊 reset／reloc／raw RO 漂移。合成 checker 驗證這些拒絕條件，只驗設計 metadata，不提供 native／硬體進度。

封存：[final-audit.json](final-audit.json)。`audit.py capture` 僅讀具名來源與 ELF tables；`audit.py seal` 回讀輸入與自有 member，輸入 drift 即停止。封存後不再改寫本包。
