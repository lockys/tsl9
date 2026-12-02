# R37：補上三個實際初始化 callee

本輪從 Runtime 922E 的既有呼叫逐項往下重建：9A20、19490、9E66 三個缺口由真正本體取代，四個 RCC helper 同時完成。C11／C++17 原生來源均用可讀 inline assembly 保留 incidental register side effects；沒有嵌入整個原 BIN、dummy callee 或猜測配置。固定來源 Runtime V4.1.00 SHA256 `32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc`，不是原機 V4.1.60 dump。

| 原範圍 | 意義／證據 | 覆蓋 |
| --- | --- | --- |
| 9A20..9AB0 | CSR800 clear 0x88 → 六個具名 helper → 六筆 IRQ 控制寫入 → CSR800 set 0x88；未保存原 CSR | 46 指令／144B |
| 18E78..18E96 | 40021018 W32 fresh read→OR／AND→write | 12 指令／30B |
| 18E96..18EB4 | 4002101C W32 fresh read→OR／AND→write | 12 指令／30B |
| 18EB4..18ED2 | 4002100C W32 fresh read→OR／AND→write | 12 指令／30B |
| 18ED2..18EF0 | 40021010 W32 fresh read→OR／AND→write | 12 指令／30B |
| 19490..194B8 | GP+112 W32 DIVU 8000000，低8位先 SB GP+382，再乘1000／SH GP+380；GP+383不寫 | 11 指令／40B |
| 9E66..9E8E | W32 40003000=5555、+4=3、+8=1500，再 base=AAAA、base=CCCC（十六進位 key） | 15 指令／40B |

四個 helper 的兩條路徑完整覆蓋，包括第一個 RET 後的清除路徑；a1 任意非零是 OR 路徑、零是 AND NOT 路徑。a0 保留實際寫入值。9A20 末端 IRQ 寫入順序為 SB E000E42D=0、SW E000E104=0x2000、SB E000E424=0x20、SW E000E104=0x10、SB E000E427=0x30、SW E000E104=0x80，沒有讀回。不可將 clear／set CSR 改成恢復 saved state。

本體與呼叫證據在 [native-specs.json](native-specs.json)；[原生程式](../../experiments/tsl9-contract-model/src/target_board_init.c)的 C API 用 header asm alias 維持 R36 三個 caller symbol 的連結身分。歷史符號名稱仍含 unported，但 ELF 已定義它們，不是絕對位址 alias、跳原碼或 stub。四個 helper 是實際私有函式。

[獨立 clock／IRQ 審查](independent-clock/contract.md)與[獨立 delay／watchdog 審查](independent-watchdog/README.md)各自重讀 raw／canonical／fresh r2；分別建立 RED／GREEN 及 native ELF 證據，不以 parent 綠燈取代獨立來源。

真正 RED：兩語各 7 本體 mismatch，實際 exit1；[凍結來源](red-snapshot/src/target_board_init.c)與 [C](red-c.json)／[C++](red-cpp.json) 收據保留。GREEN unit 各 2476B（SHA256 3936fdcb5548b0d91781c6c2a13d18df2a3407d7d6c3c89722f5f40d04b8d559），3 公開定義、0 UND、6 R_RISCV_JAL。七函式非 relocation bytes 全相同；六個 JAL 另驗原始 target／rd=ra／compiled relocation 指向實際 helper。

八物件 platform C／C++ 23548／23668B，17 公開定義、27 UND、171 relocation；27 UND=8 layout/data＋19未移植 callee。本輪只關閉三個實際缺口；其餘初始化／功能不可猜測或接不相容 host model ABI。保留 R36 原86函式逐 byte與向量328B／62 pointer map。詳細本機實測在 [staging](verification-staging.json) 與 [目的地](destination-verification.json)；178 個 body checks 是兩語各 7 unit＋82 platform 核對，不是原 BIN 總覆蓋率。

候選 RCC／watchdog 解讀、原 GP data 覆蓋均不是實體硬體證據。19490 輸入仍是當時 GP+112 的 fresh read；18588 與它之間的其他 init 可能改變資料，不假定固定主頻或 timeout。參見[必要條件](native-target-status.md)。沒有 final executable／原機 BIN／OTA 驗證；沒有執行、模擬、網路或硬體操作。
