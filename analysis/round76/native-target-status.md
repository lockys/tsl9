# 原硬體與可燒錄條件

**尚無可藍牙OTA燒錄BIN。** 目前產物是ET_REL靜態object與C/C++寄存器ABI重建；linker保留全部真實錯誤，沒有產生最終firmware。

已確認：37個新增程式本體的非重定位位元、88個直接轉移、85組PC配對及68個內部分支一致；30個資料view以原有限範圍546B供應，讀取／請求合計545B＋1B數值基底。原581個函式、2477B RO、38個RAM bindings與136B opaque initializer保持。這些是原BIN及編譯器靜態結果，不是硬體執行證據。

剩11個資料／descriptor名稱：`__tsl9_ble_const_19a78`、`__tsl9_ble_event_ro_1a2d0`、`__tsl9_ble_event_ro_1a300`、`__tsl9_ble_event_ro_1a30c`、`__tsl9_ble_service_callbacks`、`__tsl9_opaque_address_19b70`、`__tsl9_opaque_address_19cb0`、`__tsl9_opaque_address_19d10`、`__tsl9_opaque_address_1a18c`、`__tsl9_opaque_address_1a7c8`、`__tsl9_rf_queue_lookup`。另有library/root入口及stack，共13個memory UND。不得以0值、猜測extent、或忽略undefined來補齊。

狀態查表有首讀後才mask/modulo的路徑；post-read mask不能證明first-index有界。19B70原始U8 bound可能416B；19CB0實際偏移16..111；19D10不能只看6×16而忽略原U8 row可能4096B。descriptor的結構、callback ABI與ROM版本需要獨立證明。

快取WCH BLE header V1.40（2024-01-02，SHA `fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e`）只提供候選ABI：library flash base0x40000，jump table base+0x34，memcmp JT2/0x4003C為BOOL、TRUE相同，並非libc的zero-equal；memcpy JT6/0x4004C；19A94候選GATTServApp_RegisterService的a2是key size，不是資料長度；1A300/1A30C候選是CentralStartDevice。header提到library `.hex`，不能因此宣稱實體ROM或MCU型號已確認。

原18484 tail指向0x40000；18406/1840A設定SP候選0x20010000。library header的16K DATA、重建application RAM起點0x20004000與35152B NOBITS僅為分層配置模型；RAM0/4/8真實存在、記憶體別名、stack安全及IRQ ABI仍未證明。

後續需保持證據順序：實體MCU/PCB/晶振識別、合法取得的完整BOOT或root、實際library/ROM版本與ABI、所有必要descriptor/狀態查表邊界、RAM/IRQ/stack與最終flash配置，最後才是原OTA封裝、校驗、進入BOOT及接受條件。重建前先整理證據，不宣稱完整還原原始碼。固定原BIN為V4.1.00，尚未證明與原機V4.1.60等同。
