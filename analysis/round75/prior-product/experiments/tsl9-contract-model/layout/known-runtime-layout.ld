/* Known V4.1.00 code/RO only. No identity values, ROM/data providers or unknown-gap fill.
 * ld -r ADDR assertions do not serialize final VMA/LMA: ET_REL sh_addr stays0. */
SECTIONS {
 .tsl9_code_00008000 0x8000 : {
  KEEP(*(.text.tsl9_image_entry))
 }
 .tsl9_ro_00008038 0x8038 : {
  KEEP(*(.tsl9_vectors))
 }
 .tsl9_code_00008180 0x8180 : {
  KEEP(*(.text.tsl9_entry_main_8180))
 }
 .tsl9_code_000081aa 0x81aa : {
  KEEP(*(.text.tsl9_rf_flag_81aa))
 }
 .tsl9_code_000081b0 0x81b0 : {
  KEEP(*(.text.tsl9_periph_clock_81b0))
 }
 .tsl9_code_00008202 0x8202 : {
  KEEP(*(.text.tsl9_runtime_unported_8202))
 }
 .tsl9_code_00008214 0x8214 : {
  KEEP(*(.text.tsl9_tx_gate_8214))
 }
 .tsl9_code_00008282 0x8282 : {
  KEEP(*(.text.tsl9_control_limit_8282))
 }
 .tsl9_code_00008294 0x8294 : {
  KEEP(*(.text.tsl9_dispatch_mode_8294))
 }
 .tsl9_code_0000829e 0x829e : {
  KEEP(*(.text.tsl9_runtime_unported_829e))
 }
 .tsl9_code_000082c8 0x82c8 : {
  KEEP(*(.text.tsl9_runtime_unported_82c8))
 }
 .tsl9_code_00008386 0x8386 : {
  KEEP(*(.text.tsl9_runtime_unported_8386))
 }
 .tsl9_code_0000843a 0x843a : {
  KEEP(*(.text.tsl9_rf_enabled_843a))
 }
 .tsl9_code_00008440 0x8440 : {
  KEEP(*(.text.tsl9_context_restore_irq))
 }
 .tsl9_code_00008490 0x8490 : {
  KEEP(*(.text.tsl9_ble_lle))
 }
 .tsl9_code_00008518 0x8518 : {
  KEEP(*(.text.tsl9_tx_memset_8518))
 }
 .tsl9_code_000085c0 0x85c0 : {
  KEEP(*(.text.tsl9_ble_param_85c0))
 }
 .tsl9_code_000085e2 0x85e2 : {
  KEEP(*(.text.tsl9_runtime_unported_85e2))
 }
 .tsl9_code_00008cfa 0x8cfa : {
  KEEP(*(.text.tsl9_ble_frame_8cfa))
 }
 .tsl9_code_00008e82 0x8e82 : {
  KEEP(*(.text.tsl9_runtime_unported_8e82))
 }
 .tsl9_code_00008fe6 0x8fe6 : {
  KEEP(*(.text.__tsl9_runtime_entry))
 }
 .tsl9_code_00008ff8 0x8ff8 : {
  KEEP(*(.text.tsl9_ble_scheduler_event_8ff8))
 }
 .tsl9_code_00009058 0x9058 : {
  KEEP(*(.text.tsl9_ble_scheduler_init_9058))
 }
 .tsl9_code_0000908e 0x908e : {
  KEEP(*(.text.tsl9_scheduler_cancel_908e))
 }
 .tsl9_code_00009102 0x9102 : {
  KEEP(*(.text.tsl9_sgpio_register_9102))
 }
 .tsl9_code_0000922e 0x922e : {
  KEEP(*(.text.tsl9_entry_init_922e))
 }
 .tsl9_code_0000926e 0x926e : {
  KEEP(*(.text.tsl9_init_check_transform_926e))
 }
 .tsl9_code_00009298 0x9298 : {
  KEEP(*(.text.tsl9_init_check_identifier_9298))
 }
 .tsl9_code_00009312 0x9312 : {
  KEEP(*(.text.tsl9_init_check_value_9312))
 }
 .tsl9_code_0000935c 0x935c : {
  KEEP(*(.text.tsl9_runtime_unported_935c))
 }
 .tsl9_code_00009388 0x9388 : {
  KEEP(*(.text.tsl9_timer_start_9388))
 }
 .tsl9_code_000093cc 0x93cc : {
  KEEP(*(.text.tsl9_periph_timer_stop_93cc))
 }
 .tsl9_code_000093ee 0x93ee : {
  KEEP(*(.text.tsl9_timer_prepare_93ee))
 }
 .tsl9_code_00009432 0x9432 : {
  KEEP(*(.text.tsl9_runtime_unported_9432))
 }
 .tsl9_code_000094e6 0x94e6 : {
  KEEP(*(.text.tsl9_event_reference_94e6))
 }
 .tsl9_code_000095ec 0x95ec : {
  KEEP(*(.text.tsl9_event_reference_95ec))
 }
 .tsl9_code_00009770 0x9770 : {
  KEEP(*(.text.tsl9_timer_mode_9770))
 }
 .tsl9_code_0000977c 0x977c : {
  KEEP(*(.text.tsl9_timer3_irq))
 }
 .tsl9_code_00009936 0x9936 : {
  KEEP(*(.text.tsl9_runtime_unported_9936))
 }
 .tsl9_code_00009a02 0x9a02 : {
  KEEP(*(.text.tsl9_sgpio_pin_init_9a02))
 }
 .tsl9_code_00009a20 0x9a20 : {
  KEEP(*(.text.tsl9_runtime_unported_9a20))
 }
 .tsl9_code_00009ab0 0x9ab0 : {
  KEEP(*(.text.tsl9_sgpio_expire_9ab0))
 }
 .tsl9_code_00009ace 0x9ace : {
  KEEP(*(.text.tsl9_sgpio_idle_9ace))
 }
 .tsl9_code_00009b14 0x9b14 : {
  KEEP(*(.text.tsl9_runtime_unported_9b14))
 }
 .tsl9_code_00009b2c 0x9b2c : {
  KEEP(*(.text.tsl9_runtime_unported_9b2c))
 }
 .tsl9_code_00009b6c 0x9b6c : {
  KEEP(*(.text.tsl9_storage_page_9b6c))
 }
 .tsl9_code_00009d76 0x9d76 : {
  KEEP(*(.text.tsl9_config_persist_9d76))
 }
 .tsl9_code_00009d9e 0x9d9e : {
  KEEP(*(.text.tsl9_config_read_9d9e))
 }
 .tsl9_code_00009e2c 0x9e2c : {
  KEEP(*(.text.tsl9_runtime_unported_9e2c))
 }
 .tsl9_code_00009e66 0x9e66 : {
  KEEP(*(.text.tsl9_runtime_unported_9e66))
 }
 .tsl9_code_00009edc 0x9edc : {
  KEEP(*(.text.tsl9_rf_flag_9edc))
 }
 .tsl9_code_0000a2a0 0xa2a0 : {
  KEEP(*(.text.tsl9_feature_init_a2a0))
 }
 .tsl9_code_0000a936 0xa936 : {
  KEEP(*(.text.tsl9_feature_init_a936))
 }
 .tsl9_code_0000aed6 0xaed6 : {
  KEEP(*(.text.tsl9_feature_init_aed6))
 }
 .tsl9_code_0000af18 0xaf18 : {
  KEEP(*(.text.tsl9_feature_init_af18))
 }
 .tsl9_code_0000b060 0xb060 : {
  KEEP(*(.text.tsl9_feature_init_b060))
 }
 .tsl9_code_0000b46a 0xb46a : {
  KEEP(*(.text.tsl9_feature_init_b46a))
 }
 .tsl9_code_0000c25a 0xc25a : {
  KEEP(*(.text.tsl9_feature_init_c25a))
 }
 .tsl9_code_0000c516 0xc516 : {
  KEEP(*(.text.tsl9_feature_init_c516))
 }
 .tsl9_code_0000c544 0xc544 : {
  KEEP(*(.text.tsl9_tx_apply_c544))
 }
 .tsl9_code_0000c612 0xc612 : {
  KEEP(*(.text.tsl9_runtime_unported_c612))
 }
 .tsl9_code_0000c634 0xc634 : {
  KEEP(*(.text.tsl9_tx_clear_c634))
 }
 .tsl9_code_0000cd08 0xcd08 : {
  KEEP(*(.text.tsl9_feature_init_cd08))
 }
 .tsl9_code_0000cf4c 0xcf4c : {
  KEEP(*(.text.tsl9_feature_init_cf4c))
 }
 .tsl9_code_0000cff4 0xcff4 : {
  KEEP(*(.text.tsl9_feature_init_cff4))
 }
 .tsl9_code_0000d0cc 0xd0cc : {
  KEEP(*(.text.tsl9_feature_init_d0cc))
 }
 .tsl9_code_0000d39c 0xd39c : {
  KEEP(*(.text.tsl9_feature_init_d39c))
 }
 .tsl9_code_0000d514 0xd514 : {
  KEEP(*(.text.tsl9_feature_init_d514))
 }
 .tsl9_code_0000d5e4 0xd5e4 : {
  KEEP(*(.text.tsl9_feature_init_d5e4))
 }
 .tsl9_code_0000df2e 0xdf2e : {
  KEEP(*(.text.tsl9_feature_init_df2e))
 }
 .tsl9_code_0000ef6a 0xef6a : {
  KEEP(*(.text.tsl9_feature_init_ef6a))
 }
 .tsl9_code_0000f6fe 0xf6fe : {
  KEEP(*(.text.tsl9_feature_init_f6fe))
 }
 .tsl9_code_0000f906 0xf906 : {
  KEEP(*(.text.tsl9_feature_init_f906))
 }
 .tsl9_code_0000f9c2 0xf9c2 : {
  KEEP(*(.text.tsl9_feature_init_f9c2))
 }
 .tsl9_code_0000fdfa 0xfdfa : {
  KEEP(*(.text.tsl9_feature_init_fdfa))
 }
 .tsl9_code_0000fee4 0xfee4 : {
  KEEP(*(.text.tsl9_feature_init_fee4))
 }
 .tsl9_code_0001000a 0x1000a : {
  KEEP(*(.text.tsl9_feature_init_1000a))
 }
 .tsl9_code_00010128 0x10128 : {
  KEEP(*(.text.tsl9_feature_init_10128))
 }
 .tsl9_code_0001049a 0x1049a : {
  KEEP(*(.text.tsl9_rf_cancel_1049a))
 }
 .tsl9_code_00010564 0x10564 : {
  KEEP(*(.text.tsl9_runtime_unported_10564))
 }
 .tsl9_code_00010586 0x10586 : {
  KEEP(*(.text.tsl9_mode_clear_10586))
 }
 .tsl9_code_000105c8 0x105c8 : {
  KEEP(*(.text.tsl9_runtime_unported_105c8))
 }
 .tsl9_code_0001063c 0x1063c : {
  KEEP(*(.text.tsl9_control_zero_1063c))
 }
 .tsl9_code_00010642 0x10642 : {
  KEEP(*(.text.tsl9_runtime_unported_10642))
 }
 .tsl9_code_00010692 0x10692 : {
  KEEP(*(.text.tsl9_runtime_unported_10692))
 }
 .tsl9_code_000106b8 0x106b8 : {
  KEEP(*(.text.tsl9_runtime_unported_106b8))
 }
 .tsl9_code_000107b2 0x107b2 : {
  KEEP(*(.text.tsl9_runtime_unported_107b2))
 }
 .tsl9_code_00010a9a 0x10a9a : {
  KEEP(*(.text.tsl9_feature_init_10a9a))
 }
 .tsl9_code_00010af6 0x10af6 : {
  KEEP(*(.text.tsl9_ble_helper_10af6))
 }
 .tsl9_code_00010bdc 0x10bdc : {
  KEEP(*(.text.tsl9_runtime_unported_10bdc))
 }
 .tsl9_code_00010c16 0x10c16 : {
  KEEP(*(.text.tsl9_service_events_slot_10c16))
 }
 .tsl9_code_00010c48 0x10c48 : {
  KEEP(*(.text.tsl9_service_events_scan_10c48))
 }
 .tsl9_code_00010cfe 0x10cfe : {
  KEEP(*(.text.tsl9_runtime_unported_10cfe))
 }
 .tsl9_code_00010d2e 0x10d2e : {
  KEEP(*(.text.tsl9_runtime_unported_10d2e))
 }
 .tsl9_code_000111d2 0x111d2 : {
  KEEP(*(.text.tsl9_service_events_dispatch_111d2))
 }
 .tsl9_code_000112be 0x112be : {
  KEEP(*(.text.tsl9_runtime_unported_112be))
 }
 .tsl9_code_00011844 0x11844 : {
  KEEP(*(.text.tsl9_runtime_unported_11844))
 }
 .tsl9_code_00012388 0x12388 : {
  KEEP(*(.text.tsl9_runtime_unported_12388))
 }
 .tsl9_code_00012780 0x12780 : {
  KEEP(*(.text.tsl9_can_filter_fill_12780))
 }
 .tsl9_code_00012820 0x12820 : {
  KEEP(*(.text.tsl9_mode_filters_clear_12820))
 }
 .tsl9_code_00012864 0x12864 : {
  KEEP(*(.text.tsl9_runtime_unported_12864))
 }
 .tsl9_code_000128ec 0x128ec : {
  KEEP(*(.text.tsl9_mode_channel_clear_128ec))
 }
 .tsl9_code_0001290a 0x1290a : {
  KEEP(*(.text.tsl9_runtime_unported_1290a))
 }
 .tsl9_code_0001291c 0x1291c : {
  KEEP(*(.text.tsl9_runtime_unported_1291c))
 }
 .tsl9_code_000129d8 0x129d8 : {
  KEEP(*(.text.tsl9_periph_can_enqueue_129d8))
 }
 .tsl9_code_00012a34 0x12a34 : {
  KEEP(*(.text.tsl9_can_rx0_irq))
 }
 .tsl9_code_00012a68 0x12a68 : {
  KEEP(*(.text.tsl9_entry_can_consume_12a68))
 }
 .tsl9_code_00012b9c 0x12b9c : {
  KEEP(*(.text.tsl9_runtime_unported_12b9c))
 }
 .tsl9_code_00012c5e 0x12c5e : {
  KEEP(*(.text.tsl9_settings_write_12c5e))
 }
 .tsl9_code_00012c90 0x12c90 : {
  KEEP(*(.text.tsl9_settings_default_12c90))
 }
 .tsl9_code_00012d06 0x12d06 : {
  KEEP(*(.text.tsl9_settings_write_12d06))
 }
 .tsl9_code_00012d38 0x12d38 : {
  KEEP(*(.text.tsl9_settings_default_12d38))
 }
 .tsl9_code_00012d68 0x12d68 : {
  KEEP(*(.text.tsl9_settings_write_12d68))
 }
 .tsl9_code_00012d9a 0x12d9a : {
  KEEP(*(.text.tsl9_settings_default_12d9a))
 }
 .tsl9_code_00012e72 0x12e72 : {
  KEEP(*(.text.tsl9_settings_write_12e72))
 }
 .tsl9_code_00012ea4 0x12ea4 : {
  KEEP(*(.text.tsl9_settings_default_12ea4))
 }
 .tsl9_code_00012ef6 0x12ef6 : {
  KEEP(*(.text.tsl9_settings_write_12ef6))
 }
 .tsl9_code_00012f28 0x12f28 : {
  KEEP(*(.text.tsl9_settings_default_12f28))
 }
 .tsl9_code_00012f58 0x12f58 : {
  KEEP(*(.text.tsl9_settings_write_12f58))
 }
 .tsl9_code_00012f8a 0x12f8a : {
  KEEP(*(.text.tsl9_settings_default_12f8a))
 }
 .tsl9_code_00012fdc 0x12fdc : {
  KEEP(*(.text.tsl9_runtime_unported_12fdc))
 }
 .tsl9_code_00013156 0x13156 : {
  KEEP(*(.text.tsl9_runtime_unported_13156))
 }
 .tsl9_code_000133fa 0x133fa : {
  KEEP(*(.text.tsl9_service_events_pending_133fa))
 }
 .tsl9_code_00013960 0x13960 : {
  KEEP(*(.text.tsl9_ble_queue_copy_13960))
 }
 .tsl9_code_00013af0 0x13af0 : {
  KEEP(*(.text.tsl9_service_events_enqueue_13af0))
 }
 .tsl9_code_00013cac 0x13cac : {
  KEEP(*(.text.tsl9_ble_queue_route_13cac))
 }
 .tsl9_code_00013cc8 0x13cc8 : {
  KEEP(*(.text.tsl9_runtime_unported_13cc8))
 }
 .tsl9_code_00014a54 0x14a54 : {
  KEEP(*(.text.tsl9_runtime_unported_14a54))
 }
 .tsl9_code_00014af8 0x14af8 : {
  KEEP(*(.text.tsl9_runtime_unported_14af8))
 }
 .tsl9_code_0001524e 0x1524e : {
  KEEP(*(.text.tsl9_runtime_unported_1524e))
 }
 .tsl9_code_00015378 0x15378 : {
  KEEP(*(.text.tsl9_runtime_unported_15378))
 }
 .tsl9_code_000165cc 0x165cc : {
  KEEP(*(.text.tsl9_spi_select_165cc))
 }
 .tsl9_code_0001660a 0x1660a : {
  KEEP(*(.text.tsl9_spi_byte_1660a))
 }
 .tsl9_code_00016652 0x16652 : {
  KEEP(*(.text.tsl9_spi_write_16652))
 }
 .tsl9_code_000166b2 0x166b2 : {
  KEEP(*(.text.tsl9_spi_modify_166b2))
 }
 .tsl9_code_00016708 0x16708 : {
  KEEP(*(.text.tsl9_spi_read_16708))
 }
 .tsl9_code_00016750 0x16750 : {
  KEEP(*(.text.tsl9_spi_wait_16750))
 }
 .tsl9_code_000167a4 0x167a4 : {
  KEEP(*(.text.tsl9_spi_write_reg_167a4))
 }
 .tsl9_code_000167f0 0x167f0 : {
  KEEP(*(.text.tsl9_spi_capture_167f0))
 }
 .tsl9_code_0001687e 0x1687e : {
  KEEP(*(.text.tsl9_runtime_unported_1687e))
 }
 .tsl9_code_000168f0 0x168f0 : {
  KEEP(*(.text.tsl9_spi_transmit_168f0))
 }
 .tsl9_code_00016a38 0x16a38 : {
  KEEP(*(.text.tsl9_spi_filters_16a38))
 }
 .tsl9_code_00016b20 0x16b20 : {
  KEEP(*(.text.tsl9_mode_channel_flags_16b20))
 }
 .tsl9_code_00016b48 0x16b48 : {
  KEEP(*(.text.tsl9_mode_channel_mask_16b48))
 }
 .tsl9_code_00016d22 0x16d22 : {
  KEEP(*(.text.tsl9_exti_5_9_irq))
 }
 .tsl9_code_00016d6e 0x16d6e : {
  KEEP(*(.text.tsl9_entry_exti_consume_16d6e))
 }
 .tsl9_code_00016dac 0x16dac : {
  KEEP(*(.text.tsl9_runtime_unported_16dac))
 }
 .tsl9_code_00016f4a 0x16f4a : {
  KEEP(*(.text.tsl9_rf_schedule_16f4a))
 }
 .tsl9_code_00017048 0x17048 : {
  KEEP(*(.text.tsl9_rf_control_17048))
 }
 .tsl9_code_00017176 0x17176 : {
  KEEP(*(.text.tsl9_runtime_unported_17176))
 }
 .tsl9_code_000171c2 0x171c2 : {
  KEEP(*(.text.tsl9_rf_complete_171c2))
 }
 .tsl9_code_00017216 0x17216 : {
  KEEP(*(.text.tsl9_rf_retry_17216))
 }
 .tsl9_code_0001724a 0x1724a : {
  KEEP(*(.text.tsl9_rf_task_1724a))
 }
 .tsl9_code_000172c2 0x172c2 : {
  KEEP(*(.text.tsl9_rf_status_172c2))
 }
 .tsl9_code_0001730e 0x1730e : {
  KEEP(*(.text.tsl9_runtime_unported_1730e))
 }
 .tsl9_code_000173bc 0x173bc : {
  KEEP(*(.text.tsl9_runtime_unported_173bc))
 }
 .tsl9_code_0001743a 0x1743a : {
  KEEP(*(.text.tsl9_rf_queue_complete_1743a))
 }
 .tsl9_code_00017474 0x17474 : {
  KEEP(*(.text.tsl9_rf_queue_handshake_17474))
 }
 .tsl9_code_000174cc 0x174cc : {
  KEEP(*(.text.tsl9_rf_queue_task_174cc))
 }
 .tsl9_code_00017650 0x17650 : {
  KEEP(*(.text.tsl9_runtime_unported_17650))
 }
 .tsl9_code_000176cc 0x176cc : {
  KEEP(*(.text.tsl9_rf_queue_empty_frame_176cc))
 }
 .tsl9_code_0001771c 0x1771c : {
  KEEP(*(.text.tsl9_rf_queue_frame_1771c))
 }
 .tsl9_code_0001775e 0x1775e : {
  KEEP(*(.text.tsl9_rf_queue_select_1775e))
 }
 .tsl9_code_00017966 0x17966 : {
  KEEP(*(.text.tsl9_rf_queue_start_17966))
 }
 .tsl9_code_00017998 0x17998 : {
  KEEP(*(.text.tsl9_rf_queue_enable_17998))
 }
 .tsl9_code_000179ca 0x179ca : {
  KEEP(*(.text.tsl9_runtime_unported_179ca))
 }
 .tsl9_code_00017a22 0x17a22 : {
  KEEP(*(.text.tsl9_runtime_unported_17a22))
 }
 .tsl9_code_00017d52 0x17d52 : {
  KEEP(*(.text.tsl9_ble_helper_17d52))
 }
 .tsl9_code_00017dfa 0x17dfa : {
  KEEP(*(.text.tsl9_runtime_unported_17dfa))
 }
 .tsl9_code_0001836c 0x1836c : {
  KEEP(*(.text.tsl9_feature_init_1836c))
 }
 .tsl9_code_0001838c 0x1838c : {
  KEEP(*(.text.tsl9_default_irq_1838c))
 }
 .tsl9_code_0001838e 0x1838e : {
  KEEP(*(.text.tsl9_default_irq_1838e))
 }
 .tsl9_code_00018390 0x18390 : {
  KEEP(*(.text.tsl9_default_irq_18390))
 }
 .tsl9_code_00018392 0x18392 : {
  KEEP(*(.text.tsl9_default_irq_18392))
 }
 .tsl9_code_00018394 0x18394 : {
  KEEP(*(.text.tsl9_default_irq_18394))
 }
 .tsl9_code_00018396 0x18396 : {
  KEEP(*(.text.tsl9_default_irq_18396))
 }
 .tsl9_code_00018398 0x18398 : {
  KEEP(*(.text.tsl9_default_irq_18398))
 }
 .tsl9_code_0001839a 0x1839a : {
  KEEP(*(.text.tsl9_default_irq_1839a))
 }
 .tsl9_code_0001839c 0x1839c : {
  KEEP(*(.text.tsl9_default_irq_1839c))
 }
 .tsl9_code_0001839e 0x1839e : {
  KEEP(*(.text.tsl9_default_irq_1839e))
 }
 .tsl9_code_000183a0 0x183a0 : {
  KEEP(*(.text.tsl9_default_irq_183a0))
 }
 .tsl9_code_000183a2 0x183a2 : {
  KEEP(*(.text.tsl9_default_irq_183a2))
 }
 .tsl9_code_000183a4 0x183a4 : {
  KEEP(*(.text.tsl9_default_irq_183a4))
 }
 .tsl9_code_000183a6 0x183a6 : {
  KEEP(*(.text.tsl9_default_irq_183a6))
 }
 .tsl9_code_000183a8 0x183a8 : {
  KEEP(*(.text.tsl9_default_irq_183a8))
 }
 .tsl9_code_000183aa 0x183aa : {
  KEEP(*(.text.tsl9_default_irq_183aa))
 }
 .tsl9_code_000183ac 0x183ac : {
  KEEP(*(.text.tsl9_default_irq_183ac))
 }
 .tsl9_code_000183ae 0x183ae : {
  KEEP(*(.text.tsl9_default_irq_183ae))
 }
 .tsl9_code_000183b0 0x183b0 : {
  KEEP(*(.text.tsl9_default_irq_183b0))
 }
 .tsl9_code_000183b2 0x183b2 : {
  KEEP(*(.text.tsl9_default_irq_183b2))
 }
 .tsl9_code_000183b4 0x183b4 : {
  KEEP(*(.text.tsl9_default_irq_183b4))
 }
 .tsl9_code_000183b6 0x183b6 : {
  KEEP(*(.text.tsl9_default_irq_183b6))
 }
 .tsl9_code_000183b8 0x183b8 : {
  KEEP(*(.text.tsl9_default_irq_183b8))
 }
 .tsl9_code_000183bc 0x183bc : {
  KEEP(*(.text.tsl9_default_irq_183bc))
 }
 .tsl9_code_000183be 0x183be : {
  KEEP(*(.text.tsl9_default_irq_183be))
 }
 .tsl9_code_000183c2 0x183c2 : {
  KEEP(*(.text.tsl9_default_irq_183c2))
 }
 .tsl9_code_000183c4 0x183c4 : {
  KEEP(*(.text.tsl9_default_irq_183c4))
 }
 .tsl9_code_000183c6 0x183c6 : {
  KEEP(*(.text.tsl9_default_irq_183c6))
 }
 .tsl9_code_000183c8 0x183c8 : {
  KEEP(*(.text.tsl9_default_irq_183c8))
 }
 .tsl9_code_000183ca 0x183ca : {
  KEEP(*(.text.tsl9_default_irq_183ca))
 }
 .tsl9_code_000183ce 0x183ce : {
  KEEP(*(.text.tsl9_default_irq_183ce))
 }
 .tsl9_code_000183d0 0x183d0 : {
  KEEP(*(.text.tsl9_default_irq_183d0))
 }
 .tsl9_code_000183d2 0x183d2 : {
  KEEP(*(.text.tsl9_default_irq_183d2))
 }
 .tsl9_code_000183d4 0x183d4 : {
  KEEP(*(.text.tsl9_default_irq_183d4))
 }
 .tsl9_code_000183d6 0x183d6 : {
  KEEP(*(.text.tsl9_default_irq_183d6))
 }
 .tsl9_code_000183d8 0x183d8 : {
  KEEP(*(.text.tsl9_default_irq_183d8))
 }
 .tsl9_code_000183da 0x183da : {
  KEEP(*(.text.tsl9_default_irq_183da))
 }
 .tsl9_code_000183dc 0x183dc : {
  KEEP(*(.text.tsl9_default_irq_183dc))
 }
 .tsl9_code_000183de 0x183de : {
  KEEP(*(.text.tsl9_default_irq_183de))
 }
 .tsl9_code_000183e0 0x183e0 : {
  KEEP(*(.text.tsl9_default_irq_183e0))
 }
 .tsl9_code_000183e2 0x183e2 : {
  KEEP(*(.text.tsl9_default_irq_183e2))
 }
 .tsl9_code_000183e6 0x183e6 : {
  KEEP(*(.text.tsl9_default_irq_183e6))
 }
 .tsl9_code_000183e8 0x183e8 : {
  KEEP(*(.text.tsl9_default_irq_183e8))
 }
 .tsl9_code_000183ea 0x183ea : {
  KEEP(*(.text.tsl9_default_irq_183ea))
 }
 .tsl9_code_000183ec 0x183ec : {
  KEEP(*(.text.tsl9_default_irq_183ec))
 }
 .tsl9_code_000183ee 0x183ee : {
  KEEP(*(.text.tsl9_default_irq_183ee))
 }
 .tsl9_code_000183f4 0x183f4 : {
  KEEP(*(.text.tsl9_default_irq_183f4))
 }
 .tsl9_code_000183f6 0x183f6 : {
  KEEP(*(.text.tsl9_default_irq_183f6))
 }
 .tsl9_code_000183f8 0x183f8 : {
  KEEP(*(.text.tsl9_default_irq_183f8))
 }
 .tsl9_code_000183fa 0x183fa : {
  KEEP(*(.text.tsl9_default_irq_183fa))
 }
 .tsl9_code_000183fc 0x183fc : {
  KEEP(*(.text.tsl9_default_irq_183fc))
 }
 .tsl9_code_000183fe 0x183fe : {
  KEEP(*(.text.tsl9_reset_entry))
  KEEP(*(.text.tsl9_reset_mret_18488))
  KEEP(*(.text.tsl9_default_irq_1848c))
  KEEP(*(.text.tsl9_default_irq_18490))
 }
 .tsl9_code_00018492 0x18492 : {
  KEEP(*(.text.tsl9_ble_bb))
 }
 .tsl9_code_0001849e 0x1849e : {
  KEEP(*(.text.sc_native_init))
 }
 .tsl9_code_00018588 0x18588 : {
  KEEP(*(.text.tsl9_entry_clock_update_18588))
 }
 .tsl9_code_00018636 0x18636 : {
  KEEP(*(.text.tsl9_hal_adc_reset_18636))
 }
 .tsl9_code_00018682 0x18682 : {
  KEEP(*(.text.tsl9_hal_adc_configure_18682))
 }
 .tsl9_code_000186da 0x186da : {
  KEEP(*(.text.tsl9_hal_adc_enable_186da))
 }
 .tsl9_code_000186ea 0x186ea : {
  KEEP(*(.text.tsl9_hal_adc_start_186ea))
 }
 .tsl9_code_00018702 0x18702 : {
  KEEP(*(.text.tsl9_hal_adc_channel_18702))
 }
 .tsl9_code_000187ba 0x187ba : {
  KEEP(*(.text.tsl9_hal_adc_data_187ba))
 }
 .tsl9_code_000187c2 0x187c2 : {
  KEEP(*(.text.tsl9_hal_adc_temperature_187c2))
 }
 .tsl9_code_000187e2 0x187e2 : {
  KEEP(*(.text.tsl9_hal_adc_flag_187e2))
 }
 .tsl9_code_000187ec 0x187ec : {
  KEEP(*(.text.tsl9_hal_adc_buffer_187ec))
 }
 .tsl9_code_00018804 0x18804 : {
  KEEP(*(.text.tsl9_init_can_registers_18804))
 }
 .tsl9_code_000188f6 0x188f6 : {
  KEEP(*(.text.tsl9_can_filter_regs_188f6))
 }
 .tsl9_code_000189f8 0x189f8 : {
  KEEP(*(.text.tsl9_can_mailbox_189f8))
 }
 .tsl9_code_00018acc 0x18acc : {
  KEEP(*(.text.tsl9_periph_can_capture_18acc))
 }
 .tsl9_code_00018b70 0x18b70 : {
  KEEP(*(.text.tsl9_init_exti_config_18b70))
 }
 .tsl9_code_00018bda 0x18bda : {
  KEEP(*(.text.tsl9_event_exti_clear_18bda))
 }
 .tsl9_code_00018be4 0x18be4 : {
  KEEP(*(.text.tsl9_storage_status_18be4))
 }
 .tsl9_code_00018bec 0x18bec : {
  KEEP(*(.text.tsl9_storage_unlock_18bec))
 }
 .tsl9_code_00018c0a 0x18c0a : {
  KEEP(*(.text.tsl9_storage_lock_18c0a))
 }
 .tsl9_code_00018c18 0x18c18 : {
  KEEP(*(.text.tsl9_storage_erase_18c18))
 }
 .tsl9_code_00018c46 0x18c46 : {
  KEEP(*(.text.tsl9_storage_program_18c46))
 }
 .tsl9_code_00018caa 0x18caa : {
  KEEP(*(.text.tsl9_runtime_unported_18caa))
 }
 .tsl9_code_00018cdc 0x18cdc : {
  KEEP(*(.text.tsl9_sgpio_config_18cdc))
 }
 .tsl9_code_00018d9e 0x18d9e : {
  KEEP(*(.text.tsl9_init_gpio_route_18d9e))
 }
 .tsl9_code_00018dca 0x18dca : {
  KEEP(*(.text.tsl9_rtc_startup_18dca))
 }
 .tsl9_code_00018de0 0x18de0 : {
  KEEP(*(.text.tsl9_hal_adc_clock_18de0))
 }
 .tsl9_code_00018df2 0x18df2 : {
  KEEP(*(.text.tsl9_rtc_startup_18df2))
 }
 .tsl9_code_00018e1a 0x18e1a : {
  KEEP(*(.text.tsl9_rtc_startup_18e1a))
 }
 .tsl9_code_00018e2e 0x18e2e : {
  KEEP(*(.text.tsl9_rtc_startup_18e2e))
 }
 .tsl9_code_00018e3a 0x18e3a : {
  KEEP(*(.text.tsl9_rtc_startup_18e3a))
 }
 .tsl9_code_00018e5a 0x18e5a : {
  KEEP(*(.text.tsl9_hal_ahb_gate_18e5a))
 }
 .tsl9_code_00018e78 0x18e78 : {
  KEEP(*(.text.tsl9_board_rcc_apb2_enable_18e78))
 }
 .tsl9_code_00018e96 0x18e96 : {
  KEEP(*(.text.tsl9_board_rcc_apb1_enable_18e96))
 }
 .tsl9_code_00018eb4 0x18eb4 : {
  KEEP(*(.text.tsl9_board_rcc_apb2_reset_18eb4))
 }
 .tsl9_code_00018ed2 0x18ed2 : {
  KEEP(*(.text.tsl9_board_rcc_apb1_reset_18ed2))
 }
 .tsl9_code_00018ef0 0x18ef0 : {
  KEEP(*(.text.tsl9_rtc_startup_18ef0))
 }
 .tsl9_code_00018f02 0x18f02 : {
  KEEP(*(.text.tsl9_rtc_startup_18f02))
 }
 .tsl9_code_00018f1a 0x18f1a : {
  KEEP(*(.text.tsl9_rtc_startup_18f1a))
 }
 .tsl9_code_00018f74 0x18f74 : {
  KEEP(*(.text.tsl9_rtc_startup_18f74))
 }
 .tsl9_code_00018f9c 0x18f9c : {
  KEEP(*(.text.tsl9_rtc_startup_18f9c))
 }
 .tsl9_code_00018fc6 0x18fc6 : {
  KEEP(*(.text.tsl9_event_rtc_wait_18fc6))
 }
 .tsl9_code_00018fd6 0x18fd6 : {
  KEEP(*(.text.tsl9_event_rtc_clear_core_18fd6))
 }
 .tsl9_code_00018fea 0x18fea : {
  KEEP(*(.text.tsl9_event_rtc_clear_18fea))
 }
 .tsl9_code_00018fee 0x18fee : {
  KEEP(*(.text.tsl9_rtc_startup_18fee))
 }
 .tsl9_code_00019418 0x19418 : {
  KEEP(*(.text.tsl9_init_spi_registers_19418))
 }
 .tsl9_code_00019472 0x19472 : {
  KEEP(*(.text.tsl9_init_spi_enable_19472))
 }
 .tsl9_code_00019490 0x19490 : {
  KEEP(*(.text.tsl9_runtime_unported_19490))
 }
 .tsl9_code_000194b8 0x194b8 : {
  KEEP(*(.text.tsl9_hal_delay_ticks_194b8))
 }
 .tsl9_code_000194ee 0x194ee : {
  KEEP(*(.text.tsl9_runtime_unported_194ee))
 }
 .tsl9_code_0001950c 0x1950c : {
  KEEP(*(.text.tsl9_rtc_startup_1950c))
 }
 .tsl9_code_00019512 0x19512 : {
  KEEP(*(.text.tsl9_runtime_unported_19512))
 }
 .tsl9_code_00019544 0x19544 : {
  KEEP(*(.text.tsl9_runtime_unported_19544))
 }
 .tsl9_code_000196b0 0x196b0 : {
  KEEP(*(.text.tsl9_runtime_unported_196b0))
 }
 .tsl9_code_00019736 0x19736 : {
  KEEP(*(.text.tsl9_runtime_unported_19736))
 }
 .tsl9_code_0001986a 0x1986a : {
  KEEP(*(.text.tsl9_runtime_unported_1986a))
 }
 .tsl9_code_000198aa 0x198aa : {
  KEEP(*(.text.tsl9_rtc_startup_198aa))
 }
 .tsl9_code_00019928 0x19928 : {
  KEEP(*(.text.tsl9_rtc_alarm_irq))
 }
 .tsl9_code_00019944 0x19944 : {
  KEEP(*(.text.tsl9_runtime_unported_19944))
 }
 .tsl9_ro_00019a84 0x19a84 : {
  KEEP(*(.rodata.tsl9_ble_advertising_19a84))
 }
 .tsl9_ro_0001a318 0x1a318 : {
  KEEP(*(.rodata.tsl9_mode_table_1a318))
 }
 .tsl9_ro_0001a33c 0x1a33c : {
  KEEP(*(.rodata.tsl9_dispatch_mode_table_1a33c))
 }
 .tsl9_ro_0001a358 0x1a358 : {
  KEEP(*(.rodata.tsl9_dispatch_bits_table_1a358))
 }
 .tsl9_ro_0001a378 0x1a378 : {
  KEEP(*(.rodata.tsl9_service_table_1a378))
 }
}
ASSERT(ADDR(.tsl9_code_00008000) == 0x8000, ".tsl9_code_00008000 plan");
ASSERT(SIZEOF(.tsl9_code_00008000) == 4, ".tsl9_code_00008000 size");
ASSERT(ADDR(.tsl9_ro_00008038) == 0x8038, ".tsl9_ro_00008038 plan");
ASSERT(SIZEOF(.tsl9_ro_00008038) == 328, ".tsl9_ro_00008038 size");
ASSERT(ADDR(.tsl9_code_00008180) == 0x8180, ".tsl9_code_00008180 plan");
ASSERT(SIZEOF(.tsl9_code_00008180) == 42, ".tsl9_code_00008180 size");
ASSERT(ADDR(.tsl9_code_000081aa) == 0x81aa, ".tsl9_code_000081aa plan");
ASSERT(SIZEOF(.tsl9_code_000081aa) == 6, ".tsl9_code_000081aa size");
ASSERT(ADDR(.tsl9_code_000081b0) == 0x81b0, ".tsl9_code_000081b0 plan");
ASSERT(SIZEOF(.tsl9_code_000081b0) == 26, ".tsl9_code_000081b0 size");
ASSERT(ADDR(.tsl9_code_00008202) == 0x8202, ".tsl9_code_00008202 plan");
ASSERT(SIZEOF(.tsl9_code_00008202) == 18, ".tsl9_code_00008202 size");
ASSERT(ADDR(.tsl9_code_00008214) == 0x8214, ".tsl9_code_00008214 plan");
ASSERT(SIZEOF(.tsl9_code_00008214) == 42, ".tsl9_code_00008214 size");
ASSERT(ADDR(.tsl9_code_00008282) == 0x8282, ".tsl9_code_00008282 plan");
ASSERT(SIZEOF(.tsl9_code_00008282) == 18, ".tsl9_code_00008282 size");
ASSERT(ADDR(.tsl9_code_00008294) == 0x8294, ".tsl9_code_00008294 plan");
ASSERT(SIZEOF(.tsl9_code_00008294) == 10, ".tsl9_code_00008294 size");
ASSERT(ADDR(.tsl9_code_0000829e) == 0x829e, ".tsl9_code_0000829e plan");
ASSERT(SIZEOF(.tsl9_code_0000829e) == 42, ".tsl9_code_0000829e size");
ASSERT(ADDR(.tsl9_code_000082c8) == 0x82c8, ".tsl9_code_000082c8 plan");
ASSERT(SIZEOF(.tsl9_code_000082c8) == 190, ".tsl9_code_000082c8 size");
ASSERT(ADDR(.tsl9_code_00008386) == 0x8386, ".tsl9_code_00008386 plan");
ASSERT(SIZEOF(.tsl9_code_00008386) == 180, ".tsl9_code_00008386 size");
ASSERT(ADDR(.tsl9_code_0000843a) == 0x843a, ".tsl9_code_0000843a plan");
ASSERT(SIZEOF(.tsl9_code_0000843a) == 6, ".tsl9_code_0000843a size");
ASSERT(ADDR(.tsl9_code_00008440) == 0x8440, ".tsl9_code_00008440 plan");
ASSERT(SIZEOF(.tsl9_code_00008440) == 78, ".tsl9_code_00008440 size");
ASSERT(ADDR(.tsl9_code_00008490) == 0x8490, ".tsl9_code_00008490 plan");
ASSERT(SIZEOF(.tsl9_code_00008490) == 134, ".tsl9_code_00008490 size");
ASSERT(ADDR(.tsl9_code_00008518) == 0x8518, ".tsl9_code_00008518 plan");
ASSERT(SIZEOF(.tsl9_code_00008518) == 168, ".tsl9_code_00008518 size");
ASSERT(ADDR(.tsl9_code_000085c0) == 0x85c0, ".tsl9_code_000085c0 plan");
ASSERT(SIZEOF(.tsl9_code_000085c0) == 34, ".tsl9_code_000085c0 size");
ASSERT(ADDR(.tsl9_code_000085e2) == 0x85e2, ".tsl9_code_000085e2 plan");
ASSERT(SIZEOF(.tsl9_code_000085e2) == 406, ".tsl9_code_000085e2 size");
ASSERT(ADDR(.tsl9_code_00008cfa) == 0x8cfa, ".tsl9_code_00008cfa plan");
ASSERT(SIZEOF(.tsl9_code_00008cfa) == 280, ".tsl9_code_00008cfa size");
ASSERT(ADDR(.tsl9_code_00008e82) == 0x8e82, ".tsl9_code_00008e82 plan");
ASSERT(SIZEOF(.tsl9_code_00008e82) == 356, ".tsl9_code_00008e82 size");
ASSERT(ADDR(.tsl9_code_00008fe6) == 0x8fe6, ".tsl9_code_00008fe6 plan");
ASSERT(SIZEOF(.tsl9_code_00008fe6) == 18, ".tsl9_code_00008fe6 size");
ASSERT(ADDR(.tsl9_code_00008ff8) == 0x8ff8, ".tsl9_code_00008ff8 plan");
ASSERT(SIZEOF(.tsl9_code_00008ff8) == 96, ".tsl9_code_00008ff8 size");
ASSERT(ADDR(.tsl9_code_00009058) == 0x9058, ".tsl9_code_00009058 plan");
ASSERT(SIZEOF(.tsl9_code_00009058) == 54, ".tsl9_code_00009058 size");
ASSERT(ADDR(.tsl9_code_0000908e) == 0x908e, ".tsl9_code_0000908e plan");
ASSERT(SIZEOF(.tsl9_code_0000908e) == 116, ".tsl9_code_0000908e size");
ASSERT(ADDR(.tsl9_code_00009102) == 0x9102, ".tsl9_code_00009102 plan");
ASSERT(SIZEOF(.tsl9_code_00009102) == 300, ".tsl9_code_00009102 size");
ASSERT(ADDR(.tsl9_code_0000922e) == 0x922e, ".tsl9_code_0000922e plan");
ASSERT(SIZEOF(.tsl9_code_0000922e) == 64, ".tsl9_code_0000922e size");
ASSERT(ADDR(.tsl9_code_0000926e) == 0x926e, ".tsl9_code_0000926e plan");
ASSERT(SIZEOF(.tsl9_code_0000926e) == 42, ".tsl9_code_0000926e size");
ASSERT(ADDR(.tsl9_code_00009298) == 0x9298, ".tsl9_code_00009298 plan");
ASSERT(SIZEOF(.tsl9_code_00009298) == 56, ".tsl9_code_00009298 size");
ASSERT(ADDR(.tsl9_code_00009312) == 0x9312, ".tsl9_code_00009312 plan");
ASSERT(SIZEOF(.tsl9_code_00009312) == 74, ".tsl9_code_00009312 size");
ASSERT(ADDR(.tsl9_code_0000935c) == 0x935c, ".tsl9_code_0000935c plan");
ASSERT(SIZEOF(.tsl9_code_0000935c) == 44, ".tsl9_code_0000935c size");
ASSERT(ADDR(.tsl9_code_00009388) == 0x9388, ".tsl9_code_00009388 plan");
ASSERT(SIZEOF(.tsl9_code_00009388) == 68, ".tsl9_code_00009388 size");
ASSERT(ADDR(.tsl9_code_000093cc) == 0x93cc, ".tsl9_code_000093cc plan");
ASSERT(SIZEOF(.tsl9_code_000093cc) == 34, ".tsl9_code_000093cc size");
ASSERT(ADDR(.tsl9_code_000093ee) == 0x93ee, ".tsl9_code_000093ee plan");
ASSERT(SIZEOF(.tsl9_code_000093ee) == 68, ".tsl9_code_000093ee size");
ASSERT(ADDR(.tsl9_code_00009432) == 0x9432, ".tsl9_code_00009432 plan");
ASSERT(SIZEOF(.tsl9_code_00009432) == 154, ".tsl9_code_00009432 size");
ASSERT(ADDR(.tsl9_code_000094e6) == 0x94e6, ".tsl9_code_000094e6 plan");
ASSERT(SIZEOF(.tsl9_code_000094e6) == 70, ".tsl9_code_000094e6 size");
ASSERT(ADDR(.tsl9_code_000095ec) == 0x95ec, ".tsl9_code_000095ec plan");
ASSERT(SIZEOF(.tsl9_code_000095ec) == 74, ".tsl9_code_000095ec size");
ASSERT(ADDR(.tsl9_code_00009770) == 0x9770, ".tsl9_code_00009770 plan");
ASSERT(SIZEOF(.tsl9_code_00009770) == 12, ".tsl9_code_00009770 size");
ASSERT(ADDR(.tsl9_code_0000977c) == 0x977c, ".tsl9_code_0000977c plan");
ASSERT(SIZEOF(.tsl9_code_0000977c) == 442, ".tsl9_code_0000977c size");
ASSERT(ADDR(.tsl9_code_00009936) == 0x9936, ".tsl9_code_00009936 plan");
ASSERT(SIZEOF(.tsl9_code_00009936) == 144, ".tsl9_code_00009936 size");
ASSERT(ADDR(.tsl9_code_00009a02) == 0x9a02, ".tsl9_code_00009a02 plan");
ASSERT(SIZEOF(.tsl9_code_00009a02) == 30, ".tsl9_code_00009a02 size");
ASSERT(ADDR(.tsl9_code_00009a20) == 0x9a20, ".tsl9_code_00009a20 plan");
ASSERT(SIZEOF(.tsl9_code_00009a20) == 144, ".tsl9_code_00009a20 size");
ASSERT(ADDR(.tsl9_code_00009ab0) == 0x9ab0, ".tsl9_code_00009ab0 plan");
ASSERT(SIZEOF(.tsl9_code_00009ab0) == 18, ".tsl9_code_00009ab0 size");
ASSERT(ADDR(.tsl9_code_00009ace) == 0x9ace, ".tsl9_code_00009ace plan");
ASSERT(SIZEOF(.tsl9_code_00009ace) == 18, ".tsl9_code_00009ace size");
ASSERT(ADDR(.tsl9_code_00009b14) == 0x9b14, ".tsl9_code_00009b14 plan");
ASSERT(SIZEOF(.tsl9_code_00009b14) == 24, ".tsl9_code_00009b14 size");
ASSERT(ADDR(.tsl9_code_00009b2c) == 0x9b2c, ".tsl9_code_00009b2c plan");
ASSERT(SIZEOF(.tsl9_code_00009b2c) == 64, ".tsl9_code_00009b2c size");
ASSERT(ADDR(.tsl9_code_00009b6c) == 0x9b6c, ".tsl9_code_00009b6c plan");
ASSERT(SIZEOF(.tsl9_code_00009b6c) == 64, ".tsl9_code_00009b6c size");
ASSERT(ADDR(.tsl9_code_00009d76) == 0x9d76, ".tsl9_code_00009d76 plan");
ASSERT(SIZEOF(.tsl9_code_00009d76) == 40, ".tsl9_code_00009d76 size");
ASSERT(ADDR(.tsl9_code_00009d9e) == 0x9d9e, ".tsl9_code_00009d9e plan");
ASSERT(SIZEOF(.tsl9_code_00009d9e) == 34, ".tsl9_code_00009d9e size");
ASSERT(ADDR(.tsl9_code_00009e2c) == 0x9e2c, ".tsl9_code_00009e2c plan");
ASSERT(SIZEOF(.tsl9_code_00009e2c) == 58, ".tsl9_code_00009e2c size");
ASSERT(ADDR(.tsl9_code_00009e66) == 0x9e66, ".tsl9_code_00009e66 plan");
ASSERT(SIZEOF(.tsl9_code_00009e66) == 40, ".tsl9_code_00009e66 size");
ASSERT(ADDR(.tsl9_code_00009edc) == 0x9edc, ".tsl9_code_00009edc plan");
ASSERT(SIZEOF(.tsl9_code_00009edc) == 6, ".tsl9_code_00009edc size");
ASSERT(ADDR(.tsl9_code_0000a2a0) == 0xa2a0, ".tsl9_code_0000a2a0 plan");
ASSERT(SIZEOF(.tsl9_code_0000a2a0) == 18, ".tsl9_code_0000a2a0 size");
ASSERT(ADDR(.tsl9_code_0000a936) == 0xa936, ".tsl9_code_0000a936 plan");
ASSERT(SIZEOF(.tsl9_code_0000a936) == 22, ".tsl9_code_0000a936 size");
ASSERT(ADDR(.tsl9_code_0000aed6) == 0xaed6, ".tsl9_code_0000aed6 plan");
ASSERT(SIZEOF(.tsl9_code_0000aed6) == 22, ".tsl9_code_0000aed6 size");
ASSERT(ADDR(.tsl9_code_0000af18) == 0xaf18, ".tsl9_code_0000af18 plan");
ASSERT(SIZEOF(.tsl9_code_0000af18) == 78, ".tsl9_code_0000af18 size");
ASSERT(ADDR(.tsl9_code_0000b060) == 0xb060, ".tsl9_code_0000b060 plan");
ASSERT(SIZEOF(.tsl9_code_0000b060) == 18, ".tsl9_code_0000b060 size");
ASSERT(ADDR(.tsl9_code_0000b46a) == 0xb46a, ".tsl9_code_0000b46a plan");
ASSERT(SIZEOF(.tsl9_code_0000b46a) == 22, ".tsl9_code_0000b46a size");
ASSERT(ADDR(.tsl9_code_0000c25a) == 0xc25a, ".tsl9_code_0000c25a plan");
ASSERT(SIZEOF(.tsl9_code_0000c25a) == 22, ".tsl9_code_0000c25a size");
ASSERT(ADDR(.tsl9_code_0000c516) == 0xc516, ".tsl9_code_0000c516 plan");
ASSERT(SIZEOF(.tsl9_code_0000c516) == 46, ".tsl9_code_0000c516 size");
ASSERT(ADDR(.tsl9_code_0000c544) == 0xc544, ".tsl9_code_0000c544 plan");
ASSERT(SIZEOF(.tsl9_code_0000c544) == 206, ".tsl9_code_0000c544 size");
ASSERT(ADDR(.tsl9_code_0000c612) == 0xc612, ".tsl9_code_0000c612 plan");
ASSERT(SIZEOF(.tsl9_code_0000c612) == 34, ".tsl9_code_0000c612 size");
ASSERT(ADDR(.tsl9_code_0000c634) == 0xc634, ".tsl9_code_0000c634 plan");
ASSERT(SIZEOF(.tsl9_code_0000c634) == 18, ".tsl9_code_0000c634 size");
ASSERT(ADDR(.tsl9_code_0000cd08) == 0xcd08, ".tsl9_code_0000cd08 plan");
ASSERT(SIZEOF(.tsl9_code_0000cd08) == 22, ".tsl9_code_0000cd08 size");
ASSERT(ADDR(.tsl9_code_0000cf4c) == 0xcf4c, ".tsl9_code_0000cf4c plan");
ASSERT(SIZEOF(.tsl9_code_0000cf4c) == 22, ".tsl9_code_0000cf4c size");
ASSERT(ADDR(.tsl9_code_0000cff4) == 0xcff4, ".tsl9_code_0000cff4 plan");
ASSERT(SIZEOF(.tsl9_code_0000cff4) == 18, ".tsl9_code_0000cff4 size");
ASSERT(ADDR(.tsl9_code_0000d0cc) == 0xd0cc, ".tsl9_code_0000d0cc plan");
ASSERT(SIZEOF(.tsl9_code_0000d0cc) == 22, ".tsl9_code_0000d0cc size");
ASSERT(ADDR(.tsl9_code_0000d39c) == 0xd39c, ".tsl9_code_0000d39c plan");
ASSERT(SIZEOF(.tsl9_code_0000d39c) == 22, ".tsl9_code_0000d39c size");
ASSERT(ADDR(.tsl9_code_0000d514) == 0xd514, ".tsl9_code_0000d514 plan");
ASSERT(SIZEOF(.tsl9_code_0000d514) == 18, ".tsl9_code_0000d514 size");
ASSERT(ADDR(.tsl9_code_0000d5e4) == 0xd5e4, ".tsl9_code_0000d5e4 plan");
ASSERT(SIZEOF(.tsl9_code_0000d5e4) == 18, ".tsl9_code_0000d5e4 size");
ASSERT(ADDR(.tsl9_code_0000df2e) == 0xdf2e, ".tsl9_code_0000df2e plan");
ASSERT(SIZEOF(.tsl9_code_0000df2e) == 22, ".tsl9_code_0000df2e size");
ASSERT(ADDR(.tsl9_code_0000ef6a) == 0xef6a, ".tsl9_code_0000ef6a plan");
ASSERT(SIZEOF(.tsl9_code_0000ef6a) == 22, ".tsl9_code_0000ef6a size");
ASSERT(ADDR(.tsl9_code_0000f6fe) == 0xf6fe, ".tsl9_code_0000f6fe plan");
ASSERT(SIZEOF(.tsl9_code_0000f6fe) == 22, ".tsl9_code_0000f6fe size");
ASSERT(ADDR(.tsl9_code_0000f906) == 0xf906, ".tsl9_code_0000f906 plan");
ASSERT(SIZEOF(.tsl9_code_0000f906) == 18, ".tsl9_code_0000f906 size");
ASSERT(ADDR(.tsl9_code_0000f9c2) == 0xf9c2, ".tsl9_code_0000f9c2 plan");
ASSERT(SIZEOF(.tsl9_code_0000f9c2) == 18, ".tsl9_code_0000f9c2 size");
ASSERT(ADDR(.tsl9_code_0000fdfa) == 0xfdfa, ".tsl9_code_0000fdfa plan");
ASSERT(SIZEOF(.tsl9_code_0000fdfa) == 18, ".tsl9_code_0000fdfa size");
ASSERT(ADDR(.tsl9_code_0000fee4) == 0xfee4, ".tsl9_code_0000fee4 plan");
ASSERT(SIZEOF(.tsl9_code_0000fee4) == 18, ".tsl9_code_0000fee4 size");
ASSERT(ADDR(.tsl9_code_0001000a) == 0x1000a, ".tsl9_code_0001000a plan");
ASSERT(SIZEOF(.tsl9_code_0001000a) == 22, ".tsl9_code_0001000a size");
ASSERT(ADDR(.tsl9_code_00010128) == 0x10128, ".tsl9_code_00010128 plan");
ASSERT(SIZEOF(.tsl9_code_00010128) == 18, ".tsl9_code_00010128 size");
ASSERT(ADDR(.tsl9_code_0001049a) == 0x1049a, ".tsl9_code_0001049a plan");
ASSERT(SIZEOF(.tsl9_code_0001049a) == 20, ".tsl9_code_0001049a size");
ASSERT(ADDR(.tsl9_code_00010564) == 0x10564, ".tsl9_code_00010564 plan");
ASSERT(SIZEOF(.tsl9_code_00010564) == 34, ".tsl9_code_00010564 size");
ASSERT(ADDR(.tsl9_code_00010586) == 0x10586, ".tsl9_code_00010586 plan");
ASSERT(SIZEOF(.tsl9_code_00010586) == 66, ".tsl9_code_00010586 size");
ASSERT(ADDR(.tsl9_code_000105c8) == 0x105c8, ".tsl9_code_000105c8 plan");
ASSERT(SIZEOF(.tsl9_code_000105c8) == 116, ".tsl9_code_000105c8 size");
ASSERT(ADDR(.tsl9_code_0001063c) == 0x1063c, ".tsl9_code_0001063c plan");
ASSERT(SIZEOF(.tsl9_code_0001063c) == 6, ".tsl9_code_0001063c size");
ASSERT(ADDR(.tsl9_code_00010642) == 0x10642, ".tsl9_code_00010642 plan");
ASSERT(SIZEOF(.tsl9_code_00010642) == 80, ".tsl9_code_00010642 size");
ASSERT(ADDR(.tsl9_code_00010692) == 0x10692, ".tsl9_code_00010692 plan");
ASSERT(SIZEOF(.tsl9_code_00010692) == 38, ".tsl9_code_00010692 size");
ASSERT(ADDR(.tsl9_code_000106b8) == 0x106b8, ".tsl9_code_000106b8 plan");
ASSERT(SIZEOF(.tsl9_code_000106b8) == 52, ".tsl9_code_000106b8 size");
ASSERT(ADDR(.tsl9_code_000107b2) == 0x107b2, ".tsl9_code_000107b2 plan");
ASSERT(SIZEOF(.tsl9_code_000107b2) == 14, ".tsl9_code_000107b2 size");
ASSERT(ADDR(.tsl9_code_00010a9a) == 0x10a9a, ".tsl9_code_00010a9a plan");
ASSERT(SIZEOF(.tsl9_code_00010a9a) == 22, ".tsl9_code_00010a9a size");
ASSERT(ADDR(.tsl9_code_00010af6) == 0x10af6, ".tsl9_code_00010af6 plan");
ASSERT(SIZEOF(.tsl9_code_00010af6) == 102, ".tsl9_code_00010af6 size");
ASSERT(ADDR(.tsl9_code_00010bdc) == 0x10bdc, ".tsl9_code_00010bdc plan");
ASSERT(SIZEOF(.tsl9_code_00010bdc) == 58, ".tsl9_code_00010bdc size");
ASSERT(ADDR(.tsl9_code_00010c16) == 0x10c16, ".tsl9_code_00010c16 plan");
ASSERT(SIZEOF(.tsl9_code_00010c16) == 50, ".tsl9_code_00010c16 size");
ASSERT(ADDR(.tsl9_code_00010c48) == 0x10c48, ".tsl9_code_00010c48 plan");
ASSERT(SIZEOF(.tsl9_code_00010c48) == 182, ".tsl9_code_00010c48 size");
ASSERT(ADDR(.tsl9_code_00010cfe) == 0x10cfe, ".tsl9_code_00010cfe plan");
ASSERT(SIZEOF(.tsl9_code_00010cfe) == 48, ".tsl9_code_00010cfe size");
ASSERT(ADDR(.tsl9_code_00010d2e) == 0x10d2e, ".tsl9_code_00010d2e plan");
ASSERT(SIZEOF(.tsl9_code_00010d2e) == 582, ".tsl9_code_00010d2e size");
ASSERT(ADDR(.tsl9_code_000111d2) == 0x111d2, ".tsl9_code_000111d2 plan");
ASSERT(SIZEOF(.tsl9_code_000111d2) == 236, ".tsl9_code_000111d2 size");
ASSERT(ADDR(.tsl9_code_000112be) == 0x112be, ".tsl9_code_000112be plan");
ASSERT(SIZEOF(.tsl9_code_000112be) == 160, ".tsl9_code_000112be size");
ASSERT(ADDR(.tsl9_code_00011844) == 0x11844, ".tsl9_code_00011844 plan");
ASSERT(SIZEOF(.tsl9_code_00011844) == 2884, ".tsl9_code_00011844 size");
ASSERT(ADDR(.tsl9_code_00012388) == 0x12388, ".tsl9_code_00012388 plan");
ASSERT(SIZEOF(.tsl9_code_00012388) == 328, ".tsl9_code_00012388 size");
ASSERT(ADDR(.tsl9_code_00012780) == 0x12780, ".tsl9_code_00012780 plan");
ASSERT(SIZEOF(.tsl9_code_00012780) == 160, ".tsl9_code_00012780 size");
ASSERT(ADDR(.tsl9_code_00012820) == 0x12820, ".tsl9_code_00012820 plan");
ASSERT(SIZEOF(.tsl9_code_00012820) == 68, ".tsl9_code_00012820 size");
ASSERT(ADDR(.tsl9_code_00012864) == 0x12864, ".tsl9_code_00012864 plan");
ASSERT(SIZEOF(.tsl9_code_00012864) == 86, ".tsl9_code_00012864 size");
ASSERT(ADDR(.tsl9_code_000128ec) == 0x128ec, ".tsl9_code_000128ec plan");
ASSERT(SIZEOF(.tsl9_code_000128ec) == 30, ".tsl9_code_000128ec size");
ASSERT(ADDR(.tsl9_code_0001290a) == 0x1290a, ".tsl9_code_0001290a plan");
ASSERT(SIZEOF(.tsl9_code_0001290a) == 18, ".tsl9_code_0001290a size");
ASSERT(ADDR(.tsl9_code_0001291c) == 0x1291c, ".tsl9_code_0001291c plan");
ASSERT(SIZEOF(.tsl9_code_0001291c) == 188, ".tsl9_code_0001291c size");
ASSERT(ADDR(.tsl9_code_000129d8) == 0x129d8, ".tsl9_code_000129d8 plan");
ASSERT(SIZEOF(.tsl9_code_000129d8) == 92, ".tsl9_code_000129d8 size");
ASSERT(ADDR(.tsl9_code_00012a34) == 0x12a34, ".tsl9_code_00012a34 plan");
ASSERT(SIZEOF(.tsl9_code_00012a34) == 52, ".tsl9_code_00012a34 size");
ASSERT(ADDR(.tsl9_code_00012a68) == 0x12a68, ".tsl9_code_00012a68 plan");
ASSERT(SIZEOF(.tsl9_code_00012a68) == 308, ".tsl9_code_00012a68 size");
ASSERT(ADDR(.tsl9_code_00012b9c) == 0x12b9c, ".tsl9_code_00012b9c plan");
ASSERT(SIZEOF(.tsl9_code_00012b9c) == 194, ".tsl9_code_00012b9c size");
ASSERT(ADDR(.tsl9_code_00012c5e) == 0x12c5e, ".tsl9_code_00012c5e plan");
ASSERT(SIZEOF(.tsl9_code_00012c5e) == 50, ".tsl9_code_00012c5e size");
ASSERT(ADDR(.tsl9_code_00012c90) == 0x12c90, ".tsl9_code_00012c90 plan");
ASSERT(SIZEOF(.tsl9_code_00012c90) == 118, ".tsl9_code_00012c90 size");
ASSERT(ADDR(.tsl9_code_00012d06) == 0x12d06, ".tsl9_code_00012d06 plan");
ASSERT(SIZEOF(.tsl9_code_00012d06) == 50, ".tsl9_code_00012d06 size");
ASSERT(ADDR(.tsl9_code_00012d38) == 0x12d38, ".tsl9_code_00012d38 plan");
ASSERT(SIZEOF(.tsl9_code_00012d38) == 48, ".tsl9_code_00012d38 size");
ASSERT(ADDR(.tsl9_code_00012d68) == 0x12d68, ".tsl9_code_00012d68 plan");
ASSERT(SIZEOF(.tsl9_code_00012d68) == 50, ".tsl9_code_00012d68 size");
ASSERT(ADDR(.tsl9_code_00012d9a) == 0x12d9a, ".tsl9_code_00012d9a plan");
ASSERT(SIZEOF(.tsl9_code_00012d9a) == 216, ".tsl9_code_00012d9a size");
ASSERT(ADDR(.tsl9_code_00012e72) == 0x12e72, ".tsl9_code_00012e72 plan");
ASSERT(SIZEOF(.tsl9_code_00012e72) == 50, ".tsl9_code_00012e72 size");
ASSERT(ADDR(.tsl9_code_00012ea4) == 0x12ea4, ".tsl9_code_00012ea4 plan");
ASSERT(SIZEOF(.tsl9_code_00012ea4) == 82, ".tsl9_code_00012ea4 size");
ASSERT(ADDR(.tsl9_code_00012ef6) == 0x12ef6, ".tsl9_code_00012ef6 plan");
ASSERT(SIZEOF(.tsl9_code_00012ef6) == 50, ".tsl9_code_00012ef6 size");
ASSERT(ADDR(.tsl9_code_00012f28) == 0x12f28, ".tsl9_code_00012f28 plan");
ASSERT(SIZEOF(.tsl9_code_00012f28) == 48, ".tsl9_code_00012f28 size");
ASSERT(ADDR(.tsl9_code_00012f58) == 0x12f58, ".tsl9_code_00012f58 plan");
ASSERT(SIZEOF(.tsl9_code_00012f58) == 50, ".tsl9_code_00012f58 size");
ASSERT(ADDR(.tsl9_code_00012f8a) == 0x12f8a, ".tsl9_code_00012f8a plan");
ASSERT(SIZEOF(.tsl9_code_00012f8a) == 82, ".tsl9_code_00012f8a size");
ASSERT(ADDR(.tsl9_code_00012fdc) == 0x12fdc, ".tsl9_code_00012fdc plan");
ASSERT(SIZEOF(.tsl9_code_00012fdc) == 328, ".tsl9_code_00012fdc size");
ASSERT(ADDR(.tsl9_code_00013156) == 0x13156, ".tsl9_code_00013156 plan");
ASSERT(SIZEOF(.tsl9_code_00013156) == 10, ".tsl9_code_00013156 size");
ASSERT(ADDR(.tsl9_code_000133fa) == 0x133fa, ".tsl9_code_000133fa plan");
ASSERT(SIZEOF(.tsl9_code_000133fa) == 122, ".tsl9_code_000133fa size");
ASSERT(ADDR(.tsl9_code_00013960) == 0x13960, ".tsl9_code_00013960 plan");
ASSERT(SIZEOF(.tsl9_code_00013960) == 90, ".tsl9_code_00013960 size");
ASSERT(ADDR(.tsl9_code_00013af0) == 0x13af0, ".tsl9_code_00013af0 plan");
ASSERT(SIZEOF(.tsl9_code_00013af0) == 108, ".tsl9_code_00013af0 size");
ASSERT(ADDR(.tsl9_code_00013cac) == 0x13cac, ".tsl9_code_00013cac plan");
ASSERT(SIZEOF(.tsl9_code_00013cac) == 28, ".tsl9_code_00013cac size");
ASSERT(ADDR(.tsl9_code_00013cc8) == 0x13cc8, ".tsl9_code_00013cc8 plan");
ASSERT(SIZEOF(.tsl9_code_00013cc8) == 130, ".tsl9_code_00013cc8 size");
ASSERT(ADDR(.tsl9_code_00014a54) == 0x14a54, ".tsl9_code_00014a54 plan");
ASSERT(SIZEOF(.tsl9_code_00014a54) == 62, ".tsl9_code_00014a54 size");
ASSERT(ADDR(.tsl9_code_00014af8) == 0x14af8, ".tsl9_code_00014af8 plan");
ASSERT(SIZEOF(.tsl9_code_00014af8) == 1878, ".tsl9_code_00014af8 size");
ASSERT(ADDR(.tsl9_code_0001524e) == 0x1524e, ".tsl9_code_0001524e plan");
ASSERT(SIZEOF(.tsl9_code_0001524e) == 132, ".tsl9_code_0001524e size");
ASSERT(ADDR(.tsl9_code_00015378) == 0x15378, ".tsl9_code_00015378 plan");
ASSERT(SIZEOF(.tsl9_code_00015378) == 3494, ".tsl9_code_00015378 size");
ASSERT(ADDR(.tsl9_code_000165cc) == 0x165cc, ".tsl9_code_000165cc plan");
ASSERT(SIZEOF(.tsl9_code_000165cc) == 62, ".tsl9_code_000165cc size");
ASSERT(ADDR(.tsl9_code_0001660a) == 0x1660a, ".tsl9_code_0001660a plan");
ASSERT(SIZEOF(.tsl9_code_0001660a) == 72, ".tsl9_code_0001660a size");
ASSERT(ADDR(.tsl9_code_00016652) == 0x16652, ".tsl9_code_00016652 plan");
ASSERT(SIZEOF(.tsl9_code_00016652) == 96, ".tsl9_code_00016652 size");
ASSERT(ADDR(.tsl9_code_000166b2) == 0x166b2, ".tsl9_code_000166b2 plan");
ASSERT(SIZEOF(.tsl9_code_000166b2) == 86, ".tsl9_code_000166b2 size");
ASSERT(ADDR(.tsl9_code_00016708) == 0x16708, ".tsl9_code_00016708 plan");
ASSERT(SIZEOF(.tsl9_code_00016708) == 72, ".tsl9_code_00016708 size");
ASSERT(ADDR(.tsl9_code_00016750) == 0x16750, ".tsl9_code_00016750 plan");
ASSERT(SIZEOF(.tsl9_code_00016750) == 84, ".tsl9_code_00016750 size");
ASSERT(ADDR(.tsl9_code_000167a4) == 0x167a4, ".tsl9_code_000167a4 plan");
ASSERT(SIZEOF(.tsl9_code_000167a4) == 76, ".tsl9_code_000167a4 size");
ASSERT(ADDR(.tsl9_code_000167f0) == 0x167f0, ".tsl9_code_000167f0 plan");
ASSERT(SIZEOF(.tsl9_code_000167f0) == 142, ".tsl9_code_000167f0 size");
ASSERT(ADDR(.tsl9_code_0001687e) == 0x1687e, ".tsl9_code_0001687e plan");
ASSERT(SIZEOF(.tsl9_code_0001687e) == 70, ".tsl9_code_0001687e size");
ASSERT(ADDR(.tsl9_code_000168f0) == 0x168f0, ".tsl9_code_000168f0 plan");
ASSERT(SIZEOF(.tsl9_code_000168f0) == 246, ".tsl9_code_000168f0 size");
ASSERT(ADDR(.tsl9_code_00016a38) == 0x16a38, ".tsl9_code_00016a38 plan");
ASSERT(SIZEOF(.tsl9_code_00016a38) == 232, ".tsl9_code_00016a38 size");
ASSERT(ADDR(.tsl9_code_00016b20) == 0x16b20, ".tsl9_code_00016b20 plan");
ASSERT(SIZEOF(.tsl9_code_00016b20) == 40, ".tsl9_code_00016b20 size");
ASSERT(ADDR(.tsl9_code_00016b48) == 0x16b48, ".tsl9_code_00016b48 plan");
ASSERT(SIZEOF(.tsl9_code_00016b48) == 48, ".tsl9_code_00016b48 size");
ASSERT(ADDR(.tsl9_code_00016d22) == 0x16d22, ".tsl9_code_00016d22 plan");
ASSERT(SIZEOF(.tsl9_code_00016d22) == 76, ".tsl9_code_00016d22 size");
ASSERT(ADDR(.tsl9_code_00016d6e) == 0x16d6e, ".tsl9_code_00016d6e plan");
ASSERT(SIZEOF(.tsl9_code_00016d6e) == 62, ".tsl9_code_00016d6e size");
ASSERT(ADDR(.tsl9_code_00016dac) == 0x16dac, ".tsl9_code_00016dac plan");
ASSERT(SIZEOF(.tsl9_code_00016dac) == 378, ".tsl9_code_00016dac size");
ASSERT(ADDR(.tsl9_code_00016f4a) == 0x16f4a, ".tsl9_code_00016f4a plan");
ASSERT(SIZEOF(.tsl9_code_00016f4a) == 218, ".tsl9_code_00016f4a size");
ASSERT(ADDR(.tsl9_code_00017048) == 0x17048, ".tsl9_code_00017048 plan");
ASSERT(SIZEOF(.tsl9_code_00017048) == 154, ".tsl9_code_00017048 size");
ASSERT(ADDR(.tsl9_code_00017176) == 0x17176, ".tsl9_code_00017176 plan");
ASSERT(SIZEOF(.tsl9_code_00017176) == 76, ".tsl9_code_00017176 size");
ASSERT(ADDR(.tsl9_code_000171c2) == 0x171c2, ".tsl9_code_000171c2 plan");
ASSERT(SIZEOF(.tsl9_code_000171c2) == 84, ".tsl9_code_000171c2 size");
ASSERT(ADDR(.tsl9_code_00017216) == 0x17216, ".tsl9_code_00017216 plan");
ASSERT(SIZEOF(.tsl9_code_00017216) == 52, ".tsl9_code_00017216 size");
ASSERT(ADDR(.tsl9_code_0001724a) == 0x1724a, ".tsl9_code_0001724a plan");
ASSERT(SIZEOF(.tsl9_code_0001724a) == 120, ".tsl9_code_0001724a size");
ASSERT(ADDR(.tsl9_code_000172c2) == 0x172c2, ".tsl9_code_000172c2 plan");
ASSERT(SIZEOF(.tsl9_code_000172c2) == 76, ".tsl9_code_000172c2 size");
ASSERT(ADDR(.tsl9_code_0001730e) == 0x1730e, ".tsl9_code_0001730e plan");
ASSERT(SIZEOF(.tsl9_code_0001730e) == 174, ".tsl9_code_0001730e size");
ASSERT(ADDR(.tsl9_code_000173bc) == 0x173bc, ".tsl9_code_000173bc plan");
ASSERT(SIZEOF(.tsl9_code_000173bc) == 126, ".tsl9_code_000173bc size");
ASSERT(ADDR(.tsl9_code_0001743a) == 0x1743a, ".tsl9_code_0001743a plan");
ASSERT(SIZEOF(.tsl9_code_0001743a) == 58, ".tsl9_code_0001743a size");
ASSERT(ADDR(.tsl9_code_00017474) == 0x17474, ".tsl9_code_00017474 plan");
ASSERT(SIZEOF(.tsl9_code_00017474) == 88, ".tsl9_code_00017474 size");
ASSERT(ADDR(.tsl9_code_000174cc) == 0x174cc, ".tsl9_code_000174cc plan");
ASSERT(SIZEOF(.tsl9_code_000174cc) == 388, ".tsl9_code_000174cc size");
ASSERT(ADDR(.tsl9_code_00017650) == 0x17650, ".tsl9_code_00017650 plan");
ASSERT(SIZEOF(.tsl9_code_00017650) == 124, ".tsl9_code_00017650 size");
ASSERT(ADDR(.tsl9_code_000176cc) == 0x176cc, ".tsl9_code_000176cc plan");
ASSERT(SIZEOF(.tsl9_code_000176cc) == 80, ".tsl9_code_000176cc size");
ASSERT(ADDR(.tsl9_code_0001771c) == 0x1771c, ".tsl9_code_0001771c plan");
ASSERT(SIZEOF(.tsl9_code_0001771c) == 66, ".tsl9_code_0001771c size");
ASSERT(ADDR(.tsl9_code_0001775e) == 0x1775e, ".tsl9_code_0001775e plan");
ASSERT(SIZEOF(.tsl9_code_0001775e) == 114, ".tsl9_code_0001775e size");
ASSERT(ADDR(.tsl9_code_00017966) == 0x17966, ".tsl9_code_00017966 plan");
ASSERT(SIZEOF(.tsl9_code_00017966) == 50, ".tsl9_code_00017966 size");
ASSERT(ADDR(.tsl9_code_00017998) == 0x17998, ".tsl9_code_00017998 plan");
ASSERT(SIZEOF(.tsl9_code_00017998) == 50, ".tsl9_code_00017998 size");
ASSERT(ADDR(.tsl9_code_000179ca) == 0x179ca, ".tsl9_code_000179ca plan");
ASSERT(SIZEOF(.tsl9_code_000179ca) == 88, ".tsl9_code_000179ca size");
ASSERT(ADDR(.tsl9_code_00017a22) == 0x17a22, ".tsl9_code_00017a22 plan");
ASSERT(SIZEOF(.tsl9_code_00017a22) == 98, ".tsl9_code_00017a22 size");
ASSERT(ADDR(.tsl9_code_00017d52) == 0x17d52, ".tsl9_code_00017d52 plan");
ASSERT(SIZEOF(.tsl9_code_00017d52) == 168, ".tsl9_code_00017d52 size");
ASSERT(ADDR(.tsl9_code_00017dfa) == 0x17dfa, ".tsl9_code_00017dfa plan");
ASSERT(SIZEOF(.tsl9_code_00017dfa) == 44, ".tsl9_code_00017dfa size");
ASSERT(ADDR(.tsl9_code_0001836c) == 0x1836c, ".tsl9_code_0001836c plan");
ASSERT(SIZEOF(.tsl9_code_0001836c) == 24, ".tsl9_code_0001836c size");
ASSERT(ADDR(.tsl9_code_0001838c) == 0x1838c, ".tsl9_code_0001838c plan");
ASSERT(SIZEOF(.tsl9_code_0001838c) == 2, ".tsl9_code_0001838c size");
ASSERT(ADDR(.tsl9_code_0001838e) == 0x1838e, ".tsl9_code_0001838e plan");
ASSERT(SIZEOF(.tsl9_code_0001838e) == 2, ".tsl9_code_0001838e size");
ASSERT(ADDR(.tsl9_code_00018390) == 0x18390, ".tsl9_code_00018390 plan");
ASSERT(SIZEOF(.tsl9_code_00018390) == 2, ".tsl9_code_00018390 size");
ASSERT(ADDR(.tsl9_code_00018392) == 0x18392, ".tsl9_code_00018392 plan");
ASSERT(SIZEOF(.tsl9_code_00018392) == 2, ".tsl9_code_00018392 size");
ASSERT(ADDR(.tsl9_code_00018394) == 0x18394, ".tsl9_code_00018394 plan");
ASSERT(SIZEOF(.tsl9_code_00018394) == 2, ".tsl9_code_00018394 size");
ASSERT(ADDR(.tsl9_code_00018396) == 0x18396, ".tsl9_code_00018396 plan");
ASSERT(SIZEOF(.tsl9_code_00018396) == 2, ".tsl9_code_00018396 size");
ASSERT(ADDR(.tsl9_code_00018398) == 0x18398, ".tsl9_code_00018398 plan");
ASSERT(SIZEOF(.tsl9_code_00018398) == 2, ".tsl9_code_00018398 size");
ASSERT(ADDR(.tsl9_code_0001839a) == 0x1839a, ".tsl9_code_0001839a plan");
ASSERT(SIZEOF(.tsl9_code_0001839a) == 2, ".tsl9_code_0001839a size");
ASSERT(ADDR(.tsl9_code_0001839c) == 0x1839c, ".tsl9_code_0001839c plan");
ASSERT(SIZEOF(.tsl9_code_0001839c) == 2, ".tsl9_code_0001839c size");
ASSERT(ADDR(.tsl9_code_0001839e) == 0x1839e, ".tsl9_code_0001839e plan");
ASSERT(SIZEOF(.tsl9_code_0001839e) == 2, ".tsl9_code_0001839e size");
ASSERT(ADDR(.tsl9_code_000183a0) == 0x183a0, ".tsl9_code_000183a0 plan");
ASSERT(SIZEOF(.tsl9_code_000183a0) == 2, ".tsl9_code_000183a0 size");
ASSERT(ADDR(.tsl9_code_000183a2) == 0x183a2, ".tsl9_code_000183a2 plan");
ASSERT(SIZEOF(.tsl9_code_000183a2) == 2, ".tsl9_code_000183a2 size");
ASSERT(ADDR(.tsl9_code_000183a4) == 0x183a4, ".tsl9_code_000183a4 plan");
ASSERT(SIZEOF(.tsl9_code_000183a4) == 2, ".tsl9_code_000183a4 size");
ASSERT(ADDR(.tsl9_code_000183a6) == 0x183a6, ".tsl9_code_000183a6 plan");
ASSERT(SIZEOF(.tsl9_code_000183a6) == 2, ".tsl9_code_000183a6 size");
ASSERT(ADDR(.tsl9_code_000183a8) == 0x183a8, ".tsl9_code_000183a8 plan");
ASSERT(SIZEOF(.tsl9_code_000183a8) == 2, ".tsl9_code_000183a8 size");
ASSERT(ADDR(.tsl9_code_000183aa) == 0x183aa, ".tsl9_code_000183aa plan");
ASSERT(SIZEOF(.tsl9_code_000183aa) == 2, ".tsl9_code_000183aa size");
ASSERT(ADDR(.tsl9_code_000183ac) == 0x183ac, ".tsl9_code_000183ac plan");
ASSERT(SIZEOF(.tsl9_code_000183ac) == 2, ".tsl9_code_000183ac size");
ASSERT(ADDR(.tsl9_code_000183ae) == 0x183ae, ".tsl9_code_000183ae plan");
ASSERT(SIZEOF(.tsl9_code_000183ae) == 2, ".tsl9_code_000183ae size");
ASSERT(ADDR(.tsl9_code_000183b0) == 0x183b0, ".tsl9_code_000183b0 plan");
ASSERT(SIZEOF(.tsl9_code_000183b0) == 2, ".tsl9_code_000183b0 size");
ASSERT(ADDR(.tsl9_code_000183b2) == 0x183b2, ".tsl9_code_000183b2 plan");
ASSERT(SIZEOF(.tsl9_code_000183b2) == 2, ".tsl9_code_000183b2 size");
ASSERT(ADDR(.tsl9_code_000183b4) == 0x183b4, ".tsl9_code_000183b4 plan");
ASSERT(SIZEOF(.tsl9_code_000183b4) == 2, ".tsl9_code_000183b4 size");
ASSERT(ADDR(.tsl9_code_000183b6) == 0x183b6, ".tsl9_code_000183b6 plan");
ASSERT(SIZEOF(.tsl9_code_000183b6) == 2, ".tsl9_code_000183b6 size");
ASSERT(ADDR(.tsl9_code_000183b8) == 0x183b8, ".tsl9_code_000183b8 plan");
ASSERT(SIZEOF(.tsl9_code_000183b8) == 2, ".tsl9_code_000183b8 size");
ASSERT(ADDR(.tsl9_code_000183bc) == 0x183bc, ".tsl9_code_000183bc plan");
ASSERT(SIZEOF(.tsl9_code_000183bc) == 2, ".tsl9_code_000183bc size");
ASSERT(ADDR(.tsl9_code_000183be) == 0x183be, ".tsl9_code_000183be plan");
ASSERT(SIZEOF(.tsl9_code_000183be) == 2, ".tsl9_code_000183be size");
ASSERT(ADDR(.tsl9_code_000183c2) == 0x183c2, ".tsl9_code_000183c2 plan");
ASSERT(SIZEOF(.tsl9_code_000183c2) == 2, ".tsl9_code_000183c2 size");
ASSERT(ADDR(.tsl9_code_000183c4) == 0x183c4, ".tsl9_code_000183c4 plan");
ASSERT(SIZEOF(.tsl9_code_000183c4) == 2, ".tsl9_code_000183c4 size");
ASSERT(ADDR(.tsl9_code_000183c6) == 0x183c6, ".tsl9_code_000183c6 plan");
ASSERT(SIZEOF(.tsl9_code_000183c6) == 2, ".tsl9_code_000183c6 size");
ASSERT(ADDR(.tsl9_code_000183c8) == 0x183c8, ".tsl9_code_000183c8 plan");
ASSERT(SIZEOF(.tsl9_code_000183c8) == 2, ".tsl9_code_000183c8 size");
ASSERT(ADDR(.tsl9_code_000183ca) == 0x183ca, ".tsl9_code_000183ca plan");
ASSERT(SIZEOF(.tsl9_code_000183ca) == 2, ".tsl9_code_000183ca size");
ASSERT(ADDR(.tsl9_code_000183ce) == 0x183ce, ".tsl9_code_000183ce plan");
ASSERT(SIZEOF(.tsl9_code_000183ce) == 2, ".tsl9_code_000183ce size");
ASSERT(ADDR(.tsl9_code_000183d0) == 0x183d0, ".tsl9_code_000183d0 plan");
ASSERT(SIZEOF(.tsl9_code_000183d0) == 2, ".tsl9_code_000183d0 size");
ASSERT(ADDR(.tsl9_code_000183d2) == 0x183d2, ".tsl9_code_000183d2 plan");
ASSERT(SIZEOF(.tsl9_code_000183d2) == 2, ".tsl9_code_000183d2 size");
ASSERT(ADDR(.tsl9_code_000183d4) == 0x183d4, ".tsl9_code_000183d4 plan");
ASSERT(SIZEOF(.tsl9_code_000183d4) == 2, ".tsl9_code_000183d4 size");
ASSERT(ADDR(.tsl9_code_000183d6) == 0x183d6, ".tsl9_code_000183d6 plan");
ASSERT(SIZEOF(.tsl9_code_000183d6) == 2, ".tsl9_code_000183d6 size");
ASSERT(ADDR(.tsl9_code_000183d8) == 0x183d8, ".tsl9_code_000183d8 plan");
ASSERT(SIZEOF(.tsl9_code_000183d8) == 2, ".tsl9_code_000183d8 size");
ASSERT(ADDR(.tsl9_code_000183da) == 0x183da, ".tsl9_code_000183da plan");
ASSERT(SIZEOF(.tsl9_code_000183da) == 2, ".tsl9_code_000183da size");
ASSERT(ADDR(.tsl9_code_000183dc) == 0x183dc, ".tsl9_code_000183dc plan");
ASSERT(SIZEOF(.tsl9_code_000183dc) == 2, ".tsl9_code_000183dc size");
ASSERT(ADDR(.tsl9_code_000183de) == 0x183de, ".tsl9_code_000183de plan");
ASSERT(SIZEOF(.tsl9_code_000183de) == 2, ".tsl9_code_000183de size");
ASSERT(ADDR(.tsl9_code_000183e0) == 0x183e0, ".tsl9_code_000183e0 plan");
ASSERT(SIZEOF(.tsl9_code_000183e0) == 2, ".tsl9_code_000183e0 size");
ASSERT(ADDR(.tsl9_code_000183e2) == 0x183e2, ".tsl9_code_000183e2 plan");
ASSERT(SIZEOF(.tsl9_code_000183e2) == 2, ".tsl9_code_000183e2 size");
ASSERT(ADDR(.tsl9_code_000183e6) == 0x183e6, ".tsl9_code_000183e6 plan");
ASSERT(SIZEOF(.tsl9_code_000183e6) == 2, ".tsl9_code_000183e6 size");
ASSERT(ADDR(.tsl9_code_000183e8) == 0x183e8, ".tsl9_code_000183e8 plan");
ASSERT(SIZEOF(.tsl9_code_000183e8) == 2, ".tsl9_code_000183e8 size");
ASSERT(ADDR(.tsl9_code_000183ea) == 0x183ea, ".tsl9_code_000183ea plan");
ASSERT(SIZEOF(.tsl9_code_000183ea) == 2, ".tsl9_code_000183ea size");
ASSERT(ADDR(.tsl9_code_000183ec) == 0x183ec, ".tsl9_code_000183ec plan");
ASSERT(SIZEOF(.tsl9_code_000183ec) == 2, ".tsl9_code_000183ec size");
ASSERT(ADDR(.tsl9_code_000183ee) == 0x183ee, ".tsl9_code_000183ee plan");
ASSERT(SIZEOF(.tsl9_code_000183ee) == 2, ".tsl9_code_000183ee size");
ASSERT(ADDR(.tsl9_code_000183f4) == 0x183f4, ".tsl9_code_000183f4 plan");
ASSERT(SIZEOF(.tsl9_code_000183f4) == 2, ".tsl9_code_000183f4 size");
ASSERT(ADDR(.tsl9_code_000183f6) == 0x183f6, ".tsl9_code_000183f6 plan");
ASSERT(SIZEOF(.tsl9_code_000183f6) == 2, ".tsl9_code_000183f6 size");
ASSERT(ADDR(.tsl9_code_000183f8) == 0x183f8, ".tsl9_code_000183f8 plan");
ASSERT(SIZEOF(.tsl9_code_000183f8) == 2, ".tsl9_code_000183f8 size");
ASSERT(ADDR(.tsl9_code_000183fa) == 0x183fa, ".tsl9_code_000183fa plan");
ASSERT(SIZEOF(.tsl9_code_000183fa) == 2, ".tsl9_code_000183fa size");
ASSERT(ADDR(.tsl9_code_000183fc) == 0x183fc, ".tsl9_code_000183fc plan");
ASSERT(SIZEOF(.tsl9_code_000183fc) == 2, ".tsl9_code_000183fc size");
ASSERT(ADDR(.tsl9_code_000183fe) == 0x183fe, ".tsl9_code_000183fe plan");
ASSERT(SIZEOF(.tsl9_code_000183fe) == 148, ".tsl9_code_000183fe size");
ASSERT(ADDR(.tsl9_code_00018492) == 0x18492, ".tsl9_code_00018492 plan");
ASSERT(SIZEOF(.tsl9_code_00018492) == 12, ".tsl9_code_00018492 size");
ASSERT(ADDR(.tsl9_code_0001849e) == 0x1849e, ".tsl9_code_0001849e plan");
ASSERT(SIZEOF(.tsl9_code_0001849e) == 234, ".tsl9_code_0001849e size");
ASSERT(ADDR(.tsl9_code_00018588) == 0x18588, ".tsl9_code_00018588 plan");
ASSERT(SIZEOF(.tsl9_code_00018588) == 174, ".tsl9_code_00018588 size");
ASSERT(ADDR(.tsl9_code_00018636) == 0x18636, ".tsl9_code_00018636 plan");
ASSERT(SIZEOF(.tsl9_code_00018636) == 76, ".tsl9_code_00018636 size");
ASSERT(ADDR(.tsl9_code_00018682) == 0x18682, ".tsl9_code_00018682 plan");
ASSERT(SIZEOF(.tsl9_code_00018682) == 88, ".tsl9_code_00018682 size");
ASSERT(ADDR(.tsl9_code_000186da) == 0x186da, ".tsl9_code_000186da plan");
ASSERT(SIZEOF(.tsl9_code_000186da) == 16, ".tsl9_code_000186da size");
ASSERT(ADDR(.tsl9_code_000186ea) == 0x186ea, ".tsl9_code_000186ea plan");
ASSERT(SIZEOF(.tsl9_code_000186ea) == 24, ".tsl9_code_000186ea size");
ASSERT(ADDR(.tsl9_code_00018702) == 0x18702, ".tsl9_code_00018702 plan");
ASSERT(SIZEOF(.tsl9_code_00018702) == 184, ".tsl9_code_00018702 size");
ASSERT(ADDR(.tsl9_code_000187ba) == 0x187ba, ".tsl9_code_000187ba plan");
ASSERT(SIZEOF(.tsl9_code_000187ba) == 8, ".tsl9_code_000187ba size");
ASSERT(ADDR(.tsl9_code_000187c2) == 0x187c2, ".tsl9_code_000187c2 plan");
ASSERT(SIZEOF(.tsl9_code_000187c2) == 32, ".tsl9_code_000187c2 size");
ASSERT(ADDR(.tsl9_code_000187e2) == 0x187e2, ".tsl9_code_000187e2 plan");
ASSERT(SIZEOF(.tsl9_code_000187e2) == 10, ".tsl9_code_000187e2 size");
ASSERT(ADDR(.tsl9_code_000187ec) == 0x187ec, ".tsl9_code_000187ec plan");
ASSERT(SIZEOF(.tsl9_code_000187ec) == 24, ".tsl9_code_000187ec size");
ASSERT(ADDR(.tsl9_code_00018804) == 0x18804, ".tsl9_code_00018804 plan");
ASSERT(SIZEOF(.tsl9_code_00018804) == 242, ".tsl9_code_00018804 size");
ASSERT(ADDR(.tsl9_code_000188f6) == 0x188f6, ".tsl9_code_000188f6 plan");
ASSERT(SIZEOF(.tsl9_code_000188f6) == 258, ".tsl9_code_000188f6 size");
ASSERT(ADDR(.tsl9_code_000189f8) == 0x189f8, ".tsl9_code_000189f8 plan");
ASSERT(SIZEOF(.tsl9_code_000189f8) == 212, ".tsl9_code_000189f8 size");
ASSERT(ADDR(.tsl9_code_00018acc) == 0x18acc, ".tsl9_code_00018acc plan");
ASSERT(SIZEOF(.tsl9_code_00018acc) == 164, ".tsl9_code_00018acc size");
ASSERT(ADDR(.tsl9_code_00018b70) == 0x18b70, ".tsl9_code_00018b70 plan");
ASSERT(SIZEOF(.tsl9_code_00018b70) == 106, ".tsl9_code_00018b70 size");
ASSERT(ADDR(.tsl9_code_00018bda) == 0x18bda, ".tsl9_code_00018bda plan");
ASSERT(SIZEOF(.tsl9_code_00018bda) == 10, ".tsl9_code_00018bda size");
ASSERT(ADDR(.tsl9_code_00018be4) == 0x18be4, ".tsl9_code_00018be4 plan");
ASSERT(SIZEOF(.tsl9_code_00018be4) == 8, ".tsl9_code_00018be4 size");
ASSERT(ADDR(.tsl9_code_00018bec) == 0x18bec, ".tsl9_code_00018bec plan");
ASSERT(SIZEOF(.tsl9_code_00018bec) == 30, ".tsl9_code_00018bec size");
ASSERT(ADDR(.tsl9_code_00018c0a) == 0x18c0a, ".tsl9_code_00018c0a plan");
ASSERT(SIZEOF(.tsl9_code_00018c0a) == 14, ".tsl9_code_00018c0a size");
ASSERT(ADDR(.tsl9_code_00018c18) == 0x18c18, ".tsl9_code_00018c18 plan");
ASSERT(SIZEOF(.tsl9_code_00018c18) == 46, ".tsl9_code_00018c18 size");
ASSERT(ADDR(.tsl9_code_00018c46) == 0x18c46, ".tsl9_code_00018c46 plan");
ASSERT(SIZEOF(.tsl9_code_00018c46) == 100, ".tsl9_code_00018c46 size");
ASSERT(ADDR(.tsl9_code_00018caa) == 0x18caa, ".tsl9_code_00018caa plan");
ASSERT(SIZEOF(.tsl9_code_00018caa) == 50, ".tsl9_code_00018caa size");
ASSERT(ADDR(.tsl9_code_00018cdc) == 0x18cdc, ".tsl9_code_00018cdc plan");
ASSERT(SIZEOF(.tsl9_code_00018cdc) == 194, ".tsl9_code_00018cdc size");
ASSERT(ADDR(.tsl9_code_00018d9e) == 0x18d9e, ".tsl9_code_00018d9e plan");
ASSERT(SIZEOF(.tsl9_code_00018d9e) == 44, ".tsl9_code_00018d9e size");
ASSERT(ADDR(.tsl9_code_00018dca) == 0x18dca, ".tsl9_code_00018dca plan");
ASSERT(SIZEOF(.tsl9_code_00018dca) == 22, ".tsl9_code_00018dca size");
ASSERT(ADDR(.tsl9_code_00018de0) == 0x18de0, ".tsl9_code_00018de0 plan");
ASSERT(SIZEOF(.tsl9_code_00018de0) == 18, ".tsl9_code_00018de0 size");
ASSERT(ADDR(.tsl9_code_00018df2) == 0x18df2, ".tsl9_code_00018df2 plan");
ASSERT(SIZEOF(.tsl9_code_00018df2) == 40, ".tsl9_code_00018df2 size");
ASSERT(ADDR(.tsl9_code_00018e1a) == 0x18e1a, ".tsl9_code_00018e1a plan");
ASSERT(SIZEOF(.tsl9_code_00018e1a) == 20, ".tsl9_code_00018e1a size");
ASSERT(ADDR(.tsl9_code_00018e2e) == 0x18e2e, ".tsl9_code_00018e2e plan");
ASSERT(SIZEOF(.tsl9_code_00018e2e) == 12, ".tsl9_code_00018e2e size");
ASSERT(ADDR(.tsl9_code_00018e3a) == 0x18e3a, ".tsl9_code_00018e3a plan");
ASSERT(SIZEOF(.tsl9_code_00018e3a) == 32, ".tsl9_code_00018e3a size");
ASSERT(ADDR(.tsl9_code_00018e5a) == 0x18e5a, ".tsl9_code_00018e5a plan");
ASSERT(SIZEOF(.tsl9_code_00018e5a) == 30, ".tsl9_code_00018e5a size");
ASSERT(ADDR(.tsl9_code_00018e78) == 0x18e78, ".tsl9_code_00018e78 plan");
ASSERT(SIZEOF(.tsl9_code_00018e78) == 30, ".tsl9_code_00018e78 size");
ASSERT(ADDR(.tsl9_code_00018e96) == 0x18e96, ".tsl9_code_00018e96 plan");
ASSERT(SIZEOF(.tsl9_code_00018e96) == 30, ".tsl9_code_00018e96 size");
ASSERT(ADDR(.tsl9_code_00018eb4) == 0x18eb4, ".tsl9_code_00018eb4 plan");
ASSERT(SIZEOF(.tsl9_code_00018eb4) == 30, ".tsl9_code_00018eb4 size");
ASSERT(ADDR(.tsl9_code_00018ed2) == 0x18ed2, ".tsl9_code_00018ed2 plan");
ASSERT(SIZEOF(.tsl9_code_00018ed2) == 30, ".tsl9_code_00018ed2 size");
ASSERT(ADDR(.tsl9_code_00018ef0) == 0x18ef0, ".tsl9_code_00018ef0 plan");
ASSERT(SIZEOF(.tsl9_code_00018ef0) == 18, ".tsl9_code_00018ef0 size");
ASSERT(ADDR(.tsl9_code_00018f02) == 0x18f02, ".tsl9_code_00018f02 plan");
ASSERT(SIZEOF(.tsl9_code_00018f02) == 24, ".tsl9_code_00018f02 size");
ASSERT(ADDR(.tsl9_code_00018f1a) == 0x18f1a, ".tsl9_code_00018f1a plan");
ASSERT(SIZEOF(.tsl9_code_00018f1a) == 90, ".tsl9_code_00018f1a size");
ASSERT(ADDR(.tsl9_code_00018f74) == 0x18f74, ".tsl9_code_00018f74 plan");
ASSERT(SIZEOF(.tsl9_code_00018f74) == 40, ".tsl9_code_00018f74 size");
ASSERT(ADDR(.tsl9_code_00018f9c) == 0x18f9c, ".tsl9_code_00018f9c plan");
ASSERT(SIZEOF(.tsl9_code_00018f9c) == 42, ".tsl9_code_00018f9c size");
ASSERT(ADDR(.tsl9_code_00018fc6) == 0x18fc6, ".tsl9_code_00018fc6 plan");
ASSERT(SIZEOF(.tsl9_code_00018fc6) == 16, ".tsl9_code_00018fc6 size");
ASSERT(ADDR(.tsl9_code_00018fd6) == 0x18fd6, ".tsl9_code_00018fd6 plan");
ASSERT(SIZEOF(.tsl9_code_00018fd6) == 20, ".tsl9_code_00018fd6 size");
ASSERT(ADDR(.tsl9_code_00018fea) == 0x18fea, ".tsl9_code_00018fea plan");
ASSERT(SIZEOF(.tsl9_code_00018fea) == 4, ".tsl9_code_00018fea size");
ASSERT(ADDR(.tsl9_code_00018fee) == 0x18fee, ".tsl9_code_00018fee plan");
ASSERT(SIZEOF(.tsl9_code_00018fee) == 1066, ".tsl9_code_00018fee size");
ASSERT(ADDR(.tsl9_code_00019418) == 0x19418, ".tsl9_code_00019418 plan");
ASSERT(SIZEOF(.tsl9_code_00019418) == 90, ".tsl9_code_00019418 size");
ASSERT(ADDR(.tsl9_code_00019472) == 0x19472, ".tsl9_code_00019472 plan");
ASSERT(SIZEOF(.tsl9_code_00019472) == 30, ".tsl9_code_00019472 size");
ASSERT(ADDR(.tsl9_code_00019490) == 0x19490, ".tsl9_code_00019490 plan");
ASSERT(SIZEOF(.tsl9_code_00019490) == 40, ".tsl9_code_00019490 size");
ASSERT(ADDR(.tsl9_code_000194b8) == 0x194b8, ".tsl9_code_000194b8 plan");
ASSERT(SIZEOF(.tsl9_code_000194b8) == 54, ".tsl9_code_000194b8 size");
ASSERT(ADDR(.tsl9_code_000194ee) == 0x194ee, ".tsl9_code_000194ee plan");
ASSERT(SIZEOF(.tsl9_code_000194ee) == 30, ".tsl9_code_000194ee size");
ASSERT(ADDR(.tsl9_code_0001950c) == 0x1950c, ".tsl9_code_0001950c plan");
ASSERT(SIZEOF(.tsl9_code_0001950c) == 6, ".tsl9_code_0001950c size");
ASSERT(ADDR(.tsl9_code_00019512) == 0x19512, ".tsl9_code_00019512 plan");
ASSERT(SIZEOF(.tsl9_code_00019512) == 50, ".tsl9_code_00019512 size");
ASSERT(ADDR(.tsl9_code_00019544) == 0x19544, ".tsl9_code_00019544 plan");
ASSERT(SIZEOF(.tsl9_code_00019544) == 364, ".tsl9_code_00019544 size");
ASSERT(ADDR(.tsl9_code_000196b0) == 0x196b0, ".tsl9_code_000196b0 plan");
ASSERT(SIZEOF(.tsl9_code_000196b0) == 134, ".tsl9_code_000196b0 size");
ASSERT(ADDR(.tsl9_code_00019736) == 0x19736, ".tsl9_code_00019736 plan");
ASSERT(SIZEOF(.tsl9_code_00019736) == 308, ".tsl9_code_00019736 size");
ASSERT(ADDR(.tsl9_code_0001986a) == 0x1986a, ".tsl9_code_0001986a plan");
ASSERT(SIZEOF(.tsl9_code_0001986a) == 64, ".tsl9_code_0001986a size");
ASSERT(ADDR(.tsl9_code_000198aa) == 0x198aa, ".tsl9_code_000198aa plan");
ASSERT(SIZEOF(.tsl9_code_000198aa) == 126, ".tsl9_code_000198aa size");
ASSERT(ADDR(.tsl9_code_00019928) == 0x19928, ".tsl9_code_00019928 plan");
ASSERT(SIZEOF(.tsl9_code_00019928) == 28, ".tsl9_code_00019928 size");
ASSERT(ADDR(.tsl9_code_00019944) == 0x19944, ".tsl9_code_00019944 plan");
ASSERT(SIZEOF(.tsl9_code_00019944) == 182, ".tsl9_code_00019944 size");
ASSERT(ADDR(.tsl9_ro_00019a84) == 0x19a84, ".tsl9_ro_00019a84 plan");
ASSERT(SIZEOF(.tsl9_ro_00019a84) == 13, ".tsl9_ro_00019a84 size");
ASSERT(ADDR(.tsl9_ro_0001a318) == 0x1a318, ".tsl9_ro_0001a318 plan");
ASSERT(SIZEOF(.tsl9_ro_0001a318) == 28, ".tsl9_ro_0001a318 size");
ASSERT(ADDR(.tsl9_ro_0001a33c) == 0x1a33c, ".tsl9_ro_0001a33c plan");
ASSERT(SIZEOF(.tsl9_ro_0001a33c) == 28, ".tsl9_ro_0001a33c size");
ASSERT(ADDR(.tsl9_ro_0001a358) == 0x1a358, ".tsl9_ro_0001a358 plan");
ASSERT(SIZEOF(.tsl9_ro_0001a358) == 32, ".tsl9_ro_0001a358 size");
ASSERT(ADDR(.tsl9_ro_0001a378) == 0x1a378, ".tsl9_ro_0001a378 plan");
ASSERT(SIZEOF(.tsl9_ro_0001a378) == 1012, ".tsl9_ro_0001a378 size");

