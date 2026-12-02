# R34：RTC候選IRQ與helper最小閉合鏈

[fresh靜態證據](static-evidence.json)逐項核對raw Runtime／canonical／r2：五個完整函式或tail thunk共23條、78B。原指定18FEA只是一條跳轉，所需18FD6共用tail已先回報並明列；沒有其他未知callee。[結構化契約](contract.json)區分已確認指令效果、SDK候選名稱與未知條件。[auditor](audit_static.py)沒有執行原BIN、模型、網路或硬體。

| 範圍（end exclusive） | bytes／instructions | 已確認效果 |
|---|---:|---|
| 19928..19944 | 28／8 | GP+392寫32-bit 1；依序三個JAL；mret |
| 18BDA..18BE4 | 10／3 | 將原a0直接W32至40010414，ret |
| 18FEA..18FEE | 4／1 | J x0至18FD6，保留既有ra |
| 18FD6..18FEA | 20／6 | LHU40002804，a0=read&~input，SH同址，ret |
| 18FC6..18FD6 | 16／5 | fresh LHU40002804，直到mask0x20（bit5）非零，ret |

IRQ先將a0設0x20000再呼18BDA，所以第一個helper直接寫入40010414值0x20000，沒有本地read／modify。再將a0設0x2，呼18FEA跳至18FD6，對40002804做一次16-bit read／clear mask0x2（bit1）／write；最後18FC6才輪詢同址mask0x20（bit5）。順序不可改成先等待或合併為32-bit存取。poll沒有native timeout、也不寫該MMIO；若重建host模型，有限provider應以HALT表達分析邊界，不能捏造原機成功返回。

18FD6會改a0為清後的U16值，而非自造status0；a4為那次原read，a5為0x40003000。18FC6保留a0，正常return時a4=0x40003000、a5=0x20。IRQ最後ra為最後JAL續點（原19940，新image應是symbolic continuation）；沒有本地stack frame、register save或null guard。它與BB一樣依賴原core／PFIC的硬體context條件，不能以一般C interrupt attribute代換並宣稱等價。

cached官方候選header hardware/wch-ch32v20x.h已pin SHA `f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b`、commit `baef0054588f4826548429ff4e7a9257d752ef2f`。其RTCAlarm_IRQn=57，而raw向量word57確指19928；RTC_IRQn另為19。因此可稱「RTC Alarm候選」，不把原碼名稱直接當物理板級證明。

同一header的EXTI_BASE0x40010400／INTFR+0x14及line17 mask0x20000，RTC_BASE0x40002800／U16 CTLRL+0x4、ALRF0x2／RTOFF0x20，與數值存取相符。尚未快取rtc.c／exti.c，不能把未讀函式名稱／原型說成已證實；也未以C模型結果取代原碼。GP+392的消費者與用途未追查，只能暫推為軟體latch。

保留未知項目：物理MCU／ROM身份、硬體自動保存狀態、IRQ routing／nesting、RTC時脈與真實旗標副作用、GP RAM ownership、完整stack／runtime context，以及實體燒錄相容性。本次不讀13E6A body或13EFC／13F00秘密，也不執行任何MMIO／原BIN。

原產品基線R33／199files、manifest13e8b861de630d2e1f17e6107bef7638885319a1191a0aee801006b0252e905f在靜態查核前後未變。待新API後再做獨立C／C++ compile-only及ELF／relocation驗證，現階段不宣稱已實作或已能燒錄。

以上為實作前靜態分析記錄。新API的獨立compiled RED／GREEN及五元件platform proof現已完成，見[最終驗證](verification.md)。物理ABI與可燒錄性仍未確認。
