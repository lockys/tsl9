# 原硬體可燒錄狀態

**尚未產生可燒錄BIN；目標持續active。** rv32imac／ilp32 ET_REL部分連結、entry0與保留重定位不能證明實體MCU架構或映像布局。

| 層級 | 已確認 | 尚缺 |
| --- | --- | --- |
| 免打擾／A0 | 同源DA／RP／DR、host及RV32部分連結通過 | 必要consumer／設定事件、實體功能 |
| buffer／呼叫 | 真實C物件、直接C call、明示backend | 原stack／ROM ABI、pointer retention／所有權 |
| BLE | 8CFA同步queue copy與87C4通知靜態鏈 | 原生queue／consumer、實體ROM／radio／IRQ |
| 映像 | 固定BOOT與server V4.1.00唯讀證據 | 精確MCU／PCB／BOM／ROM、startup／linker／IRQ、完整記憶體與外設 |
| OTA | 既有本機模型與格式研究 | 原機接受、image metadata／完整性／恢復、實體測試授權 |

8CFA：length<=1039、slot0優先、handle match且非FFFE、ROM316==1後同步封裝55 7F command BE16length payload checksum8；queue2000B18C、stride1062、frame+6；ROM80(task,1)。ROM316不是通知函式。

87C4 event1/2：ROM184(handle)-3取low16，signed remaining>0，chunk=min(remaining,low16(MTU-3))；descriptor2000BDF8+8*slot，ROM296分配、ROM76copy、ROM316&1 gate、ROM212通知；成功更新cursor並post event，失敗ROM300與ROM88。原碼無MTU<3／zero-chunk拒絕，不擅自正規化。實體ROM prototype與成功buffer釋放尚未確認。詳見[指令證據](independent-reply/README.md)。

待使用者提供精確晶片／PCB，以及完整Runtime或保留原下層的混合策略；不猜Flash位置或製作冒稱可用的BIN。只做離線靜態研究及自製host測試。
