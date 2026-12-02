# R27：獨立 DA／RP binder 與 RV32 部分連結審查

[精確測試與編譯收據](receipts.json) 記錄來源、測試、編譯器、連結器、EXE、各 object 與 bundle 的 SHA-256，以及全部編譯 flags／命令。本審查未改產品來源，也未修改先前封存的 independent-reply／independent-packet。只編譯及執行自行重建的 host fixture；原 BIN 未執行或 emulate，沒有網路、BLE、CAN、Flash 或硬體操作。

## 已驗證結果

獨立 [fixture](test_independent_binder.c) 由 [verify.ps1](verify.ps1) 編譯，C11 與 C++17 **各 9 組、958 checks、零失敗**。測試不是從主 suite 複製：使用自己的 context fixture、合成 RAM／handle7、ROM providers、metadata 與借用 buffer，檢查以下契約。

- `13B5C` 先寫 GP+344，再經 DA 的 native identity13160 → DR binder → RP，實際產生同步 `8CFA` reply request；上游 core.call 不收到 native13160。
- 直接13160與DA間接呼叫都使用 caller-owned scratch+8 的76-byte frame，provider 在 callback 內同步複製，沒有保留借用 pointer。
- RP 的 incidental scalar／OUT provider poison 值不被捏造成 native13160 return。成功路徑的 `da_scalar` 保持 value0／known0；外部 ROM80 與延後 schedule 的 value／partial-known metadata 則原樣保留。
- RP HALT／TRANSFER 在 metadata copy、zero-frame partial effect 與 reply 邊界停止；保留 DA 已寫的 GP+344 及已發生的 OUT bytes/masks，沒有回滾或 fallback。DR 使用更深的 RP site／address／needed-mask 診斷，DA 自己仍保留外層 callsite。
- missing invoke／reply、缺少 memory_effects=1、未知 read mask 與不足84-byte scratch 均停止，不當作成功。TRANSFER sticky 不再執行後續 provider。HALT 後新 activation 可重新分析。
- authorized report branch 使用相同 read/context 與明示 ROM96 provider；unknown metadata mask 可流至 reply，不被填成全已知。

初次 fixture 有一項自身 oracle 錯誤：把 DA 的非 MMIO native boundary_address 預期成13160。來源 DA 刻意對該欄記0；修正 fixture 後雙語全過，產品來源未為此更動。收據保存這項修正說明，沒有把它報成產品缺陷。

## 真實 RV32 call 與 ELF 界線

[獨立 native verifier](verify_native.py) 使用本機 NDK Clang／ld.lld，對 DA、RP、DR 分別編譯，再執行 `ld.lld -r`：

|語言|bundle bytes|bundle SHA-256|
|---|---:|---|
|C11|15528|`e20d8f76125c284d532dff9caae7193ab1036b7b6f7ccccec187e98c100b6980`|
|C++17|16708|`8e2fc1e98fd8b9b57e2c84b0b337c71646bc93b5378b2ff3e6af115b4cc5e97d`|

兩者皆 ELF32 little-endian RISC-V ET_REL、entry0；有8個 unmangled C ABI function exports：da_init、da_recognizes、da_run、da_run_pair、rp_init、rp_run_a0、dr_init、dr_run_pair；零 named undefined symbol、零 writable allocated section、19個 relocation 全部指向已定義符號。

獨立 parser 同時確認 DR object 對 da_init／rp_init／da_run_pair／rp_run_a0 存在真正 call relocation，並核對對應機器碼為 AUIPC／JALR pair。部分連結後 rp_run_a0 relocation 指向已定義 symbol。這證明 C call chain 已納入同一 bundle，並非只有 host TA 把兩段模型接起。

`-r` 仍保留 relocation，是**部分連結**。zero-undefined 只涵蓋這三個 object；providers 是 caller 填入的 function pointers，因此不會列作 ELF undefined，仍需另外驗證 ROM/MMIO/schedule/reply 行為。這不是完整 executable、最終 address placement、ROM ABI、startup／IRQ、實體 transport 或可燒錄 BIN 的證明。

## Source review 結論與前置條件

本選定 scope 未發現阻斷項。DR 的13160分支直接呼 rp_run_a0，沒有 numeric native pointer cast；其他 primitives 回傳上游明示結果，RP 非返回不觸發 fallback。shared_read／shared_write／packet providers 都把同一 core.context 傳回，未引入第二份 native RAM。

依 dnd_report.h 的明示 contract，backend table、machine 與 caller-owned storage 必須維持 stable lifetime；呼叫同步且不可重入，provider 不能在 run 返回後持有 scratch pointers。本次測試驗證有效 contract 內的 prefix、buffer 與 flow；沒有宣稱非重入是實體 scheduler 已證實的性質。之後仍要驗證原板 RAM／ROM／中斷／連結位置與原 OTA 的 image 接受條件。
