# 直接C呼叫、RAM與provider合約

RTB_API_VERSION=1、BT_API_VERSION=1。RTB嵌入DR／BT並持有穩定backend表，所有read/write/report/transport effects使用同一core.context。RP reply直接呼bt_build，沒有外部opaque8CFA fallback，也不把原VA cast成可執行指標。

Caller持有RTB machine、外部backend與RP84-byte scratch／8-byte dependency及known sidecars，位址需保持穩定。同步、不可重入；providers不可保留borrowed scratch pointer。Builder只快照view descriptor，來源bytes在header後逐byte讀取；mapped source由authoritative backend存取，borrowed source可alias相同RAM。短view到實際用到才HALT，保留已寫prefix。

Numeric SRAM／ROM／callback地址是原機邏輯身份。真正target backend必須證明實體mapping、寬度、ROM ABI與所有權；沒有自動取得實體RAM。ROM76 RETURNED需memory_effects=1；這是provider明示完成合約，非獨立硬體證明。未知payload可傳遞known mask，checksum以carry集合保守傳播，沒有將unknown填成已知。

ROM296回值先value/known寫descriptor+4再判branch；未知pointer不會在store之前被丟棄。ROM212只提交descriptor，成功路徑原碼無顯式free；ROM留存、分配範圍、回收與無線完成仍未知。callback19A78與ROM420/424僅保留明示operands，尚未轉成新linked callbacks。

HALT／TRANSFER保留partial prefix與深層site/address/needed mask；RTB的TRANSFER禁止後續activation。BT保留正常raw scalar，RP丟棄incidental scalar，DA task remainder仍由DA本體定義。

部分連結0undefined只涵蓋15個C ABI exports與39個已定義重定位；function-pointer providers不會列為undefined。不是startup／IRQ／ROM／OTA證據。[原機條件](native-target-status.md)仍適用。
