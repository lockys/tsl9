# R77 lookup backing：獨立 stage 審查

本包只審查已明示准入的 `19B70..19D20` 432 bytes 編譯資料及它對既有 native 結構的影響，與已封存的四個 descriptor 研究分開。兩個 provider 是同一 RO backing 的有界 view：`__tsl9_opaque_address_19b70` offset0／416B；`__tsl9_opaque_address_19cb0` offset320／112B。兩 view 重疊96B，union432B，不是兩塊獨立配置，也不證明原始 object extent。

`audit.py` 僅讀 retained capture／scope／proof metadata、C/H/PS／layout metadata，以及已生成的 C/C++ ELF。它不開原 BIN、carrier、descriptor、identity 或 ROM；不重跑任何 compiler／linker／native producer，不執行或模擬 RV32，不操作網路與硬體。新准入432B只在記憶體中計算 group/view hash，不列印資料值。

完成的結果以 `evidence.json` 的 `complete` 欄位與各 stage 記錄為準。checker 要求 C/C++ unit 新增恰一個 `.rodata.tsl9_ro_window_19b70`、432B、alloc/read-only，兩個 `GLOBAL DEFAULT STT_OBJECT` 分別保持上述 offset/size；group 沒有 relocation，hash 與 capture 一致。也要求舊函式名稱、大小、binding、visibility、全部 compiled bytes、舊 RO，以及 relocation 的位置／種類／symbol／addend 不變；只有這兩個 UND 可成為 defined OBJECT，`19D10` 必須仍為 UND。

完整 review 另檢查 unit／platform／code-only layout／memory-layer 的兩語 receipts 與實際 ELF，不拿 receipt 內的 PASS 代替解析。預期計數需由實際結果確認：618 physical／707 FUNC names／403 public FUNC／89 hidden FUNC／4591 relocs；platform與layout有33 public OBJECT、49UND；memory另有原有的 `__tsl9_data_load`／`__tsl9_data_start`，合35 public OBJECT、11UND。memory layer 原38 bindings與35152B NOBITS保持，未知 stack_top保留，strict final仍須拒絕11個真UND。opaque136B initializer只核既有 producer metadata與 artifact identity，不抽取其內容或新推型別／指標有效性。

source 審查綁定 R76 prior-product 的 `target_dependency_closure.c` 完整1082150B prefix，以及新 stage source 的實際 append。parent compiler receipt 中指向原 BIN 的 hash 僅列作 producer 記錄，沒有藉 source guard 重開原 BIN。其他可讀 C/H/PS／layout inputs 逐檔核對實際 hash。

此包是 **R77 staged-native** 證據，未宣稱目的地產品已驗證或已發布。這次資料 backing 不能證明 lookup 不變量在任意 alias／外部 provider／硬體效果下成立，不能補出 descriptor／ROM ABI、heap、stack、PCB、BOOT 或 OTA 的實機證明。`target_ready=false`，仍不產可燒錄 BIN。

`audit.py --verify` 只回讀封存 member/input hashes。有限反例只檢查一個 admitted data byte 改動、provider offset／type 錯誤，以及把 overlapping views 當獨立物件的錯誤；沒有 target 行為測試。封存後停止修改本包四個檔案。