/* R71 additional original callback; all earlier layout plans retained. */
SECTIONS { .tsl9_code_0000aeec 0xAEEC : { KEEP(*(.text.tsl9_runtime_unported_aeec)) } }
ASSERT(ADDR(.tsl9_code_0000aeec) == 0xAEEC, "AEEC original plan");
ASSERT(SIZEOF(.tsl9_code_0000aeec) == 44, "AEEC exact code size");

/* R72 bounded original callback; remaining original gaps stay unfilled. */
SECTIONS { .tsl9_code_000087c4 0x87C4 : { KEEP(*(.text.tsl9_runtime_unported_87c4)) } }
ASSERT(ADDR(.tsl9_code_000087c4) == 0x87C4, "87C4 original plan");
ASSERT(SIZEOF(.tsl9_code_000087c4) == 632, "87C4 exact code size");


/* R73 bounded direct-only code closure. Remaining address/data/ROM obligations stay external. */
SECTIONS { .tsl9_code_000081de 0x81DE : { KEEP(*(.text.tsl9_runtime_unported_81de)) } }
ASSERT(ADDR(.tsl9_code_000081de) == 0x81DE, "tsl9_runtime_unported_81de plan");
ASSERT(SIZEOF(.tsl9_code_000081de) == 16, "tsl9_runtime_unported_81de exact size");
SECTIONS { .tsl9_code_0000a128 0xA128 : { KEEP(*(.text.tsl9_runtime_unported_a128)) } }
ASSERT(ADDR(.tsl9_code_0000a128) == 0xA128, "tsl9_runtime_unported_a128 plan");
ASSERT(SIZEOF(.tsl9_code_0000a128) == 230, "tsl9_runtime_unported_a128 exact size");
SECTIONS { .tsl9_code_0000a212 0xA212 : { KEEP(*(.text.tsl9_runtime_unported_a212)) } }
ASSERT(ADDR(.tsl9_code_0000a212) == 0xA212, "tsl9_runtime_unported_a212 plan");
ASSERT(SIZEOF(.tsl9_code_0000a212) == 142, "tsl9_runtime_unported_a212 exact size");
SECTIONS { .tsl9_code_0000a886 0xA886 : { KEEP(*(.text.tsl9_runtime_unported_a886)) } }
ASSERT(ADDR(.tsl9_code_0000a886) == 0xA886, "tsl9_runtime_unported_a886 plan");
ASSERT(SIZEOF(.tsl9_code_0000a886) == 14, "tsl9_runtime_unported_a886 exact size");
SECTIONS { .tsl9_code_0000ab12 0xAB12 : { KEEP(*(.text.tsl9_runtime_unported_ab12)) } }
ASSERT(ADDR(.tsl9_code_0000ab12) == 0xAB12, "tsl9_runtime_unported_ab12 plan");
ASSERT(SIZEOF(.tsl9_code_0000ab12) == 10, "tsl9_runtime_unported_ab12 exact size");
SECTIONS { .tsl9_code_0000afc0 0xAFC0 : { KEEP(*(.text.tsl9_runtime_unported_afc0)) } }
ASSERT(ADDR(.tsl9_code_0000afc0) == 0xAFC0, "tsl9_runtime_unported_afc0 plan");
ASSERT(SIZEOF(.tsl9_code_0000afc0) == 6, "tsl9_runtime_unported_afc0 exact size");
SECTIONS { .tsl9_code_0000b3de 0xB3DE : { KEEP(*(.text.tsl9_runtime_unported_b3de)) } }
ASSERT(ADDR(.tsl9_code_0000b3de) == 0xB3DE, "tsl9_runtime_unported_b3de plan");
ASSERT(SIZEOF(.tsl9_code_0000b3de) == 18, "tsl9_runtime_unported_b3de exact size");
SECTIONS { .tsl9_code_0000b574 0xB574 : { KEEP(*(.text.tsl9_runtime_unported_b574)) } }
ASSERT(ADDR(.tsl9_code_0000b574) == 0xB574, "tsl9_runtime_unported_b574 plan");
ASSERT(SIZEOF(.tsl9_code_0000b574) == 10, "tsl9_runtime_unported_b574 exact size");
SECTIONS { .tsl9_code_0000c1f6 0xC1F6 : { KEEP(*(.text.tsl9_runtime_unported_c1f6)) } }
ASSERT(ADDR(.tsl9_code_0000c1f6) == 0xC1F6, "tsl9_runtime_unported_c1f6 plan");
ASSERT(SIZEOF(.tsl9_code_0000c1f6) == 10, "tsl9_runtime_unported_c1f6 exact size");
SECTIONS { .tsl9_code_0000cbae 0xCBAE : { KEEP(*(.text.tsl9_runtime_unported_cbae)) } }
ASSERT(ADDR(.tsl9_code_0000cbae) == 0xCBAE, "tsl9_runtime_unported_cbae plan");
ASSERT(SIZEOF(.tsl9_code_0000cbae) == 10, "tsl9_runtime_unported_cbae exact size");
SECTIONS { .tsl9_code_0000ceba 0xCEBA : { KEEP(*(.text.tsl9_runtime_unported_ceba)) } }
ASSERT(ADDR(.tsl9_code_0000ceba) == 0xCEBA, "tsl9_runtime_unported_ceba plan");
ASSERT(SIZEOF(.tsl9_code_0000ceba) == 32, "tsl9_runtime_unported_ceba exact size");
SECTIONS { .tsl9_code_0000d006 0xD006 : { KEEP(*(.text.tsl9_runtime_unported_d006)) } }
ASSERT(ADDR(.tsl9_code_0000d006) == 0xD006, "tsl9_runtime_unported_d006 plan");
ASSERT(SIZEOF(.tsl9_code_0000d006) == 10, "tsl9_runtime_unported_d006 exact size");
SECTIONS { .tsl9_code_0000d16e 0xD16E : { KEEP(*(.text.tsl9_runtime_unported_d16e)) } }
ASSERT(ADDR(.tsl9_code_0000d16e) == 0xD16E, "tsl9_runtime_unported_d16e plan");
ASSERT(SIZEOF(.tsl9_code_0000d16e) == 14, "tsl9_runtime_unported_d16e exact size");
SECTIONS { .tsl9_code_0000d24c 0xD24C : { KEEP(*(.text.tsl9_runtime_unported_d24c)) } }
ASSERT(ADDR(.tsl9_code_0000d24c) == 0xD24C, "tsl9_runtime_unported_d24c plan");
ASSERT(SIZEOF(.tsl9_code_0000d24c) == 14, "tsl9_runtime_unported_d24c exact size");
SECTIONS { .tsl9_code_0000f564 0xF564 : { KEEP(*(.text.tsl9_runtime_unported_f564)) } }
ASSERT(ADDR(.tsl9_code_0000f564) == 0xF564, "tsl9_runtime_unported_f564 plan");
ASSERT(SIZEOF(.tsl9_code_0000f564) == 10, "tsl9_runtime_unported_f564 exact size");
SECTIONS { .tsl9_code_0000f596 0xF596 : { KEEP(*(.text.tsl9_runtime_unported_f596)) } }
ASSERT(ADDR(.tsl9_code_0000f596) == 0xF596, "tsl9_runtime_unported_f596 plan");
ASSERT(SIZEOF(.tsl9_code_0000f596) == 10, "tsl9_runtime_unported_f596 exact size");
SECTIONS { .tsl9_code_0000f5c8 0xF5C8 : { KEEP(*(.text.tsl9_runtime_unported_f5c8)) } }
ASSERT(ADDR(.tsl9_code_0000f5c8) == 0xF5C8, "tsl9_runtime_unported_f5c8 plan");
ASSERT(SIZEOF(.tsl9_code_0000f5c8) == 10, "tsl9_runtime_unported_f5c8 exact size");
SECTIONS { .tsl9_code_0000f5fa 0xF5FA : { KEEP(*(.text.tsl9_runtime_unported_f5fa)) } }
ASSERT(ADDR(.tsl9_code_0000f5fa) == 0xF5FA, "tsl9_runtime_unported_f5fa plan");
ASSERT(SIZEOF(.tsl9_code_0000f5fa) == 10, "tsl9_runtime_unported_f5fa exact size");
SECTIONS { .tsl9_code_0000f848 0xF848 : { KEEP(*(.text.tsl9_runtime_unported_f848)) } }
ASSERT(ADDR(.tsl9_code_0000f848) == 0xF848, "tsl9_runtime_unported_f848 plan");
ASSERT(SIZEOF(.tsl9_code_0000f848) == 6, "tsl9_runtime_unported_f848 exact size");
SECTIONS { .tsl9_code_0000f8e0 0xF8E0 : { KEEP(*(.text.tsl9_runtime_unported_f8e0)) } }
ASSERT(ADDR(.tsl9_code_0000f8e0) == 0xF8E0, "tsl9_runtime_unported_f8e0 plan");
ASSERT(SIZEOF(.tsl9_code_0000f8e0) == 6, "tsl9_runtime_unported_f8e0 exact size");
SECTIONS { .tsl9_code_0000f8ec 0xF8EC : { KEEP(*(.text.tsl9_runtime_unported_f8ec)) } }
ASSERT(ADDR(.tsl9_code_0000f8ec) == 0xF8EC, "tsl9_runtime_unported_f8ec plan");
ASSERT(SIZEOF(.tsl9_code_0000f8ec) == 6, "tsl9_runtime_unported_f8ec exact size");
SECTIONS { .tsl9_code_00013160 0x13160 : { KEEP(*(.text.tsl9_runtime_unported_13160)) } }
ASSERT(ADDR(.tsl9_code_00013160) == 0x13160, "tsl9_runtime_unported_13160 plan");
ASSERT(SIZEOF(.tsl9_code_00013160) == 666, "tsl9_runtime_unported_13160 exact size");
SECTIONS { .tsl9_code_00013b5c 0x13B5C : { KEEP(*(.text.tsl9_runtime_unported_13b5c)) } }
ASSERT(ADDR(.tsl9_code_00013b5c) == 0x13B5C, "tsl9_runtime_unported_13b5c plan");
ASSERT(SIZEOF(.tsl9_code_00013b5c) == 140, "tsl9_runtime_unported_13b5c exact size");
SECTIONS { .tsl9_code_000168c4 0x168C4 : { KEEP(*(.text.tsl9_runtime_unported_168c4)) } }
ASSERT(ADDR(.tsl9_code_000168c4) == 0x168C4, "tsl9_runtime_unported_168c4 plan");
ASSERT(SIZEOF(.tsl9_code_000168c4) == 44, "tsl9_runtime_unported_168c4 exact size");
SECTIONS { .tsl9_code_00016b78 0x16B78 : { KEEP(*(.text.tsl9_runtime_unported_16b78)) } }
ASSERT(ADDR(.tsl9_code_00016b78) == 0x16B78, "tsl9_runtime_unported_16b78 plan");
ASSERT(SIZEOF(.tsl9_code_00016b78) == 124, "tsl9_runtime_unported_16b78 exact size");
SECTIONS { .tsl9_code_00016bf4 0x16BF4 : { KEEP(*(.text.tsl9_runtime_unported_16bf4)) } }
ASSERT(ADDR(.tsl9_code_00016bf4) == 0x16BF4, "tsl9_runtime_unported_16bf4 plan");
ASSERT(SIZEOF(.tsl9_code_00016bf4) == 120, "tsl9_runtime_unported_16bf4 exact size");
SECTIONS { .tsl9_code_00016c6c 0x16C6C : { KEEP(*(.text.tsl9_runtime_unported_16c6c)) } }
ASSERT(ADDR(.tsl9_code_00016c6c) == 0x16C6C, "tsl9_runtime_unported_16c6c plan");
ASSERT(SIZEOF(.tsl9_code_00016c6c) == 182, "tsl9_runtime_unported_16c6c exact size");
SECTIONS { .tsl9_code_00016f26 0x16F26 : { KEEP(*(.text.tsl9_runtime_unported_16f26)) } }
ASSERT(ADDR(.tsl9_code_00016f26) == 0x16F26, "tsl9_runtime_unported_16f26 plan");
ASSERT(SIZEOF(.tsl9_code_00016f26) == 36, "tsl9_runtime_unported_16f26 exact size");
SECTIONS { .tsl9_code_000170e2 0x170E2 : { KEEP(*(.text.tsl9_runtime_unported_170e2)) } }
ASSERT(ADDR(.tsl9_code_000170e2) == 0x170E2, "tsl9_runtime_unported_170e2 plan");
ASSERT(SIZEOF(.tsl9_code_000170e2) == 148, "tsl9_runtime_unported_170e2 exact size");
SECTIONS { .tsl9_code_00017f68 0x17F68 : { KEEP(*(.text.tsl9_runtime_unported_17f68)) } }
ASSERT(ADDR(.tsl9_code_00017f68) == 0x17F68, "tsl9_runtime_unported_17f68 plan");
ASSERT(SIZEOF(.tsl9_code_00017f68) == 10, "tsl9_runtime_unported_17f68 exact size");

