# R78 重疊 RO 與 initializer：合成 static linker 契約

結論：可保留舊 dependency C 的完整 prefix 與舊 compiled backing，只 append 新准入 union 的**差集 fragments**，由 linker 依原位址順序合成一個 RO output group。不能把「append union、重定義舊 aliases、discard 舊 backing」當通用安全方法。本輪已實測該方法的 silent relocation 損壞反例。

這份證據只使用合成 bytes、保留的 R77 source／ELF metadata，以及本機 NDK Clang18.0.2／ld.lld18.0.2。沒有選取新原 payload，沒有讀原 BIN／canonical／新 opaque 資料，不編譯產品、不執行／模擬 RV32、不操作網路或硬體；`target_ready=false`。44 個實際命令均為 host tool version、synthetic compiler 或 static linker。先前成功的24命令未重跑，initializer補充另20命令。

## 已實測的唯一配置方式

第一組 C／C++ fixture 把 `[0,24)` 分成五個不重疊區間：新 `[0,4)`、舊 backing A `[4,12)`、新 `[12,16)`、舊 backing B `[16,20)`、新 `[20,24)`。只 append 三個差集 fragment；layout 明列五個 input section 的順序與地址 ASSERT。輸出只有24B union及另外原有4B guard。兩個舊 provider 的 OBJECT type／size／visibility 與原 view 保持；兩個新 provider 分別是 union offset0/size24、offset8/size10。所有12個 HI20／LO12 的語義 target、addend、anchor，以及舊函式 bytes／metadata保持。

新 provider 可以橫跨多個 input fragments。此時 standalone object 的 `st_size` 大於其 input section 已提供的尾部長度，不能宣稱 unit 已完整提供 view。必須等 coalesced ET_REL 後確認連續 backing、每個 provider 的實際 byte slice、type、size與relocations。原 input fragments 及舊 provider sizes仍保持。LD affected group mappings 必須改成明確合成順序；單純把新 mapping append在已消耗舊 sections 的腳本末尾不足以完成此事。

每個原位址只能選一個 backing，且選擇須逐 overlap byte/hash一致；若 overlap 涉及 relocation-bearing readonly table，另須保留其語義 relocation。部分覆蓋不能 discard 整個舊 section；不能以 zero padding補未准入 hole。兩個來源對同位址 byte 或 relocation 語義不一致時停止，不用優先序掩蓋衝突。

## 真實 discard 反例

Clang18允許在同一 TU 的末尾以 `.set old_provider,new_union+offset` 重定義已使用的 alias，舊 GLOBAL DEFAULT OBJECT 的 size/type也仍存在。ld.lld `-r` discard 舊 backing亦 exit0。然而舊 code 的 LOCAL backing reference（`old_user+16`，原 `backing_a+2`）在輸出中變成 **symbol index0／section0＋addend2**，真 target由 union offset6退化成 null+2。linker沒有報錯，named-global UND清單也沒有顯示這個匿名目標損壞。

因此輸出 symbol metadata、global alias正確、原code bytes相同、`-r`成功、strict仍拒絕另一個UND，都不足以證明 discard 正確。若仍選用 discard，須額外盤點整個 link的 local／section／anonymous symbols、每一個 reference site與addend，以及已保存的地址資料／semantic table；所有舊引用都必須有正確的新 target witness。不能只驗 GLOBAL provider name。差集方案直接保留舊 backing，可避免這個風險。

R77單一 dependency unit 的 metadata顯示28個已准入 data groups／978B／32providers，直接指向這些 backing 的14個 relocations在該unit都是 GLOBAL OBJECT references。這是有範圍的觀察，不能推成全 platform／memory／未來 closure沒有local或section引用。未讀這些 group 的內容，也未採新原payload。

## initializer 必須明示 source refactor

第二組合成 fixture 加入獨立 memory TU 的舊 initializer、NOBITS destination與未定義 stack top，以及8B semantic table。新 main union預先提供原 initializer的真 bytes與 `data_load` OBJECT；memory新source只刪去原 initializer asm block，剩餘 RAM與copy-consumer尾段逐byte保持。舊完整source與刪除片段的hash均保留，不能稱舊memory完整prefix保持。

兩語 static partial link確認：48B union只配置一次；`data_load` 是RO OBJECT/size4/union offset24，`data_start` 是NOBITS OBJECT/size4，RAM共12B，二者不混同。source load四個真bytes與原memory object一致，沒有fakezero。platform階段已真提供load symbol，memory階段只補RAM；所有22個 relocation（含兩個ADD32及兩個SUB32）、copy consumer的bytes與metadata保持。strict executable link仍因真正缺少 `missing_provider`／`stack_top`而失敗，沒有忽略或綁零。

這支持 parent提出的 R78實作形狀：保留R77memory完整preimage，明示移除 `.rodata.tsl9_init_image` definition；由新RO union在已證實的offset提供 `__tsl9_data_load`，保持OBJECT/136B與exact slice；`__tsl9_data_start` 仍是RAM destination的136B OBJECT。新pipeline應逐實際receipt確認37個晚綁＋1個prebound，而非悄悄沿用38個全晚綁的checker。舊RAM／BSS／reset references均應保持，strict拒絕仍存的真UND。將initializer提早提供不構成resident ROM／RAM0/4/8 provider或physical RAM／stack證明。

此處source refactor是必要且可接受的provenance轉換。若為保留舊memory prefix而留下兩個真 initializer allocation或重複強定義，會破壞唯一配置；合成負例實際遭duplicate symbol拒絕。R77既有 memory source位置由其retained receipt確認為 `src/target_runtime_memory.c`，136B initializer與35152B NOBITS只用既有metadata核對，未重開carrier或抽取initializer值。

## semantic table與反例

兩語補充 fixture 都保留原8B table的兩組 `R_RISCV_ADD32/SUB32` 與code-symbol targets。另一個負例把這8B換成完全相同的raw placeholder bytes、刪去四個semantic relocations：ld成功且RO bytes完全相同，但獨立relocation checker拒絕它。故 raw original table bytes不能取代relocated table provider；真RF overlap須按已保留ELF/tablemetadata逐entry覆核，不能憑區間或猜測種類處理。

其餘實際負例包含錯誤fragment順序（linker ASSERT拒絕）、保留重複fullunion（size ASSERT拒絕）、一個差集byte改動（linker可成功、content checker拒絕），以及兩組 strict final真UND拒絕。這些只是合成mechanism證據，不能證明新原資料已准入、provider ABI、heap/storage、實體MCU/PCB、BOOT或OTA。

`ld -r` 的合成地址ASSERT會成功，但輸出ET_REL section address實際仍是0；原位址關係是serialized section offsets與原始origin ledger，不是可執行image VMA/LMA。`evidence.json` 保存所有命令actual exit／loghash、source／artifact identities、providers及normalized relocations。`audit.py --verify` 只回讀封存；`build/`是generated scratch，六個non-build members封存後停止修改。
