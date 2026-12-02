# R40 BLE入口與排程執行連接

R39 fresh audit確認229產品／86分析／8原生物件，前輪progress；goal active。沿8E82入口連到本輪9058 scheduler init、8FF8 runner、85C0 param wrapper，4本體186指令540B＋原13B唯讀AD。不是只加孤立helper；R36真caller會解析到新8E82，R38 register與runner/init共用slots。

19736（身分相關）、1986A、12388、173BC與87C4／85E2回呼保持明確unknown；不進入其body。新增__ble_state與__ble_service_callbacks只留UND，不猜配置或19A94表長度。13B AD真const重建並單獨驗RO section/bytes/no relocation。

先兩語RED四本體實際fail，再GREEN及第11物件platform，6directcalls與10HI/LO pairs驗original target/type/rd/role、same anchor。保留舊110函式／vector、分工獨立init與runner契約／目的地重驗／封存。

全程offline只靜態分析/自寫碼編譯/ELF，不target執行／模擬、網路或BLE/CAN/UART/Flash/硬體。UID/VIN、19736/18CAA、935C下游、13E6A及13EFC/13F00皆不分析。ROM、MCU、data/stack、final link及OTA仍未證，不稱可燒錄BIN。
