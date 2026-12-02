# R59 code admission

先前opaque callback194EE／19512／19544改為只讀完整code，加直接ADC/delay helper。[14spans](callback-code.json)合978B/366ins，不含新initialized/identity/RF/version payload。Runtime完整檔只copy/hash及指定code比較。

沿用七個既有helper，六個新增hidden alias；不讀18CAA、1A7A0內容及其他先前protected bodies。public-ROM worker只讀已保存公開reference，不讀新target內容。無網路/upload/install、target execution/emulation、硬體/BLE/CAN/UART/SPI/Flash，未產final image或BIN。
