# 完整韌體仍未成立

R32只增加兩個原生中斷入口，完成的是特定原指令／編譯body對照；沒有產生final ELF／BIN或完整vector table。IRQ unit的2exports及0UND／relocations代表沒有額外直接link依賴，**不代表RAM callback已初始化或實體IRQ可用**。

platform包含reset、時鐘及BB／LLE：6defined exports，21relocs，保留8個同前未解析symbols：__tsl9_data_load、__tsl9_data_start、__tsl9_data_end、__tsl9_bss_start、__tsl9_bss_end、__tsl9_vector_table、__tsl9_runtime_entry、__tsl9_rom_entry。沒有dummy main/vector或default address補洞。

後續仍須完成真實memory／section布局、其他IRQ及完整vector、必要初始化與功能、physical MCU／ROM身份及ABI、callback安裝／指標有效性、整體stack／IRQ優先權與巢狀、boot/root-loader／metadata／更新接受條件。ROM入口40000、gp20004000與sp20010000等只是固定target已有證據；不能拿候選SDK宣稱實機兼容。

LLE軟體frame128B與R31 clock正常同步保守call-sum192B各有證據，但未包含ROM IRQ callback、硬體自動stack、其他IRQ或多層nesting，因此不能加總後稱為whole-program worst-case。Byte equality也不證明新版完整image的時序、配置或掉電恢復。

現有來源server V4.1.00，不等於使用者V4.1.60裝置dump。本輪無網路、原程式執行／模擬、實體BLE／CAN／UART／Flash或OTA驗證。
