# 下一階段的契約

1. 保留 `__tsl9v4160_address_901a` 真UND；已保存的同VA條件片段，不證ROM40080會以函式呼叫它。
   已知的35個callback registration／slot load／9058 consumer可以沿新native片段繼續分析，
   但任意runtime callback目標、callee保存暫存器及參數ABI仍有未知。
2. 其餘假定code入口只保留診斷，沒有新增actual direct／relative／consumer證據時不擅升FUNC。
3. 六項opaque資料基址仍無原機callee有限讀域；`1A0DC`、`19E08`、`1AB34` 的獨立carrier
   不能向前擴成 `1A0D8`、`19DFC`、`1AB1C` 物件。
4. 128B GP initializer沒有直接16-target LE32 literal，不代表未知resident低RAM沒有安裝或轉碼。
   原ROM table/body及低RAM初始化、機器／BOOT／IRQ／stack／OTA仍需各自證據。
5. `1A078`、`1AAE8`、`1AB48` 的首次讀取缺口和 BF88 opaque state writer 維持前輪結論。
   不補零、不借其他版本、不將讀後mask當首次讀取前界限。

維持離線分析；不要求使用者再次讀晶片印字。下一輪使用最終本輪 actual receipts，
不把候選ABI、numeric witness或host model當作可刷原硬體的BIN。
