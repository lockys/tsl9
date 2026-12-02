# R81 仍未具備原機燒錄條件

已接回的stack_top只有原始初始SP地址expectation，未配置stack，未證明原硬體RAM或stack有效。目前只有C/C++離線靜態產物；沒有可經原藍牙OTA燒錄的BIN。

| 條件 | 證據狀態 |
|---|---|
| 初始SP數值 | 原18406／1840A指令解出20010000；NOTYPE／ABS／size0，不是storage。 |
| 實體stack／IRQ／RAM | 仍未證；14000B地址差不能當保留stack。 |
| 19D10 | 4096B raw-U8域仍缺272B；來源回應完整，缺口非extractor裁切；嚴格UND。 |
| ROM entry | 原18484 JAL x0→40000，實體ROM身分／code provider／ABI／callability未知；嚴格UND。 |
| ROOT／硬體 | BOOT原載體只1000..4000，未含0000..0FFF；MCU／PCB／晶振與RAM0/4/8仍未辨識。 |
| 最終BIN／OTA | 最終VMA/LMA、映像容器／校驗與原機相容尚未證。 |
| 其他原始來源 | APK只查成員metadata；巢狀內容與updater未讀部分仍未知，不能作全域不存在結論。 |

下列兩項仍必須使嚴格最終連結失敗：

```
__tsl9_opaque_address_19d10
__tsl9_rom_entry
```

現有證據固定為V4.1.00，並非截圖V4.1.60。先前硬體證據請求仍待補齊；所有來源與封存保持。全程離線，未操作硬體，未執行或模擬原始／重建目標。
