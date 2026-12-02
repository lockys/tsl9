# 新 relative32 與舊 gate 的範圍問題

`original-cli-attempt.json`、stdout/stderr是實際未修改的完整CLI結果：child exit1，錯誤 `All inherited relative32 records retained`。Spec固定SHA256 `7cf784bcca2c2b92187b900e3c37cdd8e8e477b7090ae9e1010b738b9a56e448`，原 verifier SHA256仍為 `53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe`。

舊 `anchor_check_inherited_relative` 對整個merged ELF取所有ADD32/SUB32，卻只准舊534組；同一main又要求baseline仍為534。這輪新增5組正式relative32，不能假改baseline數量、移除新增pair或改成raw來通過。

新的 `verify-gatt-ingress-extension.py` 是明確不同的驗證入口。它先對新增表的全部10筆以section/offset/type/target/addend的Counter精確核對，再將其餘所有紀錄（含舊1068筆relative records）交原gate；不忽略多餘、缺漏或抵消pair。其餘原main保持，最後另核existing原7word固定表的actual object/witness、原bytes、真191B OBJECT、原VA及目標指令邊界。

Adapted成功收據與underlying report分開保留，收據有adapter source hash、分區檢查與fixed-table檢查。這不表示未修改原CLI已通過，也不表示原VA限定表可任意重定位；更不是可燒錄BIN或原硬體/ROM證明。獨立審查會對相同檢查套用實際ELF負例。
