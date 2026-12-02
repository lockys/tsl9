# 原生呼叫與資料生命週期

DA_EFFECTS_API_VERSION=2、RP_API_VERSION=2、DR_API_VERSION=1。DR將DA_NATIVE13160直接C呼叫rp_run_a0；其他primitive使用同一core.context與明示backend。不把原VA轉成函式指標。

Caller持有scratch84 bytes、dependency8 bytes及known sidecars。frame在scratch+8、長76 bytes；GD adapter直接借用自身陣列及RAM，沒有第二份native RAM。machine及backend表需保持存活、位址穩定；同步、不可重入，provider回傳後不可保留borrowed pointer。

OUT邏輯argument0維持value0／known0，typed buffer獨立傳遞。RETURNED＋memory_effects=1是provider明示合約，非物理ROM證據；ROM72另核對全已知0，ROM76不能僅因初值相同便推定完成。HALT／TRANSFER保留partial prefix及深層site／address／needed-mask；TRANSFER sticky。

13160不暴露incidental scalar；成功維持unknown。外部schedule／ROM的partial-known scalar原樣傳遞；缺provider或RP失敗不fallback。本輪reply是typed同步8CFA request，原wrapper同步copy後返回、未保留原source；原生queue／87C4尚未移植／實機驗證。

[packet／GD審查](independent-packet/final-review.md)、[binder審查](binder-review/README.md)與[原機限制](native-target-status.md)提供證據。部分連結的0undefined不代表function-pointer providers已完成。
