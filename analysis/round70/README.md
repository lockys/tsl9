# R70：原 Runtime 記憶體配置的 C/C++ 原生層

本輪將 reset 明確使用的 data／BSS 邊界做成有實際 section backing 的原生 storage。`target_runtime_memory.c` 使用 C11／C++17 translation unit 內的 RV32 assembler；136B initializer 由固定 V4.1.00 carrier 經 `.incbin` 原樣保留，不解析內容。這是 storage 與地址表示，沒有新增函式、ROM 成功 stub、啟用值或網路行為。

|項目|本輪結果|證據|
|---|---|---|
|來源與邊界|0x1A7E0..0x1A868 136B；RAM0x20004000..0x2000C950 35152B|[scope](SCOPE.md)、[address origins](address-origins.json)|
|RAM 分界|copy destination136B＋zero BSS35016B，單一 WA/SHT_NOBITS|產品 layout/runtime-memory.json、native receipt|
|綁定集合|36 RAM origin＋1 opaque source；34 BSS label均zero-size NOTYPE|[獨立 origin 核對](independent-memory-origins/README.md)|
|C／C++|ET_REL136508B，SHA73d51244abd4959b764a45139f1e825292c70a5a3d043e126fe7acd62511b226|memory-stage-c/cpp.json、實際 destination receipts|
|保留|284physical／328FUNC names／1830relocs／1441B舊RO；基底平台與原layout不變|[獨立 parent audit](native-stage-audit.json)|
|缺口|全層UND218→181；初始化地址義務41/80→8/10|[current frontier](current-init-frontier.json)|
|嚴格最終link|所有181真實UND仍致命，無executable/BIN|receipt內strict_diagnostic的實際log與SHA|
|Host|每語2540/0；native88／總97guard，fixture130rows不變|host-stage-c/cpp.json、實際destination receipts|

原始推導來自已保留 reset body0x183FE（GP、source、136B立即數、BSS end）、已編譯 ELF relocation 與 producer 的 original_target−addend；C／C++所有245筆 HI origin 一致。新實作只允許37個明列符號從UND改成section-relative D target，其餘relocation與函式bytes保持不變；data_load不能alias到RAM。實際函式／ROM ABI、alias物件extent與heap範圍仍未知。`__tsl9_stack_top`只有點0x20010000，不依數字gap推定可用stack。

原平台／code-only layout 的零writable section條件保留；只有新記憶體層允許唯一、精確35152B NOBITS區。linker script ADDR／SIZE assertions通過，但 `ld.lld -r` 仍將sh_addr序列化為0；這不是最終VMA／LMA。opaque initializer可能含沒有ELF relocation的未知pointer；原樣相同不證任意搬動安全，也不證resident ROM或provisioning。

本輪最初兩次stage檢查分別抓到 assembler `.set` 繼承OBJECT型別，以及 PowerShell 一元array經pipeline未展開的checker錯誤；已改用local NOTYPE base與顯式materialize array，未放寬型別／relocation條件。Python獨立比較確認全部1830筆只發生allowlisted U→D。早期失敗的暫存object只留workspace build，不是交付成果。

目的地driver最初把1830的預期relocation數字誤改成1880，因而在實際成功的舊layout-C receipt後中止；修正driver的預期數字後，逐檔核對已由exit0產生的六份receipt及其source/object SHA，再接續其餘五項。沒有重寫已完成的receipt、重編舊項目或放寬產品驗證條件；最終actual-verification逐job標示重用既有actual receipt。

獨立檢查涵蓋 [section設計條件](independent-memory-sections/README.md) 與新增實作審核（見同目錄implementation review）。各worker封包保留其當時phase，不能把stage審核當destination或硬體驗證。最終交付身份與實際job結果由上層round70-delivery.json與verification-local.json確認。

下一步先處理八個仍未解的初始化地址與resident provider契約；原BOOT root、MCU／PCB／晶振及OTA相容性仍需獨立證據。固定輸入是server V4.1.00，並非截圖V4.1.60的實機dump。所有操作離線，未執行target、模擬target、連線硬體或呼叫外部API。