/* R74 exact direct-only66body closure; no unknown gap fill. */
SECTIONS { .tsl9_code_000081f8 0x81F8 : { KEEP(*(.text.tsl9_runtime_unported_81f8)) } }
ASSERT(ADDR(.tsl9_code_000081f8) == 0x81F8, "tsl9_runtime_unported_81f8 plan");
ASSERT(SIZEOF(.tsl9_code_000081f8) == 10, "tsl9_runtime_unported_81f8 exact size");
SECTIONS { .tsl9_code_00009e8e 0x9E8E : { KEEP(*(.text.tsl9_runtime_unported_9e8e)) } }
ASSERT(ADDR(.tsl9_code_00009e8e) == 0x9E8E, "tsl9_runtime_unported_9e8e plan");
ASSERT(SIZEOF(.tsl9_code_00009e8e) == 6, "tsl9_runtime_unported_9e8e exact size");
SECTIONS { .tsl9_code_0000a894 0xA894 : { KEEP(*(.text.tsl9_runtime_unported_a894)) } }
ASSERT(ADDR(.tsl9_code_0000a894) == 0xA894, "tsl9_runtime_unported_a894 plan");
ASSERT(SIZEOF(.tsl9_code_0000a894) == 70, "tsl9_runtime_unported_a894 exact size");
SECTIONS { .tsl9_code_0000a8da 0xA8DA : { KEEP(*(.text.tsl9_runtime_unported_a8da)) } }
ASSERT(ADDR(.tsl9_code_0000a8da) == 0xA8DA, "tsl9_runtime_unported_a8da plan");
ASSERT(SIZEOF(.tsl9_code_0000a8da) == 34, "tsl9_runtime_unported_a8da exact size");
SECTIONS { .tsl9_code_0000aafe 0xAAFE : { KEEP(*(.text.tsl9_runtime_unported_aafe)) } }
ASSERT(ADDR(.tsl9_code_0000aafe) == 0xAAFE, "tsl9_runtime_unported_aafe plan");
ASSERT(SIZEOF(.tsl9_code_0000aafe) == 10, "tsl9_runtime_unported_aafe exact size");
SECTIONS { .tsl9_code_0000ab08 0xAB08 : { KEEP(*(.text.tsl9_runtime_unported_ab08)) } }
ASSERT(ADDR(.tsl9_code_0000ab08) == 0xAB08, "tsl9_runtime_unported_ab08 plan");
ASSERT(SIZEOF(.tsl9_code_0000ab08) == 10, "tsl9_runtime_unported_ab08 exact size");
SECTIONS { .tsl9_code_0000aea4 0xAEA4 : { KEEP(*(.text.tsl9_runtime_unported_aea4)) } }
ASSERT(ADDR(.tsl9_code_0000aea4) == 0xAEA4, "tsl9_runtime_unported_aea4 plan");
ASSERT(SIZEOF(.tsl9_code_0000aea4) == 50, "tsl9_runtime_unported_aea4 exact size");
SECTIONS { .tsl9_code_0000b228 0xB228 : { KEEP(*(.text.tsl9_runtime_unported_b228)) } }
ASSERT(ADDR(.tsl9_code_0000b228) == 0xB228, "tsl9_runtime_unported_b228 plan");
ASSERT(SIZEOF(.tsl9_code_0000b228) == 10, "tsl9_runtime_unported_b228 exact size");
SECTIONS { .tsl9_code_0000b232 0xB232 : { KEEP(*(.text.tsl9_runtime_unported_b232)) } }
ASSERT(ADDR(.tsl9_code_0000b232) == 0xB232, "tsl9_runtime_unported_b232 plan");
ASSERT(SIZEOF(.tsl9_code_0000b232) == 10, "tsl9_runtime_unported_b232 exact size");
SECTIONS { .tsl9_code_0000b23c 0xB23C : { KEEP(*(.text.tsl9_runtime_unported_b23c)) } }
ASSERT(ADDR(.tsl9_code_0000b23c) == 0xB23C, "tsl9_runtime_unported_b23c plan");
ASSERT(SIZEOF(.tsl9_code_0000b23c) == 10, "tsl9_runtime_unported_b23c exact size");
SECTIONS { .tsl9_code_0000b246 0xB246 : { KEEP(*(.text.tsl9_runtime_unported_b246)) } }
ASSERT(ADDR(.tsl9_code_0000b246) == 0xB246, "tsl9_runtime_unported_b246 plan");
ASSERT(SIZEOF(.tsl9_code_0000b246) == 10, "tsl9_runtime_unported_b246 exact size");
SECTIONS { .tsl9_code_0000c2fe 0xC2FE : { KEEP(*(.text.tsl9_runtime_unported_c2fe)) } }
ASSERT(ADDR(.tsl9_code_0000c2fe) == 0xC2FE, "tsl9_runtime_unported_c2fe plan");
ASSERT(SIZEOF(.tsl9_code_0000c2fe) == 16, "tsl9_runtime_unported_c2fe exact size");
SECTIONS { .tsl9_code_0000cea6 0xCEA6 : { KEEP(*(.text.tsl9_runtime_unported_cea6)) } }
ASSERT(ADDR(.tsl9_code_0000cea6) == 0xCEA6, "tsl9_runtime_unported_cea6 plan");
ASSERT(SIZEOF(.tsl9_code_0000cea6) == 10, "tsl9_runtime_unported_cea6 exact size");
SECTIONS { .tsl9_code_0000ceb0 0xCEB0 : { KEEP(*(.text.tsl9_runtime_unported_ceb0)) } }
ASSERT(ADDR(.tsl9_code_0000ceb0) == 0xCEB0, "tsl9_runtime_unported_ceb0 plan");
ASSERT(SIZEOF(.tsl9_code_0000ceb0) == 10, "tsl9_runtime_unported_ceb0 exact size");
SECTIONS { .tsl9_code_0000cfee 0xCFEE : { KEEP(*(.text.tsl9_runtime_unported_cfee)) } }
ASSERT(ADDR(.tsl9_code_0000cfee) == 0xCFEE, "tsl9_runtime_unported_cfee plan");
ASSERT(SIZEOF(.tsl9_code_0000cfee) == 6, "tsl9_runtime_unported_cfee exact size");
SECTIONS { .tsl9_code_0000d17c 0xD17C : { KEEP(*(.text.tsl9_runtime_unported_d17c)) } }
ASSERT(ADDR(.tsl9_code_0000d17c) == 0xD17C, "tsl9_runtime_unported_d17c plan");
ASSERT(SIZEOF(.tsl9_code_0000d17c) == 26, "tsl9_runtime_unported_d17c exact size");
SECTIONS { .tsl9_code_0000d2a6 0xD2A6 : { KEEP(*(.text.tsl9_runtime_unported_d2a6)) } }
ASSERT(ADDR(.tsl9_code_0000d2a6) == 0xD2A6, "tsl9_runtime_unported_d2a6 plan");
ASSERT(SIZEOF(.tsl9_code_0000d2a6) == 10, "tsl9_runtime_unported_d2a6 exact size");
SECTIONS { .tsl9_code_0000d31a 0xD31A : { KEEP(*(.text.tsl9_runtime_unported_d31a)) } }
ASSERT(ADDR(.tsl9_code_0000d31a) == 0xD31A, "tsl9_runtime_unported_d31a plan");
ASSERT(SIZEOF(.tsl9_code_0000d31a) == 10, "tsl9_runtime_unported_d31a exact size");
SECTIONS { .tsl9_code_0000d388 0xD388 : { KEEP(*(.text.tsl9_runtime_unported_d388)) } }
ASSERT(ADDR(.tsl9_code_0000d388) == 0xD388, "tsl9_runtime_unported_d388 plan");
ASSERT(SIZEOF(.tsl9_code_0000d388) == 10, "tsl9_runtime_unported_d388 exact size");
SECTIONS { .tsl9_code_0000d392 0xD392 : { KEEP(*(.text.tsl9_runtime_unported_d392)) } }
ASSERT(ADDR(.tsl9_code_0000d392) == 0xD392, "tsl9_runtime_unported_d392 plan");
ASSERT(SIZEOF(.tsl9_code_0000d392) == 10, "tsl9_runtime_unported_d392 exact size");
SECTIONS { .tsl9_code_0000d5de 0xD5DE : { KEEP(*(.text.tsl9_runtime_unported_d5de)) } }
ASSERT(ADDR(.tsl9_code_0000d5de) == 0xD5DE, "tsl9_runtime_unported_d5de plan");
ASSERT(SIZEOF(.tsl9_code_0000d5de) == 6, "tsl9_runtime_unported_d5de exact size");
SECTIONS { .tsl9_code_0000dd0c 0xDD0C : { KEEP(*(.text.tsl9_runtime_unported_dd0c)) } }
ASSERT(ADDR(.tsl9_code_0000dd0c) == 0xDD0C, "tsl9_runtime_unported_dd0c plan");
ASSERT(SIZEOF(.tsl9_code_0000dd0c) == 30, "tsl9_runtime_unported_dd0c exact size");
SECTIONS { .tsl9_code_0000dd6c 0xDD6C : { KEEP(*(.text.tsl9_runtime_unported_dd6c)) } }
ASSERT(ADDR(.tsl9_code_0000dd6c) == 0xDD6C, "tsl9_runtime_unported_dd6c plan");
ASSERT(SIZEOF(.tsl9_code_0000dd6c) == 10, "tsl9_runtime_unported_dd6c exact size");
SECTIONS { .tsl9_code_0000dec2 0xDEC2 : { KEEP(*(.text.tsl9_runtime_unported_dec2)) } }
ASSERT(ADDR(.tsl9_code_0000dec2) == 0xDEC2, "tsl9_runtime_unported_dec2 plan");
ASSERT(SIZEOF(.tsl9_code_0000dec2) == 10, "tsl9_runtime_unported_dec2 exact size");
SECTIONS { .tsl9_code_0000dee2 0xDEE2 : { KEEP(*(.text.tsl9_runtime_unported_dee2)) } }
ASSERT(ADDR(.tsl9_code_0000dee2) == 0xDEE2, "tsl9_runtime_unported_dee2 plan");
ASSERT(SIZEOF(.tsl9_code_0000dee2) == 76, "tsl9_runtime_unported_dee2 exact size");
SECTIONS { .tsl9_code_0000ebbc 0xEBBC : { KEEP(*(.text.tsl9_runtime_unported_ebbc)) } }
ASSERT(ADDR(.tsl9_code_0000ebbc) == 0xEBBC, "tsl9_runtime_unported_ebbc plan");
ASSERT(SIZEOF(.tsl9_code_0000ebbc) == 52, "tsl9_runtime_unported_ebbc exact size");
SECTIONS { .tsl9_code_0000f076 0xF076 : { KEEP(*(.text.tsl9_runtime_unported_f076)) } }
ASSERT(ADDR(.tsl9_code_0000f076) == 0xF076, "tsl9_runtime_unported_f076 plan");
ASSERT(SIZEOF(.tsl9_code_0000f076) == 594, "tsl9_runtime_unported_f076 exact size");
SECTIONS { .tsl9_code_0000f332 0xF332 : { KEEP(*(.text.tsl9_runtime_unported_f332)) } }
ASSERT(ADDR(.tsl9_code_0000f332) == 0xF332, "tsl9_runtime_unported_f332 plan");
ASSERT(SIZEOF(.tsl9_code_0000f332) == 82, "tsl9_runtime_unported_f332 exact size");
SECTIONS { .tsl9_code_0000f4e4 0xF4E4 : { KEEP(*(.text.tsl9_runtime_unported_f4e4)) } }
ASSERT(ADDR(.tsl9_code_0000f4e4) == 0xF4E4, "tsl9_runtime_unported_f4e4 plan");
ASSERT(SIZEOF(.tsl9_code_0000f4e4) == 12, "tsl9_runtime_unported_f4e4 exact size");
SECTIONS { .tsl9_code_0000f4f0 0xF4F0 : { KEEP(*(.text.tsl9_runtime_unported_f4f0)) } }
ASSERT(ADDR(.tsl9_code_0000f4f0) == 0xF4F0, "tsl9_runtime_unported_f4f0 plan");
ASSERT(SIZEOF(.tsl9_code_0000f4f0) == 32, "tsl9_runtime_unported_f4f0 exact size");
SECTIONS { .tsl9_code_0000f510 0xF510 : { KEEP(*(.text.tsl9_runtime_unported_f510)) } }
ASSERT(ADDR(.tsl9_code_0000f510) == 0xF510, "tsl9_runtime_unported_f510 plan");
ASSERT(SIZEOF(.tsl9_code_0000f510) == 10, "tsl9_runtime_unported_f510 exact size");
SECTIONS { .tsl9_code_0000f526 0xF526 : { KEEP(*(.text.tsl9_runtime_unported_f526)) } }
ASSERT(ADDR(.tsl9_code_0000f526) == 0xF526, "tsl9_runtime_unported_f526 plan");
ASSERT(SIZEOF(.tsl9_code_0000f526) == 12, "tsl9_runtime_unported_f526 exact size");
SECTIONS { .tsl9_code_0000f532 0xF532 : { KEEP(*(.text.tsl9_runtime_unported_f532)) } }
ASSERT(ADDR(.tsl9_code_0000f532) == 0xF532, "tsl9_runtime_unported_f532 plan");
ASSERT(SIZEOF(.tsl9_code_0000f532) == 10, "tsl9_runtime_unported_f532 exact size");
SECTIONS { .tsl9_code_0000f53c 0xF53C : { KEEP(*(.text.tsl9_runtime_unported_f53c)) } }
ASSERT(ADDR(.tsl9_code_0000f53c) == 0xF53C, "tsl9_runtime_unported_f53c plan");
ASSERT(SIZEOF(.tsl9_code_0000f53c) == 40, "tsl9_runtime_unported_f53c exact size");
SECTIONS { .tsl9_code_0000f56e 0xF56E : { KEEP(*(.text.tsl9_runtime_unported_f56e)) } }
ASSERT(ADDR(.tsl9_code_0000f56e) == 0xF56E, "tsl9_runtime_unported_f56e plan");
ASSERT(SIZEOF(.tsl9_code_0000f56e) == 40, "tsl9_runtime_unported_f56e exact size");
SECTIONS { .tsl9_code_0000f5a0 0xF5A0 : { KEEP(*(.text.tsl9_runtime_unported_f5a0)) } }
ASSERT(ADDR(.tsl9_code_0000f5a0) == 0xF5A0, "tsl9_runtime_unported_f5a0 plan");
ASSERT(SIZEOF(.tsl9_code_0000f5a0) == 40, "tsl9_runtime_unported_f5a0 exact size");
SECTIONS { .tsl9_code_0000f5d2 0xF5D2 : { KEEP(*(.text.tsl9_runtime_unported_f5d2)) } }
ASSERT(ADDR(.tsl9_code_0000f5d2) == 0xF5D2, "tsl9_runtime_unported_f5d2 plan");
ASSERT(SIZEOF(.tsl9_code_0000f5d2) == 40, "tsl9_runtime_unported_f5d2 exact size");
SECTIONS { .tsl9_code_0000f604 0xF604 : { KEEP(*(.text.tsl9_runtime_unported_f604)) } }
ASSERT(ADDR(.tsl9_code_0000f604) == 0xF604, "tsl9_runtime_unported_f604 plan");
ASSERT(SIZEOF(.tsl9_code_0000f604) == 60, "tsl9_runtime_unported_f604 exact size");
SECTIONS { .tsl9_code_0000f640 0xF640 : { KEEP(*(.text.tsl9_runtime_unported_f640)) } }
ASSERT(ADDR(.tsl9_code_0000f640) == 0xF640, "tsl9_runtime_unported_f640 plan");
ASSERT(SIZEOF(.tsl9_code_0000f640) == 10, "tsl9_runtime_unported_f640 exact size");
SECTIONS { .tsl9_code_0000f64a 0xF64A : { KEEP(*(.text.tsl9_runtime_unported_f64a)) } }
ASSERT(ADDR(.tsl9_code_0000f64a) == 0xF64A, "tsl9_runtime_unported_f64a plan");
ASSERT(SIZEOF(.tsl9_code_0000f64a) == 60, "tsl9_runtime_unported_f64a exact size");
SECTIONS { .tsl9_code_0000f686 0xF686 : { KEEP(*(.text.tsl9_runtime_unported_f686)) } }
ASSERT(ADDR(.tsl9_code_0000f686) == 0xF686, "tsl9_runtime_unported_f686 plan");
ASSERT(SIZEOF(.tsl9_code_0000f686) == 10, "tsl9_runtime_unported_f686 exact size");
SECTIONS { .tsl9_code_0000f690 0xF690 : { KEEP(*(.text.tsl9_runtime_unported_f690)) } }
ASSERT(ADDR(.tsl9_code_0000f690) == 0xF690, "tsl9_runtime_unported_f690 plan");
ASSERT(SIZEOF(.tsl9_code_0000f690) == 16, "tsl9_runtime_unported_f690 exact size");
SECTIONS { .tsl9_code_0000f6a0 0xF6A0 : { KEEP(*(.text.tsl9_runtime_unported_f6a0)) } }
ASSERT(ADDR(.tsl9_code_0000f6a0) == 0xF6A0, "tsl9_runtime_unported_f6a0 plan");
ASSERT(SIZEOF(.tsl9_code_0000f6a0) == 20, "tsl9_runtime_unported_f6a0 exact size");
SECTIONS { .tsl9_code_0000f6b4 0xF6B4 : { KEEP(*(.text.tsl9_runtime_unported_f6b4)) } }
ASSERT(ADDR(.tsl9_code_0000f6b4) == 0xF6B4, "tsl9_runtime_unported_f6b4 plan");
ASSERT(SIZEOF(.tsl9_code_0000f6b4) == 10, "tsl9_runtime_unported_f6b4 exact size");
SECTIONS { .tsl9_code_0000f6be 0xF6BE : { KEEP(*(.text.tsl9_runtime_unported_f6be)) } }
ASSERT(ADDR(.tsl9_code_0000f6be) == 0xF6BE, "tsl9_runtime_unported_f6be plan");
ASSERT(SIZEOF(.tsl9_code_0000f6be) == 14, "tsl9_runtime_unported_f6be exact size");
SECTIONS { .tsl9_code_0000f6cc 0xF6CC : { KEEP(*(.text.tsl9_runtime_unported_f6cc)) } }
ASSERT(ADDR(.tsl9_code_0000f6cc) == 0xF6CC, "tsl9_runtime_unported_f6cc plan");
ASSERT(SIZEOF(.tsl9_code_0000f6cc) == 10, "tsl9_runtime_unported_f6cc exact size");
SECTIONS { .tsl9_code_0000f6d6 0xF6D6 : { KEEP(*(.text.tsl9_runtime_unported_f6d6)) } }
ASSERT(ADDR(.tsl9_code_0000f6d6) == 0xF6D6, "tsl9_runtime_unported_f6d6 plan");
ASSERT(SIZEOF(.tsl9_code_0000f6d6) == 10, "tsl9_runtime_unported_f6d6 exact size");
SECTIONS { .tsl9_code_0000f714 0xF714 : { KEEP(*(.text.tsl9_runtime_unported_f714)) } }
ASSERT(ADDR(.tsl9_code_0000f714) == 0xF714, "tsl9_runtime_unported_f714 plan");
ASSERT(SIZEOF(.tsl9_code_0000f714) == 286, "tsl9_runtime_unported_f714 exact size");
SECTIONS { .tsl9_code_0000f832 0xF832 : { KEEP(*(.text.tsl9_runtime_unported_f832)) } }
ASSERT(ADDR(.tsl9_code_0000f832) == 0xF832, "tsl9_runtime_unported_f832 plan");
ASSERT(SIZEOF(.tsl9_code_0000f832) == 22, "tsl9_runtime_unported_f832 exact size");
SECTIONS { .tsl9_code_0000f84e 0xF84E : { KEEP(*(.text.tsl9_runtime_unported_f84e)) } }
ASSERT(ADDR(.tsl9_code_0000f84e) == 0xF84E, "tsl9_runtime_unported_f84e plan");
ASSERT(SIZEOF(.tsl9_code_0000f84e) == 12, "tsl9_runtime_unported_f84e exact size");
SECTIONS { .tsl9_code_0000f85a 0xF85A : { KEEP(*(.text.tsl9_runtime_unported_f85a)) } }
ASSERT(ADDR(.tsl9_code_0000f85a) == 0xF85A, "tsl9_runtime_unported_f85a plan");
ASSERT(SIZEOF(.tsl9_code_0000f85a) == 72, "tsl9_runtime_unported_f85a exact size");
SECTIONS { .tsl9_code_0000f8da 0xF8DA : { KEEP(*(.text.tsl9_runtime_unported_f8da)) } }
ASSERT(ADDR(.tsl9_code_0000f8da) == 0xF8DA, "tsl9_runtime_unported_f8da plan");
ASSERT(SIZEOF(.tsl9_code_0000f8da) == 6, "tsl9_runtime_unported_f8da exact size");
SECTIONS { .tsl9_code_0000f8e6 0xF8E6 : { KEEP(*(.text.tsl9_runtime_unported_f8e6)) } }
ASSERT(ADDR(.tsl9_code_0000f8e6) == 0xF8E6, "tsl9_runtime_unported_f8e6 plan");
ASSERT(SIZEOF(.tsl9_code_0000f8e6) == 6, "tsl9_runtime_unported_f8e6 exact size");
SECTIONS { .tsl9_code_0000f918 0xF918 : { KEEP(*(.text.tsl9_runtime_unported_f918)) } }
ASSERT(ADDR(.tsl9_code_0000f918) == 0xF918, "tsl9_runtime_unported_f918 plan");
ASSERT(SIZEOF(.tsl9_code_0000f918) == 26, "tsl9_runtime_unported_f918 exact size");
SECTIONS { .tsl9_code_0000f932 0xF932 : { KEEP(*(.text.tsl9_runtime_unported_f932)) } }
ASSERT(ADDR(.tsl9_code_0000f932) == 0xF932, "tsl9_runtime_unported_f932 plan");
ASSERT(SIZEOF(.tsl9_code_0000f932) == 106, "tsl9_runtime_unported_f932 exact size");
SECTIONS { .tsl9_code_0000f99c 0xF99C : { KEEP(*(.text.tsl9_runtime_unported_f99c)) } }
ASSERT(ADDR(.tsl9_code_0000f99c) == 0xF99C, "tsl9_runtime_unported_f99c plan");
ASSERT(SIZEOF(.tsl9_code_0000f99c) == 12, "tsl9_runtime_unported_f99c exact size");
SECTIONS { .tsl9_code_0000f9a8 0xF9A8 : { KEEP(*(.text.tsl9_runtime_unported_f9a8)) } }
ASSERT(ADDR(.tsl9_code_0000f9a8) == 0xF9A8, "tsl9_runtime_unported_f9a8 plan");
ASSERT(SIZEOF(.tsl9_code_0000f9a8) == 6, "tsl9_runtime_unported_f9a8 exact size");
SECTIONS { .tsl9_code_0000fc22 0xFC22 : { KEEP(*(.text.tsl9_runtime_unported_fc22)) } }
ASSERT(ADDR(.tsl9_code_0000fc22) == 0xFC22, "tsl9_runtime_unported_fc22 plan");
ASSERT(SIZEOF(.tsl9_code_0000fc22) == 54, "tsl9_runtime_unported_fc22 exact size");
SECTIONS { .tsl9_code_0000ff3c 0xFF3C : { KEEP(*(.text.tsl9_runtime_unported_ff3c)) } }
ASSERT(ADDR(.tsl9_code_0000ff3c) == 0xFF3C, "tsl9_runtime_unported_ff3c plan");
ASSERT(SIZEOF(.tsl9_code_0000ff3c) == 12, "tsl9_runtime_unported_ff3c exact size");
SECTIONS { .tsl9_code_0000ff7a 0xFF7A : { KEEP(*(.text.tsl9_runtime_unported_ff7a)) } }
ASSERT(ADDR(.tsl9_code_0000ff7a) == 0xFF7A, "tsl9_runtime_unported_ff7a plan");
ASSERT(SIZEOF(.tsl9_code_0000ff7a) == 14, "tsl9_runtime_unported_ff7a exact size");
SECTIONS { .tsl9_code_0000ffa8 0xFFA8 : { KEEP(*(.text.tsl9_runtime_unported_ffa8)) } }
ASSERT(ADDR(.tsl9_code_0000ffa8) == 0xFFA8, "tsl9_runtime_unported_ffa8 plan");
ASSERT(SIZEOF(.tsl9_code_0000ffa8) == 10, "tsl9_runtime_unported_ffa8 exact size");
SECTIONS { .tsl9_code_0000ffe2 0xFFE2 : { KEEP(*(.text.tsl9_runtime_unported_ffe2)) } }
ASSERT(ADDR(.tsl9_code_0000ffe2) == 0xFFE2, "tsl9_runtime_unported_ffe2 plan");
ASSERT(SIZEOF(.tsl9_code_0000ffe2) == 40, "tsl9_runtime_unported_ffe2 exact size");
SECTIONS { .tsl9_code_00010280 0x10280 : { KEEP(*(.text.tsl9_runtime_unported_10280)) } }
ASSERT(ADDR(.tsl9_code_00010280) == 0x10280, "tsl9_runtime_unported_10280 plan");
ASSERT(SIZEOF(.tsl9_code_00010280) == 6, "tsl9_runtime_unported_10280 exact size");
SECTIONS { .tsl9_code_00010286 0x10286 : { KEEP(*(.text.tsl9_runtime_unported_10286)) } }
ASSERT(ADDR(.tsl9_code_00010286) == 0x10286, "tsl9_runtime_unported_10286 plan");
ASSERT(SIZEOF(.tsl9_code_00010286) == 6, "tsl9_runtime_unported_10286 exact size");
SECTIONS { .tsl9_code_000135d4 0x135D4 : { KEEP(*(.text.tsl9_runtime_unported_135d4)) } }
ASSERT(ADDR(.tsl9_code_000135d4) == 0x135D4, "tsl9_runtime_unported_135d4 plan");
ASSERT(SIZEOF(.tsl9_code_000135d4) == 908, "tsl9_runtime_unported_135d4 exact size");
SECTIONS { .tsl9_code_00013a62 0x13A62 : { KEEP(*(.text.tsl9_runtime_unported_13a62)) } }
ASSERT(ADDR(.tsl9_code_00013a62) == 0x13A62, "tsl9_runtime_unported_13a62 plan");
ASSERT(SIZEOF(.tsl9_code_00013a62) == 142, "tsl9_runtime_unported_13a62 exact size");
