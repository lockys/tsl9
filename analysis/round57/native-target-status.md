# R57 原機／BIN 條件

**尚無可經原藍牙 OTA 寫入原硬體的重建 BIN。** 本輪新增的是 C/C++ 離線記憶體解析與證據，不是 firmware 執行層新增函式；不能以 host tests、靜態 decoder 或 ET_REL 成功取代實體相容性。

| 條件 | 已確認 | 尚缺 |
|---|---|---|
| 目標身分 | 固定 server Runtime／BOOT V4.1.00 的 hash | 原機 V4.1.60 dump、MCU／PCB／ROM／實體容量 |
| 執行層 | 保持 R56 26物件、258實體函式，118UND | 下游完整行為與 code/data/provider 的真正閉合 |
| GP | 原 reset 設 20004000；現有兩 ELF 只有 reset 寫GP | ROM與未重建callee保持GP、實際呼叫／中斷ABI |
| reset/layout | 原 copy/zero/GP/SP/vector 數值、Runtime/BOOT分類差異 | 新映像 VMA/LMA／GP／SP／vector／stack與真實容量 |
| 指標 provider | GP384、RAM0、RAM4 的局部 load/call 鏈 | 寫入者、有效目標、時序、initialized relocation、callability |
| ROM | 30數值slot及來源鏈；原入口handoff40000 | 實際slot內容、語義、參數單位、ABI與可用性 |
| 更新 | 既有離線 OTA 格式／流程研究保留 | 新映像BOOT接受、擦寫邊界、啟動與原硬體功能證據 |

先核清 provider 寫入／建立時序，再決定具有證據的 memory/linker 配置。只把 118 UND 指到數值、補 dummy 或建立最小 storage，不會證明完整替代韌體。完整替換／保留原 ROM/BOOT 的混合映像方案仍未定；本輪沒有擅自選擇、產生 linker 綁定或擴大原始讀取範圍。

原 reset 寫 MEPC 後 JAL x0 到 ROM40000，後續靜態 MRET 片段不能單獨證明真實啟動必經該 MRET。已重建 context restore 的 slot8是tp、slot12是t0；不能誤稱它恢復GP。IRQ vector、priority、stack最壞深度、現場保存仍需實體平台證據。

對 C91C 的 raw52，僅存引數與條件式 byte-unit 端點；RAM8僅合成負向測試，不是觀察到的 provider／reservation。初始化覆蓋、numeric coincidence、ROM角色推論與實際 allocation／provider 明確分開。

所有本輪工具僅在本機處理整數、來源、已存在 ELF 與 metadata；沒有 target execution/emulation、網路、硬體、OTA、BIN 或 ET_EXEC。目標仍 active，尚未達成可燒錄條件。
