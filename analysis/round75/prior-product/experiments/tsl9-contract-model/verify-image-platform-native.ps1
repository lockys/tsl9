param([switch]$Cpp)
$ErrorActionPreference='Stop'
$nativeRoot=$PSScriptRoot
$nativeTools='C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'
$nativeClang=Join-Path $nativeTools 'clang.exe'
$nativeMode=if($Cpp){'image-platform-native-cpp'}else{'image-platform-native-c'}
$nativeBuild=Join-Path $nativeRoot ('build/'+$nativeMode)
[IO.Directory]::CreateDirectory($nativeBuild)|Out-Null
$nativeObject=Join-Path $nativeBuild ('image-platform-native-'+[Guid]::NewGuid().ToString('N')+'.o')
$nativeFiles=@('src/target_settings_accessors.c','src/target_settings_accessors.h','src/target_startup_callbacks.c','src/target_startup_callbacks.h','src/target_init_check.c','src/target_init_check.h','src/target_identity_reader.c','src/target_identity_reader.h','src/target_system_clock.c','src/target_system_clock.h','src/startup_clock.h','src/dnd_actions.h','src/target_reset_fidelity.c','src/target_reset_fidelity.h','src/target_reset.h','src/target_irq.c','src/target_irq.h','src/target_vectors.c','src/target_vectors.h','src/target_events.c','src/target_events.h','src/target_peripherals.c','src/target_peripherals.h','src/target_runtime_entry.c','src/target_runtime_entry.h','src/target_board_init.c','src/target_board_init.h','src/target_scheduler_gpio.c','src/target_scheduler_gpio.h','src/target_config_storage.c','src/target_config_storage.h','src/target_ble_platform.c','src/target_ble_platform.h','src/target_ble_services.c','src/target_ble_services.h','src/target_rf_runtime.c','src/target_rf_runtime.h','src/target_rf_queue.c','src/target_rf_queue.h','src/target_can_transmit.c','src/target_can_transmit.h','src/target_bus_init.c','src/target_bus_init.h','src/target_rf_timer.c','src/target_rf_timer.h','src/target_can_filters.c','src/target_can_filters.h','src/target_settings_load.c','src/target_settings_load.h','src/target_feature_init.c','src/target_feature_init.h','src/target_bridge_frame.c','src/target_bridge_frame.h','src/target_dispatch_layout.c','src/target_dispatch.h','src/target_dispatch_control.c','src/target_dispatch_control.h','src/target_mode_setup.c','src/target_mode_setup.h','src/target_ble_service_events.c','src/target_ble_service_events.h','src/target_ble_queue_callbacks.c','src/target_ble_queue_callbacks.h','src/target_ble_hal_init.c','src/target_ble_hal_init.h','src/target_ble_hal_callbacks.c','src/target_ble_hal_callbacks.h','src/target_ble_event_handler.c','src/target_ble_event_handler.h','src/target_ble_event_helpers.c','src/target_ble_event_helpers.h','src/target_ble_dependencies.c','src/target_ble_dependencies.h','src/target_service_dispatch.c','src/target_service_dispatch.h'|ForEach-Object {Join-Path $nativeRoot $_})+@($PSCommandPath,(Join-Path $nativeRoot '../../apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'))
$nativeLld=Join-Path $nativeTools 'ld.lld.exe'
$nativeBefore=@{};foreach($nativePath in $nativeFiles){$nativeBefore[$nativePath]=(Get-FileHash -LiteralPath $nativePath -Algorithm SHA256).Hash.ToLowerInvariant()}
$nativeFlags=@('--target=riscv32-unknown-elf','-march=rv32imac_zicsr','-mabi=ilp32','-mno-relax','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-pic','-Oz','-Wall','-Wextra','-Werror')
$nativeFlags+=if($Cpp){@('-x','c++','-std=c++17','-fno-exceptions','-fno-rtti')}else{@('-x','c','-std=c11')}
$nativeObjects=@();$nativePartRecords=@()
foreach($nativeUnit in @('target_settings_accessors','target_startup_callbacks','target_init_check','target_identity_reader','target_system_clock','target_reset_fidelity','target_irq','target_vectors','target_events','target_peripherals','target_runtime_entry','target_board_init','target_scheduler_gpio','target_config_storage','target_ble_platform','target_ble_services','target_rf_runtime','target_rf_queue','target_can_transmit','target_bus_init','target_rf_timer','target_can_filters','target_settings_load','target_feature_init','target_bridge_frame','target_dispatch_layout','target_dispatch_control','target_mode_setup','target_ble_service_events','target_ble_queue_callbacks','target_ble_hal_init','target_ble_hal_callbacks','target_ble_event_handler','target_ble_event_helpers','target_ble_dependencies','target_service_dispatch')){
 $nativePart=Join-Path $nativeBuild ($nativeUnit+'-'+[Guid]::NewGuid().ToString('N')+'.o')
 & $nativeClang @nativeFlags -c (Join-Path $nativeRoot ('src/'+$nativeUnit+'.c')) -o $nativePart
 if($LASTEXITCODE -ne 0){throw ('Freestanding component compile failed: '+$nativeUnit)}
 $nativeObjects+=@($nativePart)
 $nativePartRecords+=@([pscustomobject]@{object=$nativePart;object_sha256=(Get-FileHash -LiteralPath $nativePart -Algorithm SHA256).Hash.ToLowerInvariant();object_bytes=(Get-Item -LiteralPath $nativePart).Length})
}
& $nativeLld -r --no-relax @nativeObjects -o $nativeObject
if($LASTEXITCODE -ne 0){throw 'Relocatable reset-and-clock link failed'}
$nativeBytes=[IO.File]::ReadAllBytes($nativeObject)
function Read-Native16([int]$offset){[BitConverter]::ToUInt16($nativeBytes,$offset)}
function Read-Native32([int]$offset){[BitConverter]::ToUInt32($nativeBytes,$offset)}
function Read-NativeName([int]$start){
 $end=$start;while($end -lt $nativeBytes.Length -and $nativeBytes[$end] -ne 0){$end++}
 if($end -eq $nativeBytes.Length){throw 'Unterminated ELF name'}
 [Text.Encoding]::ASCII.GetString($nativeBytes,$start,$end-$start)
}
if([Text.Encoding]::ASCII.GetString($nativeBytes,1,3) -ne 'ELF' -or $nativeBytes[0] -ne 127 -or $nativeBytes[4] -ne 1 -or $nativeBytes[5] -ne 1){throw 'Expected ELF32 little endian'}
if((Read-Native16 16) -ne 1 -or (Read-Native16 18) -ne 243 -or (Read-Native32 24) -ne 0){throw 'Expected RISC-V ET_REL, entry0'}
$nativeSh=Read-Native32 32;$nativeShSize=Read-Native16 46;$nativeShCount=Read-Native16 48;$nativeShStrings=Read-Native16 50
if($nativeShSize -ne 40 -or $nativeShStrings -ge $nativeShCount -or $nativeSh+$nativeShCount*40 -gt $nativeBytes.Length){throw 'Invalid ELF section table'}
$nativeSections=@()
for($i=0;$i -lt $nativeShCount;$i++){
 $offset=$nativeSh+$i*40
 $nativeSections+=@([pscustomobject]@{index=$i;name_index=(Read-Native32 $offset);type=(Read-Native32 ($offset+4));flags=(Read-Native32 ($offset+8));offset=(Read-Native32 ($offset+16));size=(Read-Native32 ($offset+20));link=(Read-Native32 ($offset+24));info=(Read-Native32 ($offset+28));entry_size=(Read-Native32 ($offset+36))})
}
$nativeNames=$nativeSections[$nativeShStrings].offset
$nativeUndefined=@();$nativeGlobals=@();$nativeWritable=@();$nativeRelocations=0;$nativeSymbolLookup=@{};$nativeRelocationRecords=@()
foreach($nativeSection in $nativeSections){
 $nativeName=Read-NativeName ($nativeNames+$nativeSection.name_index)
 if($nativeSection.type -ne 8 -and $nativeSection.offset+$nativeSection.size -gt $nativeBytes.Length){throw 'Section outside object'}
 if(($nativeSection.flags -band 3) -eq 3 -and $nativeSection.size){$nativeWritable+=@($nativeName)}
 if($nativeSection.type -eq 4 -or $nativeSection.type -eq 9){
  $nativeEntryBytes=if($nativeSection.type -eq 4){12}else{8}
  if($nativeSection.entry_size -ne $nativeEntryBytes -or $nativeSection.size%$nativeEntryBytes){throw 'Invalid relocation table'}
  $nativeRelocations+=$nativeSection.size/$nativeEntryBytes
  for($j=0;$j -lt $nativeSection.size;$j+=$nativeEntryBytes){
   $offset=$nativeSection.offset+$j;$nativeInfo=Read-Native32 ($offset+4)
   $nativeRelocationRecords+=@([pscustomobject]@{section=$nativeName;offset=(Read-Native32 $offset);type=($nativeInfo-band255);symbol_index=($nativeInfo-shr8);symbol_table=$nativeSection.link;symbol='';defined=$false;target_section=$nativeSection.info;addend=$(if($nativeEntryBytes -eq 12){[BitConverter]::ToInt32($nativeBytes,$offset+8)}else{0})})
  }
 }
 if($nativeSection.type -eq 2){
  if($nativeSection.entry_size -ne 16 -or $nativeSection.link -ge $nativeShCount){throw 'Invalid symbol table'}
  $nativeStrings=$nativeSections[$nativeSection.link].offset
  for($j=0;$j -lt $nativeSection.size;$j+=16){
   $offset=$nativeSection.offset+$j;$nativeSymbol=Read-NativeName ($nativeStrings+(Read-Native32 $offset));$nativeIndex=Read-Native16 ($offset+14)
   $nativeSymbolLookup[($nativeSection.index.ToString()+':'+($j/16).ToString())]=@{name=$nativeSymbol;index=$nativeIndex;value=(Read-Native32 ($offset+4));size=(Read-Native32 ($offset+8));type=($nativeBytes[$offset+12]-band15);binding=($nativeBytes[$offset+12]-shr4);visibility=($nativeBytes[$offset+13]-band3)}
   if($nativeSymbol -and $nativeIndex -eq 0){$nativeUndefined+=@($nativeSymbol)}
   if($nativeSymbol -and $nativeIndex -ne 0 -and (($nativeBytes[$offset+12] -shr 4) -eq 1) -and ($nativeBytes[$offset+13]-band3) -eq 0){$nativeGlobals+=@($nativeSymbol)}
  }
 }
}
foreach($nativeRelocation in $nativeRelocationRecords){
 $nativeKey=$nativeRelocation.symbol_table.ToString()+':'+$nativeRelocation.symbol_index.ToString()
 if(-not $nativeSymbolLookup.ContainsKey($nativeKey)){throw 'Relocation symbol absent'}
 $nativeRelocation.symbol=$nativeSymbolLookup[$nativeKey].name
 $nativeRelocation.defined=$nativeSymbolLookup[$nativeKey].index -ne 0
 if(-not $nativeRelocation.defined -and $nativeRelocation.symbol -notin @('__tsl9_ble_connections_36','__tsl9_ble_const_19a78','__tsl9_ble_event_ro_1a240','__tsl9_ble_event_ro_1a248','__tsl9_ble_event_ro_1a250','__tsl9_ble_event_ro_1a264','__tsl9_ble_event_ro_1a26c','__tsl9_ble_event_ro_1a278','__tsl9_ble_event_ro_1a280','__tsl9_ble_event_ro_1a288','__tsl9_ble_event_ro_1a298','__tsl9_ble_event_ro_1a2a0','__tsl9_ble_event_ro_1a2ac','__tsl9_ble_event_ro_1a2b4','__tsl9_ble_event_ro_1a2c0','__tsl9_ble_event_ro_1a2c4','__tsl9_ble_event_ro_1a2d0','__tsl9_ble_event_ro_1a300','__tsl9_ble_event_ro_1a30c','__tsl9_ble_heap_2000418c','__tsl9_ble_lib_version_1a7a0','__tsl9_ble_service_callbacks','__tsl9_ble_service_state_12','__tsl9_ble_service_state_24','__tsl9_ble_state','__tsl9_bss_end','__tsl9_can_aux_state','__tsl9_can_rx_slots','__tsl9_can_status_record','__tsl9_config_records','__tsl9_const_1a7d0','__tsl9_data_load','__tsl9_data_start','__tsl9_feature_state_bed0','__tsl9_feature_state_bee0','__tsl9_feature_state_beec','__tsl9_feature_state_befc','__tsl9_feature_state_bf18','__tsl9_feature_state_bf24','__tsl9_feature_state_bf34','__tsl9_feature_state_bf44','__tsl9_feature_state_bf58','__tsl9_feature_state_bf64','__tsl9_feature_state_bf80','__tsl9_feature_state_bf8c','__tsl9_feature_state_bfa4','__tsl9_feature_state_c91c','__tsl9_ram_2000bdf8','__tsl9_rf_queue','__tsl9_rf_queue_lookup','__tsl9_rf_state','__tsl9_rom_entry','__tsl9_scheduler_slots','__tsl9_settings_c298','__tsl9_settings_c308','__tsl9_settings_c408','__tsl9_settings_c490','__tsl9_settings_c590','__tsl9_settings_c690','__tsl9_settings_default_1a334','__tsl9_stack_top','__tsl9_state_bfb4','__tsl9_timer_state','tsl9_control_reference_1041a','tsl9_dispatch_reference_1051c','tsl9_mode_reference_104ae','tsl9_mode_reference_199fc','tsl9_runtime_unported_1013a','tsl9_runtime_unported_102be','tsl9_runtime_unported_106ec','tsl9_runtime_unported_10754','tsl9_runtime_unported_107c0','tsl9_runtime_unported_10840','tsl9_runtime_unported_1087c','tsl9_runtime_unported_10892','tsl9_runtime_unported_10942','tsl9_runtime_unported_10986','tsl9_runtime_unported_109dc','tsl9_runtime_unported_139e6','tsl9_runtime_unported_152da','tsl9_runtime_unported_17edc','tsl9_runtime_unported_17f9a','tsl9_runtime_unported_17fb4','tsl9_runtime_unported_1835a','tsl9_runtime_unported_8e64','tsl9_runtime_unported_952c','tsl9_runtime_unported_959a','tsl9_runtime_unported_9636','tsl9_runtime_unported_9680','tsl9_runtime_unported_971a','tsl9_runtime_unported_9f6e','tsl9_runtime_unported_a5d0','tsl9_runtime_unported_a5fe','tsl9_runtime_unported_aac2','tsl9_runtime_unported_ab2a','tsl9_runtime_unported_ad16','tsl9_runtime_unported_ad72','tsl9_runtime_unported_af66','tsl9_runtime_unported_af86','tsl9_runtime_unported_afc6','tsl9_runtime_unported_b03e','tsl9_runtime_unported_b0f4','tsl9_runtime_unported_b168','tsl9_runtime_unported_b186','tsl9_runtime_unported_b250','tsl9_runtime_unported_b39c','tsl9_runtime_unported_b3ae','tsl9_runtime_unported_b3be','tsl9_runtime_unported_b57e','tsl9_runtime_unported_b5ba','tsl9_runtime_unported_bb88','tsl9_runtime_unported_bb9c','tsl9_runtime_unported_bbcc','tsl9_runtime_unported_bbec','tsl9_runtime_unported_bbf6','tsl9_runtime_unported_bc00','tsl9_runtime_unported_bc1a','tsl9_runtime_unported_c248','tsl9_runtime_unported_c270','tsl9_runtime_unported_c30e','tsl9_runtime_unported_c4aa','tsl9_runtime_unported_c73e','tsl9_runtime_unported_c7c0','tsl9_runtime_unported_cacc','tsl9_runtime_unported_cae2','tsl9_runtime_unported_caec','tsl9_runtime_unported_caf6','tsl9_runtime_unported_cbca','tsl9_runtime_unported_cce6','tsl9_runtime_unported_cd1e','tsl9_runtime_unported_cd3a','tsl9_runtime_unported_cdf4','tsl9_runtime_unported_ceda','tsl9_runtime_unported_cf62','tsl9_runtime_unported_cfa8','tsl9_runtime_unported_d010','tsl9_runtime_unported_d0e2','tsl9_runtime_unported_d148','tsl9_runtime_unported_d196','tsl9_runtime_unported_d1dc','tsl9_runtime_unported_d22a','tsl9_runtime_unported_d25a','tsl9_runtime_unported_d2b0','tsl9_runtime_unported_d324','tsl9_runtime_unported_d420','tsl9_runtime_unported_d4f2','tsl9_runtime_unported_d526','tsl9_runtime_unported_d69a','tsl9_runtime_unported_d8fe','tsl9_runtime_unported_d952','tsl9_runtime_unported_da56','tsl9_runtime_unported_dd2a','tsl9_runtime_unported_dd76','tsl9_runtime_unported_dd7c','tsl9_runtime_unported_decc','tsl9_runtime_unported_ded2','tsl9_runtime_unported_e030','tsl9_runtime_unported_ee30','tsl9_runtime_unported_eed0','tsl9_runtime_unported_ef80','tsl9_runtime_unported_ef8a','tsl9_runtime_unported_effe','tsl9_runtime_unported_f384','tsl9_runtime_unported_f42c','tsl9_runtime_unported_fa58','tsl9_runtime_unported_fcac','tsl9_runtime_unported_fcbe','tsl9_runtime_unported_fe0c','tsl9_runtime_unported_fe58','tsl9_runtime_unported_fef6','tsl9_runtime_unported_ff48','tsl9_runtime_unported_ff88','tsl9_runtime_unported_ffb2','tsl9_service_reference_152d2','tsl9_service_reference_99c6')){throw 'Unexpected unresolved dependency'}
}
if($nativeGlobals.Count -ne 168){throw 'Unexpected public ABI symbols'}
$nativeHidden=@($nativeSymbolLookup.Values|Where-Object {$_.binding -eq 1 -and $_.visibility -eq 2 -and $_.index -ne 0})
if($nativeHidden.Count -ne 51){throw 'Expected exactly fifty-one hidden internal aliases'}
$nativeAliasProofs=@()
foreach($aliasSpec in @(@{name='tsl9_internal_service_events_pending_133fa';target='tsl9_service_events_pending_133fa';bytes=122},@{name='tsl9_internal_mode_channel_mask_16b48';target='tsl9_mode_channel_mask_16b48';bytes=48},@{name='tsl9_internal_rf_schedule_16f4a';target='tsl9_rf_schedule_16f4a';bytes=218},@{name='tsl9_internal_dispatch_mode_8294';target='tsl9_dispatch_mode_8294';bytes=10},@{name='tsl9_internal_init_check_identifier_9298';target='tsl9_init_check_identifier_9298';bytes=56},@{name='tsl9_internal_spi_byte_1660a';target='tsl9_spi_byte_1660a';bytes=72},@{name='tsl9_internal_spi_read_16708';target='tsl9_spi_read_16708';bytes=72},@{name='tsl9_internal_config_read_9d9e';target='tsl9_config_read_9d9e';bytes=34},@{name='tsl9_internal_rf_enabled_843a';target='tsl9_rf_enabled_843a';bytes=6},@{name='tsl9_internal_timer_mode_9770';target='tsl9_timer_mode_9770';bytes=12},@{name='tsl9_internal_rf_control_17048';target='tsl9_rf_control_17048';bytes=154},@{name='tsl9_internal_settings_write_12f58';target='tsl9_settings_write_12f58';bytes=50},@{name='tsl9_internal_timer_prepare_93ee';target='tsl9_timer_prepare_93ee';bytes=68},@{name='tsl9_internal_timer_start_9388';target='tsl9_timer_start_9388';bytes=68},@{name='tsl9_internal_settings_write_12ef6';target='tsl9_settings_write_12ef6';bytes=50},@{name='tsl9_internal_ble_queue_route_13cac';target='tsl9_ble_queue_route_13cac';bytes=28},@{name='tsl9_internal_rcc_apb1_18e96';target='tsl9_board_rcc_apb1_enable_18e96';bytes=30},@{name='tsl9_internal_rtc_wait_18fc6';target='tsl9_event_rtc_wait_18fc6';bytes=16},@{name='tsl9_internal_scheduler_register_9102';target='tsl9_sgpio_register_9102';bytes=300},@{name='tsl9_internal_periph_clock_81b0';target='tsl9_periph_clock_81b0';bytes=26},@{name='tsl9_internal_can_enqueue_129d8';target='tsl9_periph_can_enqueue_129d8';bytes=92},@{name='tsl9_internal_gpio_setup_9a02';target='tsl9_sgpio_pin_init_9a02';bytes=30},@{name='tsl9_internal_memset_8518';target='tsl9_tx_memset_8518';bytes=168},@{name='tsl9_internal_timer_stop_93cc';target='tsl9_periph_timer_stop_93cc';bytes=34},@{name='tsl9_internal_gate_8214';target='tsl9_tx_gate_8214';bytes=42},@{name='tsl9_internal_scheduler_cancel_908e';target='tsl9_scheduler_cancel_908e';bytes=116},@{name='tsl9_internal_spi_write_16652';target='tsl9_spi_write_16652';bytes=96},@{name='tsl9_internal_spi_wait_16750';target='tsl9_spi_wait_16750';bytes=84},@{name='tsl9_internal_spi_write_reg_167a4';target='tsl9_spi_write_reg_167a4';bytes=76},@{name='tsl9_internal_storage_page_9b6c';target='tsl9_storage_page_9b6c';bytes=64},@{name='tsl9_internal_tx_clear_c634';target='tsl9_tx_clear_c634';bytes=18},@{name='tsl9_internal_tx_apply_c544';target='tsl9_tx_apply_c544';bytes=206},@{name='tsl9_internal_rf_cancel_1049a';target='tsl9_rf_cancel_1049a';bytes=20},@{name='tsl9_internal_feature_init_af18';target='tsl9_feature_init_af18';bytes=78},@{name='tsl9_internal_feature_init_d0cc';target='tsl9_feature_init_d0cc';bytes=22},@{name='tsl9_internal_feature_init_fee4';target='tsl9_feature_init_fee4';bytes=18},@{name='tsl9_internal_can_filter_fill_12780';target='tsl9_can_filter_fill_12780';bytes=160},@{name='tsl9_internal_can_filter_regs_188f6';target='tsl9_can_filter_regs_188f6';bytes=258},@{name='tsl9_internal_spi_filters_16a38';target='tsl9_spi_filters_16a38';bytes=232},@{name='tsl9_internal_sgpio_idle_9ace';target='tsl9_sgpio_idle_9ace';bytes=18},@{name='tsl9_internal_control_zero_1063c';target='tsl9_control_zero_1063c';bytes=6},@{name='tsl9_internal_rtc_select_1950c';target='tsl9_rtc_startup_1950c';bytes=6},@{name='tsl9_internal_ble_frame_8cfa';target='tsl9_ble_frame_8cfa';bytes=280},@{name='tsl9_internal_flash_unlock_18bec';target='tsl9_storage_unlock_18bec';bytes=30},@{name='tsl9_internal_flash_lock_18c0a';target='tsl9_storage_lock_18c0a';bytes=14},@{name='tsl9_internal_flash_erase_18c18';target='tsl9_storage_erase_18c18';bytes=46},@{name='tsl9_internal_flash_program_18c46';target='tsl9_storage_program_18c46';bytes=100},@{name='tsl9_internal_rcc_apb2_18e78';target='tsl9_board_rcc_apb2_enable_18e78';bytes=30},@{name='tsl9_internal_rcc_apb2_reset_18eb4';target='tsl9_board_rcc_apb2_reset_18eb4';bytes=30},@{name='tsl9_internal_service_events_dispatch_111d2';target='tsl9_service_events_dispatch_111d2';bytes=236},@{name='tsl9_internal_service_events_scan_10c48';target='tsl9_service_events_scan_10c48';bytes=182})){
 $aliases=@($nativeHidden|Where-Object {$_.name -eq $aliasSpec.name});$targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $aliasSpec.target})
 if($aliases.Count -ne 1 -or $targets.Count -ne 1){throw 'Missing unique shared internal body'}
 $alias=$aliases[0];$target=$targets[0]
 if($alias.type -ne 2 -or $alias.size -ne $aliasSpec.bytes -or $target.binding -ne 0 -or $target.type -ne 2 -or $alias.index -ne $target.index -or $alias.value -ne $target.value -or $alias.size -ne $target.size){throw 'Hidden alias must bind the original private function without duplicate code'}
 $nativeAliasProofs+=@([pscustomobject]@{name=$aliasSpec.name;target=$aliasSpec.target;bytes=$aliasSpec.bytes;global=$true;hidden=$true;type='STT_FUNC';same_section_value_size=$true;duplicate_body=$false})
}

if($nativeWritable.Count -or $nativeUndefined.Count -ne 175 -or @($nativeUndefined|Where-Object {$_ -notin @('__tsl9_ble_connections_36','__tsl9_ble_const_19a78','__tsl9_ble_event_ro_1a240','__tsl9_ble_event_ro_1a248','__tsl9_ble_event_ro_1a250','__tsl9_ble_event_ro_1a264','__tsl9_ble_event_ro_1a26c','__tsl9_ble_event_ro_1a278','__tsl9_ble_event_ro_1a280','__tsl9_ble_event_ro_1a288','__tsl9_ble_event_ro_1a298','__tsl9_ble_event_ro_1a2a0','__tsl9_ble_event_ro_1a2ac','__tsl9_ble_event_ro_1a2b4','__tsl9_ble_event_ro_1a2c0','__tsl9_ble_event_ro_1a2c4','__tsl9_ble_event_ro_1a2d0','__tsl9_ble_event_ro_1a300','__tsl9_ble_event_ro_1a30c','__tsl9_ble_heap_2000418c','__tsl9_ble_lib_version_1a7a0','__tsl9_ble_service_callbacks','__tsl9_ble_service_state_12','__tsl9_ble_service_state_24','__tsl9_ble_state','__tsl9_bss_end','__tsl9_can_aux_state','__tsl9_can_rx_slots','__tsl9_can_status_record','__tsl9_config_records','__tsl9_const_1a7d0','__tsl9_data_load','__tsl9_data_start','__tsl9_feature_state_bed0','__tsl9_feature_state_bee0','__tsl9_feature_state_beec','__tsl9_feature_state_befc','__tsl9_feature_state_bf18','__tsl9_feature_state_bf24','__tsl9_feature_state_bf34','__tsl9_feature_state_bf44','__tsl9_feature_state_bf58','__tsl9_feature_state_bf64','__tsl9_feature_state_bf80','__tsl9_feature_state_bf8c','__tsl9_feature_state_bfa4','__tsl9_feature_state_c91c','__tsl9_ram_2000bdf8','__tsl9_rf_queue','__tsl9_rf_queue_lookup','__tsl9_rf_state','__tsl9_rom_entry','__tsl9_scheduler_slots','__tsl9_settings_c298','__tsl9_settings_c308','__tsl9_settings_c408','__tsl9_settings_c490','__tsl9_settings_c590','__tsl9_settings_c690','__tsl9_settings_default_1a334','__tsl9_stack_top','__tsl9_state_bfb4','__tsl9_timer_state','tsl9_control_reference_1041a','tsl9_dispatch_reference_1051c','tsl9_mode_reference_104ae','tsl9_mode_reference_199fc','tsl9_runtime_unported_1013a','tsl9_runtime_unported_102be','tsl9_runtime_unported_106ec','tsl9_runtime_unported_10754','tsl9_runtime_unported_107c0','tsl9_runtime_unported_10840','tsl9_runtime_unported_1087c','tsl9_runtime_unported_10892','tsl9_runtime_unported_10942','tsl9_runtime_unported_10986','tsl9_runtime_unported_109dc','tsl9_runtime_unported_139e6','tsl9_runtime_unported_152da','tsl9_runtime_unported_17edc','tsl9_runtime_unported_17f9a','tsl9_runtime_unported_17fb4','tsl9_runtime_unported_1835a','tsl9_runtime_unported_8e64','tsl9_runtime_unported_952c','tsl9_runtime_unported_959a','tsl9_runtime_unported_9636','tsl9_runtime_unported_9680','tsl9_runtime_unported_971a','tsl9_runtime_unported_9f6e','tsl9_runtime_unported_a5d0','tsl9_runtime_unported_a5fe','tsl9_runtime_unported_aac2','tsl9_runtime_unported_ab2a','tsl9_runtime_unported_ad16','tsl9_runtime_unported_ad72','tsl9_runtime_unported_af66','tsl9_runtime_unported_af86','tsl9_runtime_unported_afc6','tsl9_runtime_unported_b03e','tsl9_runtime_unported_b0f4','tsl9_runtime_unported_b168','tsl9_runtime_unported_b186','tsl9_runtime_unported_b250','tsl9_runtime_unported_b39c','tsl9_runtime_unported_b3ae','tsl9_runtime_unported_b3be','tsl9_runtime_unported_b57e','tsl9_runtime_unported_b5ba','tsl9_runtime_unported_bb88','tsl9_runtime_unported_bb9c','tsl9_runtime_unported_bbcc','tsl9_runtime_unported_bbec','tsl9_runtime_unported_bbf6','tsl9_runtime_unported_bc00','tsl9_runtime_unported_bc1a','tsl9_runtime_unported_c248','tsl9_runtime_unported_c270','tsl9_runtime_unported_c30e','tsl9_runtime_unported_c4aa','tsl9_runtime_unported_c73e','tsl9_runtime_unported_c7c0','tsl9_runtime_unported_cacc','tsl9_runtime_unported_cae2','tsl9_runtime_unported_caec','tsl9_runtime_unported_caf6','tsl9_runtime_unported_cbca','tsl9_runtime_unported_cce6','tsl9_runtime_unported_cd1e','tsl9_runtime_unported_cd3a','tsl9_runtime_unported_cdf4','tsl9_runtime_unported_ceda','tsl9_runtime_unported_cf62','tsl9_runtime_unported_cfa8','tsl9_runtime_unported_d010','tsl9_runtime_unported_d0e2','tsl9_runtime_unported_d148','tsl9_runtime_unported_d196','tsl9_runtime_unported_d1dc','tsl9_runtime_unported_d22a','tsl9_runtime_unported_d25a','tsl9_runtime_unported_d2b0','tsl9_runtime_unported_d324','tsl9_runtime_unported_d420','tsl9_runtime_unported_d4f2','tsl9_runtime_unported_d526','tsl9_runtime_unported_d69a','tsl9_runtime_unported_d8fe','tsl9_runtime_unported_d952','tsl9_runtime_unported_da56','tsl9_runtime_unported_dd2a','tsl9_runtime_unported_dd76','tsl9_runtime_unported_dd7c','tsl9_runtime_unported_decc','tsl9_runtime_unported_ded2','tsl9_runtime_unported_e030','tsl9_runtime_unported_ee30','tsl9_runtime_unported_eed0','tsl9_runtime_unported_ef80','tsl9_runtime_unported_ef8a','tsl9_runtime_unported_effe','tsl9_runtime_unported_f384','tsl9_runtime_unported_f42c','tsl9_runtime_unported_fa58','tsl9_runtime_unported_fcac','tsl9_runtime_unported_fcbe','tsl9_runtime_unported_fe0c','tsl9_runtime_unported_fe58','tsl9_runtime_unported_fef6','tsl9_runtime_unported_ff48','tsl9_runtime_unported_ff88','tsl9_runtime_unported_ffb2','tsl9_service_reference_152d2','tsl9_service_reference_99c6')}).Count){throw 'Unexpected storage or dependency'}
foreach($nativeApi in @('tsl9_runtime_unported_87c4','tsl9_runtime_unported_aeec','tsl9_runtime_unported_85e2','tsl9_runtime_unported_935c','tsl9_runtime_unported_18caa','tsl9_runtime_unported_15378','tsl9_event_reference_95ec','tsl9_runtime_unported_17a22','tsl9_runtime_unported_8386','tsl9_event_reference_94e6','tsl9_runtime_unported_10bdc','tsl9_runtime_unported_10cfe','tsl9_runtime_unported_10d2e','tsl9_runtime_unported_17dfa','tsl9_runtime_unported_11844','tsl9_runtime_unported_194ee','tsl9_runtime_unported_19512','tsl9_runtime_unported_19544','tsl9_runtime_unported_19736','tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8','tsl9_runtime_unported_112be','tsl9_runtime_unported_196b0','tsl9_runtime_unported_105c8','tsl9_runtime_unported_1291c','tsl9_runtime_unported_19944','tsl9_runtime_unported_829e','tsl9_runtime_unported_10564','tsl9_runtime_unported_10642','tsl9_runtime_unported_10692','tsl9_runtime_unported_106b8','tsl9_runtime_unported_107b2','tsl9_runtime_unported_14af8','tsl9_runtime_unported_82c8','tsl9_runtime_unported_1524e','tsl9_runtime_unported_12fdc','tsl9_runtime_unported_1290a','tsl9_runtime_unported_9432','tsl9_runtime_unported_9936','tsl9_runtime_unported_17176','tsl9_runtime_unported_12b9c','tsl9_runtime_unported_16dac','tsl9_runtime_unported_8202','tsl9_runtime_unported_c612','tsl9_runtime_unported_12864','tsl9_runtime_unported_1687e','tsl9_runtime_unported_17650','tsl9_runtime_unported_179ca','tsl9_runtime_unported_1730e','tsl9_runtime_unported_173bc','tsl9_runtime_unported_12388','tsl9_runtime_unported_1986a','tsl9_runtime_unported_8e82','tsl9_runtime_unported_9e2c','tsl9_runtime_unported_14a54','tsl9_runtime_unported_9b2c','tsl9_runtime_unported_9b14','sc_native_init','tsl9_reset_entry','tsl9_ble_bb_irq','tsl9_ble_lle_irq','tsl9_image_entry','__tsl9_vector_table','tsl9_context_restore_irq','tsl9_exti_5_9_irq','tsl9_rtc_alarm_irq','tsl9_can_rx0_irq','tsl9_timer3_irq','__tsl9_runtime_entry','tsl9_runtime_unported_9a20','tsl9_runtime_unported_19490','tsl9_runtime_unported_9e66')){if($nativeApi -notin $nativeGlobals){throw 'Missing C ABI export'}}
$irqOriginal=Join-Path $nativeRoot '../../apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
if((Get-FileHash -LiteralPath $irqOriginal -Algorithm SHA256).Hash.ToLowerInvariant() -ne '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'){throw 'Original Runtime identity mismatch'}
$irqBytes=[IO.File]::ReadAllBytes($irqOriginal)
if($irqBytes.Length -ne 76800){throw 'Unexpected original length'}
$irqBodies=@();$nativePassed=$true
foreach($irqExpected in @(@{name='tsl9_ble_bb_irq';start=0x18492;bytes=12},@{name='tsl9_ble_lle_irq';start=0x8490;bytes=134})){
 $irqSymbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $irqExpected.name})
 if($irqSymbols.Count -ne 1){throw 'Missing or ambiguous IRQ function'}
 $irqSymbol=$irqSymbols[0];$irqSection=$nativeSections[$irqSymbol.index]
 if($irqSymbol.type -ne 2 -or ($irqSection.flags-band6) -ne 6 -or ($irqSection.flags-band1) -ne 0 -or $irqSymbol.value+$irqSymbol.size -gt $irqSection.size){throw 'Invalid IRQ function range'}
 $irqActual=[byte[]]::new($irqSymbol.size);[Array]::Copy($nativeBytes,$irqSection.offset+$irqSymbol.value,$irqActual,0,$irqSymbol.size)
 $irqSource=[byte[]]::new($irqExpected.bytes);[Array]::Copy($irqBytes,$irqExpected.start-0x8000,$irqSource,0,$irqExpected.bytes)
 $irqActualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($irqActual)).ToLowerInvariant()
 $irqSourceHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($irqSource)).ToLowerInvariant()
 $irqMatch=$irqActual.Length -eq $irqSource.Length -and $irqActualHash -eq $irqSourceHash
 if(-not$irqMatch){$nativePassed=$false}
 $irqBodies+=@([pscustomobject]@{name=$irqExpected.name;original_va=$irqExpected.start;expected_bytes=$irqExpected.bytes;actual_bytes=$irqActual.Length;original_body_sha256=$irqSourceHash;compiled_body_sha256=$irqActualHash;exact_original_bytes=$irqMatch})
}


# Resolve the pointer table against original raw words, not inferred IRQ names.
$vectorSymbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq '__tsl9_vector_table'})
if($vectorSymbols.Count -ne 1){throw 'Missing unique vector object'}
$vectorSymbol=$vectorSymbols[0];$vectorSection=$nativeSections[$vectorSymbol.index]
if($vectorSymbol.type -ne 1 -or $vectorSymbol.size -ne 328 -or ($vectorSection.flags-band7) -ne 2 -or $vectorSymbol.value+$vectorSymbol.size -gt $vectorSection.size){throw 'Vector must be readonly allocated 328B object'}
$vectorRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $vectorSymbol.index})
if($vectorRelocs.Count -ne 62){throw 'Expected 62 vector pointer relocations'}
$vectorPrimitiveBodies=@();$vectorSlots=@();$vectorPassed=$true
$vectorUnported=@()
for($slot=0;$slot -lt 82;$slot++){
 $originalTarget=[BitConverter]::ToUInt32($irqBytes,0x38+4*$slot)
 $tableOffset=$vectorSymbol.value+4*$slot
 if((Read-Native32 ($vectorSection.offset+$tableOffset)) -ne 0){throw 'Unrelocated table contains absolute pointer or nonzero addend'}
 $slotRelocs=@($vectorRelocs|Where-Object {$_.offset -eq $tableOffset})
 if($originalTarget -eq 0){
  if($slotRelocs.Count){throw 'Relocation at zero word'}
  $vectorSlots+=@([pscustomobject]@{word=$slot;original_target=0;kind='observed-zero';relocation=$false})
  continue
 }
 $symbolName=if($originalTarget -eq 0x8000){'tsl9_image_entry'}elseif($originalTarget -eq 0x18492){'tsl9_ble_bb_irq'}elseif($originalTarget -eq 0x8490){'tsl9_ble_lle_irq'}elseif($originalTarget -eq 0x8440){'tsl9_context_restore_irq'}elseif($originalTarget -eq 0x16d22){'tsl9_exti_5_9_irq'}elseif($originalTarget -eq 0x19928){'tsl9_rtc_alarm_irq'}elseif($originalTarget -eq 0x977c){'tsl9_timer3_irq'}elseif($originalTarget -eq 0x12a34){'tsl9_can_rx0_irq'}elseif($originalTarget -in $vectorUnported){'tsl9_vector_unported_'+$originalTarget.ToString('x')}else{'tsl9_default_irq_'+$originalTarget.ToString('x')}
 if($slotRelocs.Count -ne 1 -or $slotRelocs[0].type -ne 1 -or $slotRelocs[0].addend -ne 0){throw 'Expected one R_RISCV_32 pointer with zero addend'}
 $reloc=$slotRelocs[0];$relocSymbol=$nativeSymbolLookup[$reloc.symbol_table.ToString()+':'+$reloc.symbol_index.ToString()]
 $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $symbolName})
 if($targets.Count -ne 1){throw ('Missing unique target: '+$symbolName)}
 $target=$targets[0]
 if($target.index -eq 0){
  if($relocSymbol.name -ne $symbolName -or $reloc.defined){throw 'Unported target is not explicit undefined reference'}
 }else{
  if($relocSymbol.index -ne $target.index -or $relocSymbol.value+$reloc.addend -ne $target.value){throw 'Pointer relocation does not resolve to real target'}
 }
 $vectorSlots+=@([pscustomobject]@{word=$slot;original_target=$originalTarget;symbol=$symbolName;kind=$(if($target.index -eq 0){'unresolved'}else{'defined'});relocation=$true})
}
foreach($primitive in @($vectorSlots|Where-Object {$_.symbol -like 'tsl9_default_irq_*'}|Sort-Object symbol -Unique)){
 $sym=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $primitive.symbol})[0];$sec=$nativeSections[$sym.index]
 $expectedSize=if($primitive.original_target -eq 0x1848c){4}else{2}
 if($sym.type -ne 2 -or ($sec.flags-band7) -ne 6 -or $sym.value+$sym.size -gt $sec.size){throw 'Invalid default primitive function'}
 $actual=[byte[]]::new($sym.size);[Array]::Copy($nativeBytes,$sec.offset+$sym.value,$actual,0,$sym.size)
 $original=[byte[]]::new($expectedSize);[Array]::Copy($irqBytes,$primitive.original_target-0x8000,$original,0,$expectedSize)
 $actualHex=[Convert]::ToHexString($actual).ToLowerInvariant();$originalHex=[Convert]::ToHexString($original).ToLowerInvariant()
 if($originalHex -ne $(if($expectedSize -eq 4){'73002030'}else{'01a0'})){throw 'Original default classification changed'}
 $match=$actualHex -eq $originalHex
 if(-not$match){$vectorPassed=$false}
 $vectorPrimitiveBodies+=@([pscustomobject]@{symbol=$sym.name;original_va=$primitive.original_target;bytes=$sym.size;original_hex=$originalHex;compiled_hex=$actualHex;exact_original_bytes=$match;section=$sym.index})
}
if($vectorPrimitiveBodies.Count -ne 53 -or @($vectorPrimitiveBodies.section|Sort-Object -Unique).Count -ne 53){throw 'Expected 53 separate default functions'}
$imageSymbol=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_image_entry'})[0];$imageSection=$nativeSections[$imageSymbol.index]
if($imageSymbol.type -ne 2 -or $imageSymbol.size -ne 4 -or ($imageSection.flags-band7) -ne 6){throw 'Invalid image entry function'}
$imageWord=Read-Native32 ($imageSection.offset+$imageSymbol.value)
$imageReloc=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $imageSymbol.index -and $_.offset -eq $imageSymbol.value})
if(($imageWord-band0xfff) -ne 0x6f -or $imageReloc.Count -ne 1 -or $imageReloc[0].type -ne 17 -or $imageReloc[0].symbol -ne 'tsl9_reset_entry' -or $imageReloc[0].addend -ne 0){throw 'Expected true JAL x0 reset relocation'}
$nativePassed=$nativePassed -and $vectorPassed

if($nativeRelocations -ne 2222){throw 'Unexpected native relocation count'}

$eventSpecs=@(
 @{name='tsl9_context_restore_irq';start=0x8440;bytes=78;calls=@()},
 @{name='tsl9_exti_5_9_irq';start=0x16d22;bytes=76;calls=@()},
 @{name='tsl9_rtc_alarm_irq';start=0x19928;bytes=28;calls=@(@{offset=10;target=0x18bda;name='tsl9_event_exti_clear_18bda'},@{offset=16;target=0x18fea;name='tsl9_event_rtc_clear_18fea'},@{offset=20;target=0x18fc6;name='tsl9_event_rtc_wait_18fc6'})},
 @{name='tsl9_event_exti_clear_18bda';start=0x18bda;bytes=10;calls=@()},
 @{name='tsl9_event_rtc_wait_18fc6';start=0x18fc6;bytes=16;calls=@()},
 @{name='tsl9_event_rtc_clear_core_18fd6';start=0x18fd6;bytes=20;calls=@()},
 @{name='tsl9_event_rtc_clear_18fea';start=0x18fea;bytes=4;calls=@(@{offset=0;target=0x18fd6;name='tsl9_event_rtc_clear_core_18fd6'})}
)
$eventBodies=@();$eventAllPassed=$true
foreach($eventExpected in $eventSpecs){
 $eventSymbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $eventExpected.name})
 if($eventSymbols.Count -ne 1){throw 'Missing unique event function'}
 $eventSymbol=$eventSymbols[0];$eventSection=$nativeSections[$eventSymbol.index]
 if($eventSymbol.type -ne 2 -or ($eventSection.flags-band7) -ne 6 -or $eventSymbol.value+$eventSymbol.size -gt $eventSection.size){throw 'Invalid event code range'}
 $eventActual=[byte[]]::new($eventSymbol.size);[Array]::Copy($nativeBytes,$eventSection.offset+$eventSymbol.value,$eventActual,0,$eventSymbol.size)
 $eventSource=[byte[]]::new($eventExpected.bytes);[Array]::Copy($irqBytes,$eventExpected.start-0x8000,$eventSource,0,$eventExpected.bytes)
 $eventMatch=$eventActual.Length -eq $eventSource.Length
 $eventCallChecks=@()
 foreach($eventCall in $eventExpected.calls){
  $originalWord=[BitConverter]::ToUInt32($eventSource,$eventCall.offset)
  $originalImm=(($originalWord-shr31)-band1)*0x100000+(($originalWord-shr21)-band0x3ff)*2+(($originalWord-shr20)-band1)*0x800+(($originalWord-shr12)-band255)*0x1000
  if($originalImm-band0x100000){$originalImm-=0x200000}
  if(($originalWord-band0x7f) -ne 0x6f -or $eventExpected.start+$eventCall.offset+$originalImm -ne $eventCall.target){throw 'Original symbolic call oracle mismatch'}
  $calls=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $eventSymbol.index -and $_.offset -eq $eventSymbol.value+$eventCall.offset})
  $ok=$false
  if($eventMatch -and $calls.Count -eq 1){
   $actualWord=[BitConverter]::ToUInt32($eventActual,$eventCall.offset)
   $ok=$calls[0].type -eq 17 -and $calls[0].addend -eq 0 -and ($actualWord-band0xfff) -eq ($originalWord-band0xfff)
   $targetSymbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $eventCall.name})
   if($targetSymbols.Count -ne 1 -or -not$targetSymbols[0].index){$ok=$false}else{
    $target=$targetSymbols[0];$relocSymbol=$nativeSymbolLookup[$calls[0].symbol_table.ToString()+':'+$calls[0].symbol_index.ToString()]
    $ok=$ok -and $relocSymbol.index -eq $target.index -and $relocSymbol.value+$calls[0].addend -eq $target.value
   }
   # Only JAL immediate bits are excluded; opcode/rd and target proof remain.
   [BitConverter]::GetBytes([uint32]($actualWord-band0xfff)).CopyTo($eventActual,$eventCall.offset)
   [BitConverter]::GetBytes([uint32]($originalWord-band0xfff)).CopyTo($eventSource,$eventCall.offset)
  }
  if(-not$ok){$eventMatch=$false}
  $eventCallChecks+=@([pscustomobject]@{offset=$eventCall.offset;original_target=$eventCall.target;symbol=$eventCall.name;jump_relocation_verified=$ok})
 }
 $eventActualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($eventActual)).ToLowerInvariant()
 $eventSourceHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($eventSource)).ToLowerInvariant()
 $eventMatch=$eventMatch -and $eventActualHash -eq $eventSourceHash
 $eventExpectedRelocs=@($eventExpected.calls).Count
 $eventActualRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $eventSymbol.index -and $_.offset -ge $eventSymbol.value -and $_.offset -lt $eventSymbol.value+$eventSymbol.size}).Count
 if($eventActualRelocs -ne $eventExpectedRelocs){$eventMatch=$false}
 if(-not$eventMatch){$eventAllPassed=$false}
 $eventBodies+=@([pscustomobject]@{name=$eventExpected.name;original_va=$eventExpected.start;expected_bytes=$eventExpected.bytes;actual_bytes=$eventSymbol.size;original_normalized_sha256=$eventSourceHash;compiled_normalized_sha256=$eventActualHash;exact_nonrelocated_bytes=$eventMatch;symbolic_jumps=$eventCallChecks})
}
$nativePassed=$nativePassed -and $eventAllPassed


$peripheralSpecs=@(
 @{name='tsl9_can_rx0_irq';start=76340;bytes=52;calls=@(@{offset=20;target=101068;name='tsl9_periph_can_capture_18acc';width=4},@{offset=38;target=76248;name='tsl9_periph_can_enqueue_129d8';width=4});pairs=@()},
 @{name='tsl9_periph_can_capture_18acc';start=101068;bytes=164;calls=@();pairs=@()},
 @{name='tsl9_periph_can_enqueue_129d8';start=76248;bytes=92;calls=@();pairs=@(@{offset=10;lo_offset=14;original_target=536920116;symbol='__tsl9_can_rx_slots';addend=0;lo_type=24})},
 @{name='tsl9_timer3_irq';start=38780;bytes=442;calls=@(@{offset=52;target=33200;name='tsl9_periph_clock_81b0';width=4},@{offset=202;target=33200;name='tsl9_periph_clock_81b0';width=4},@{offset=248;target=33200;name='tsl9_periph_clock_81b0';width=4},@{offset=366;target=33200;name='tsl9_periph_clock_81b0';width=4},@{offset=398;target=37836;name='tsl9_periph_timer_stop_93cc';width=2},@{offset=412;target=37836;name='tsl9_periph_timer_stop_93cc';width=2});pairs=@(@{offset=28;lo_offset=32;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=24},@{offset=64;lo_offset=68;original_target=536919745;symbol='__tsl9_timer_state';addend=5;lo_type=24},@{offset=104;lo_offset=108;original_target=536919746;symbol='__tsl9_timer_state';addend=6;lo_type=24},@{offset=154;lo_offset=158;original_target=536919744;symbol='__tsl9_timer_state';addend=4;lo_type=24},@{offset=206;lo_offset=210;original_target=536919746;symbol='__tsl9_timer_state';addend=6;lo_type=24},@{offset=230;lo_offset=234;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=25},@{offset=252;lo_offset=256;original_target=536919746;symbol='__tsl9_timer_state';addend=6;lo_type=24},@{offset=278;lo_offset=282;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=25},@{offset=292;lo_offset=296;original_target=536919745;symbol='__tsl9_timer_state';addend=5;lo_type=25},@{offset=316;lo_offset=320;original_target=536919746;symbol='__tsl9_timer_state';addend=6;lo_type=25},@{offset=348;lo_offset=352;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25},@{offset=356;lo_offset=360;original_target=536919748;symbol='__tsl9_timer_state';addend=8;lo_type=24},@{offset=370;lo_offset=374;original_target=536919748;symbol='__tsl9_timer_state';addend=8;lo_type=24},@{offset=380;lo_offset=384;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=25},@{offset=388;lo_offset=392;original_target=536919748;symbol='__tsl9_timer_state';addend=8;lo_type=25},@{offset=402;lo_offset=406;original_target=536919745;symbol='__tsl9_timer_state';addend=5;lo_type=25},@{offset=420;lo_offset=424;original_target=536919752;symbol='__tsl9_timer_state';addend=12;lo_type=25},@{offset=432;lo_offset=436;original_target=536919744;symbol='__tsl9_timer_state';addend=4;lo_type=25})},
 @{name='tsl9_periph_clock_81b0';start=33200;bytes=26;calls=@();pairs=@()},
 @{name='tsl9_periph_timer_stop_93cc';start=37836;bytes=34;calls=@();pairs=@()}
)
$peripheralBodies=@();$peripheralAllPassed=$true
foreach($expected in $peripheralSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne 0xef){throw 'Original call must be JAL ra'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   if(($sourceValue-band0xe003) -ne 0x2001){throw 'Original call must be RV32 C.JAL'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1 -and $targets[0].index){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $ok=$hiRel[0].type -eq 23 -and $hiRel[0].symbol -eq $pair.symbol -and -not$hiRel[0].defined -and $hiRel[0].addend -eq $pair.addend -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$peripheralAllPassed=$false}
 $peripheralBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $peripheralAllPassed

$entrySpecs=@(
 @{name='__tsl9_runtime_entry';start=36838;bytes=18;calls=@(@{offset=4;target=37422;name='tsl9_entry_init_922e';width=2;rd=1;defined=$true},@{offset=6;target=33152;name='tsl9_entry_main_8180';width=4;rd=1;defined=$true});pairs=@()},
 @{name='tsl9_entry_main_8180';start=33152;bytes=42;calls=@(@{offset=30;target=93550;name='tsl9_entry_exti_consume_16d6e';width=4;rd=1;defined=$true},@{offset=34;target=76392;name='tsl9_entry_can_consume_12a68';width=4;rd=1;defined=$true});pairs=@()},
 @{name='tsl9_entry_init_922e';start=37422;bytes=64;calls=@(@{offset=4;target=99720;name='tsl9_entry_clock_update_18588';width=4;rd=1;defined=$true},@{offset=8;target=39456;name='tsl9_runtime_unported_9a20';width=4;rd=1;defined=$true},@{offset=12;target=103568;name='tsl9_runtime_unported_19490';width=4;rd=1;defined=$true},@{offset=16;target=40550;name='tsl9_runtime_unported_9e66';width=4;rd=1;defined=$true},@{offset=20;target=77788;name='tsl9_runtime_unported_12fdc';width=4;rd=1;defined=$true},@{offset=24;target=36482;name='tsl9_runtime_unported_8e82';width=2;rd=1;defined=$true},@{offset=26;target=39724;name='tsl9_runtime_unported_9b2c';width=4;rd=1;defined=$true},@{offset=30;target=39222;name='tsl9_runtime_unported_9936';width=2;rd=1;defined=$true},@{offset=32;target=40492;name='tsl9_runtime_unported_9e2c';width=4;rd=1;defined=$true},@{offset=36;target=76700;name='tsl9_runtime_unported_12b9c';width=4;rd=1;defined=$true},@{offset=40;target=84564;name='tsl9_runtime_unported_14a54';width=4;rd=1;defined=$true},@{offset=44;target=86606;name='tsl9_runtime_unported_1524e';width=4;rd=1;defined=$true},@{offset=48;target=93612;name='tsl9_runtime_unported_16dac';width=4;rd=1;defined=$true},@{offset=52;target=94582;name='tsl9_runtime_unported_17176';width=4;rd=1;defined=$true},@{offset=60;target=96714;name='tsl9_runtime_unported_179ca';width=4;rd=0;defined=$true});pairs=@()},
 @{name='tsl9_entry_clock_update_18588';start=99720;bytes=174;calls=@();pairs=@()},
 @{name='tsl9_entry_exti_consume_16d6e';start=93550;bytes=62;calls=@(@{offset=22;target=92286;name='tsl9_runtime_unported_1687e';width=4;rd=1;defined=$true},@{offset=48;target=92286;name='tsl9_runtime_unported_1687e';width=4;rd=1;defined=$true});pairs=@()},
 @{name='tsl9_entry_can_consume_12a68';start=76392;bytes=308;calls=@(@{offset=88;target=33480;name='tsl9_runtime_unported_82c8';width=4;rd=1;defined=$true},@{offset=182;target=33282;name='tsl9_runtime_unported_8202';width=4;rd=1;defined=$true},@{offset=190;target=37938;name='tsl9_runtime_unported_9432';width=4;rd=1;defined=$true},@{offset=196;target=39700;name='tsl9_runtime_unported_9b14';width=4;rd=1;defined=$true},@{offset=212;target=76042;name='tsl9_runtime_unported_1290a';width=4;rd=1;defined=$true},@{offset=238;target=76042;name='tsl9_runtime_unported_1290a';width=4;rd=1;defined=$true},@{offset=282;target=75876;name='tsl9_runtime_unported_12864';width=4;rd=1;defined=$true},@{offset=302;target=84728;name='tsl9_runtime_unported_14af8';width=4;rd=1;defined=$true});pairs=@(@{offset=22;lo_offset=26;original_target=536920116;symbol='__tsl9_can_rx_slots';addend=0;lo_type=24})}
)
$entryBodies=@();$entryAllPassed=$true
foreach($expected in $entrySpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   if(($sourceValue-band0xe003) -ne 0x2001){throw 'Original call must be RV32 C.JAL'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $ok=$hiRel[0].type -eq 23 -and $hiRel[0].symbol -eq $pair.symbol -and -not$hiRel[0].defined -and $hiRel[0].addend -eq $pair.addend -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$entryAllPassed=$false}
 $entryBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $entryAllPassed

$boardSpecs=@(
 @{name='tsl9_runtime_unported_9a20';start=39456;bytes=144;calls=@(@{offset=28;width=4;target=102038;name='tsl9_board_rcc_apb1_enable_18e96';rd=1;defined=$true},@{offset=40;width=4;target=102008;name='tsl9_board_rcc_apb2_enable_18e78';rd=1;defined=$true},@{offset=50;width=4;target=102098;name='tsl9_board_rcc_apb1_reset_18ed2';rd=1;defined=$true},@{offset=60;width=4;target=102098;name='tsl9_board_rcc_apb1_reset_18ed2';rd=1;defined=$true},@{offset=70;width=4;target=102068;name='tsl9_board_rcc_apb2_reset_18eb4';rd=1;defined=$true},@{offset=80;width=4;target=102068;name='tsl9_board_rcc_apb2_reset_18eb4';rd=1;defined=$true});pairs=@()},
 @{name='tsl9_runtime_unported_19490';start=103568;bytes=40;calls=@();pairs=@()},
 @{name='tsl9_runtime_unported_9e66';start=40550;bytes=40;calls=@();pairs=@()},
 @{name='tsl9_board_rcc_apb2_enable_18e78';start=102008;bytes=30;calls=@();pairs=@()},
 @{name='tsl9_board_rcc_apb1_enable_18e96';start=102038;bytes=30;calls=@();pairs=@()},
 @{name='tsl9_board_rcc_apb2_reset_18eb4';start=102068;bytes=30;calls=@();pairs=@()},
 @{name='tsl9_board_rcc_apb1_reset_18ed2';start=102098;bytes=30;calls=@();pairs=@()}
)
$boardBodies=@();$boardAllPassed=$true
foreach($expected in $boardSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   if(($sourceValue-band0xe003) -ne 0x2001){throw 'Original call must be RV32 C.JAL'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $ok=$hiRel[0].type -eq 23 -and $hiRel[0].symbol -eq $pair.symbol -and -not$hiRel[0].defined -and $hiRel[0].addend -eq $pair.addend -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$boardAllPassed=$false}
 $boardBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $boardAllPassed

$sgpioSpecs=@(
 @{name='tsl9_runtime_unported_9b2c';start=39724;bytes=64;calls=@(@{offset=40;width=4;target=37122;name='tsl9_sgpio_register_9102';rd=1;defined=$true},@{offset=56;width=2;target=39426;name='tsl9_sgpio_pin_init_9a02';rd=1;defined=$true},@{offset=62;width=2;target=39630;name='tsl9_sgpio_idle_9ace';rd=0;defined=$true});pairs=@(@{offset=32;lo_offset=36;original_target=39600;symbol='tsl9_sgpio_expire_9ab0';addend=0;lo_type=24;defined=$true})},
 @{name='tsl9_runtime_unported_9b14';start=39700;bytes=24;calls=@();pairs=@()},
 @{name='tsl9_sgpio_register_9102';start=37122;bytes=300;calls=@();pairs=@(@{offset=14;lo_offset=18;original_target=536919560;symbol='__tsl9_scheduler_slots';addend=0;lo_type=24;defined=$false},@{offset=100;lo_offset=104;original_target=536919560;symbol='__tsl9_scheduler_slots';addend=0;lo_type=24;defined=$false})},
 @{name='tsl9_sgpio_pin_init_9a02';start=39426;bytes=30;calls=@(@{offset=20;width=4;target=101596;name='tsl9_sgpio_config_18cdc';rd=1;defined=$true});pairs=@()},
 @{name='tsl9_sgpio_config_18cdc';start=101596;bytes=194;calls=@();pairs=@()},
 @{name='tsl9_sgpio_idle_9ace';start=39630;bytes=18;calls=@();pairs=@()},
 @{name='tsl9_sgpio_expire_9ab0';start=39600;bytes=18;calls=@();pairs=@()}
)
$sgpioBodies=@();$sgpioAllPassed=$true
foreach($expected in $sgpioSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$sgpioAllPassed=$false}
 $sgpioBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $sgpioAllPassed

$configSpecs=@(
 @{name='tsl9_runtime_unported_9e2c';start=40492;bytes=58;calls=@(@{offset=8;width=2;target=40350;name='tsl9_config_read_9d9e';rd=1;defined=$true},@{offset=46;width=2;target=40310;name='tsl9_config_persist_9d76';rd=1;defined=$true},@{offset=48;width=4;target=37724;name='tsl9_runtime_unported_935c';rd=1;defined=$true});pairs=@()},
 @{name='tsl9_runtime_unported_14a54';start=84564;bytes=62;calls=@();pairs=@(@{offset=10;lo_offset=14;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false})},
 @{name='tsl9_config_persist_9d76';start=40310;bytes=40;calls=@(@{offset=30;width=2;target=39788;name='tsl9_storage_page_9b6c';rd=1;defined=$true});pairs=@()},
 @{name='tsl9_config_read_9d9e';start=40350;bytes=34;calls=@();pairs=@()},
 @{name='tsl9_storage_page_9b6c';start=39788;bytes=64;calls=@(@{offset=20;width=4;target=101356;name='tsl9_storage_unlock_18bec';rd=1;defined=$true},@{offset=28;width=4;target=101348;name='tsl9_storage_status_18be4';rd=1;defined=$true},@{offset=34;width=4;target=101400;name='tsl9_storage_erase_18c18';rd=1;defined=$true},@{offset=42;width=4;target=101446;name='tsl9_storage_program_18c46';rd=1;defined=$true},@{offset=46;width=4;target=101386;name='tsl9_storage_lock_18c0a';rd=1;defined=$true});pairs=@()},
 @{name='tsl9_storage_status_18be4';start=101348;bytes=8;calls=@();pairs=@()},
 @{name='tsl9_storage_unlock_18bec';start=101356;bytes=30;calls=@();pairs=@()},
 @{name='tsl9_storage_lock_18c0a';start=101386;bytes=14;calls=@();pairs=@()},
 @{name='tsl9_storage_erase_18c18';start=101400;bytes=46;calls=@();pairs=@()},
 @{name='tsl9_storage_program_18c46';start=101446;bytes=100;calls=@();pairs=@()}
)
$configBodies=@();$configAllPassed=$true
foreach($expected in $configSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$configAllPassed=$false}
 $configBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $configAllPassed

$bleSpecs=@(
 @{name='tsl9_runtime_unported_87c4';start=34756;bytes=632;calls=@();pairs=@(@{offset=172;lo_offset=176;original_target=536916364;symbol='__tsl9_ble_state';addend=0;lo_type=24;defined=$false;role='RAM-address'},@{offset=246;lo_offset=250;original_target=536919544;symbol='__tsl9_ram_2000bdf8';addend=0;lo_type=24;defined=$false;role='RAM-address'},@{offset=344;lo_offset=348;original_target=536916364;symbol='__tsl9_ble_state';addend=0;lo_type=24;defined=$false;role='RAM-address'},@{offset=368;lo_offset=372;original_target=536919544;symbol='__tsl9_ram_2000bdf8';addend=0;lo_type=24;defined=$false;role='RAM-address'},@{offset=614;lo_offset=618;original_target=105080;symbol='__tsl9_ble_const_19a78';addend=0;lo_type=24;defined=$false;role='opaque-source-address'})},
 @{name='tsl9_runtime_unported_85e2';start=34274;bytes=406;calls=@(@{offset=22;width=2;target=34240;name='tsl9_ble_param_85c0';rd=1;defined=$true},@{offset=226;width=2;target=34240;name='tsl9_ble_param_85c0';rd=1;defined=$true},@{offset=270;width=2;target=34240;name='tsl9_ble_param_85c0';rd=1;defined=$true},@{offset=398;width=2;target=34240;name='tsl9_ble_param_85c0';rd=1;defined=$true});pairs=@(@{offset=306;lo_offset=310;original_target=105092;symbol='tsl9_ble_advertising_19a84';addend=0;lo_type=24;defined=$true;role='already-retained-readonly-data'})},
 @{name='tsl9_runtime_unported_8e82';start=36482;bytes=356;calls=@(@{offset=36;width=4;target=104246;name='tsl9_runtime_unported_19736';rd=1;defined=$true},@{offset=40;width=4;target=104554;name='tsl9_runtime_unported_1986a';rd=1;defined=$true},@{offset=44;width=2;target=36952;name='tsl9_ble_scheduler_init_9058';rd=1;defined=$true},@{offset=108;width=4;target=34240;name='tsl9_ble_param_85c0';rd=1;defined=$true},@{offset=306;width=4;target=74632;name='tsl9_runtime_unported_12388';rd=1;defined=$true},@{offset=310;width=4;target=95164;name='tsl9_runtime_unported_173bc';rd=1;defined=$true});pairs=@(@{offset=26;lo_offset=30;original_target=536916364;symbol='__tsl9_ble_state';addend=0;lo_type=24;defined=$false;role='data'},@{offset=78;lo_offset=82;original_target=34756;symbol='tsl9_runtime_unported_87c4';addend=0;lo_type=24;defined=$true;role='function'},@{offset=116;lo_offset=120;original_target=105092;symbol='tsl9_ble_advertising_19a84';addend=0;lo_type=24;defined=$true;role='data'},@{offset=216;lo_offset=220;original_target=34756;symbol='tsl9_runtime_unported_87c4';addend=0;lo_type=24;defined=$true;role='function'},@{offset=234;lo_offset=238;original_target=34756;symbol='tsl9_runtime_unported_87c4';addend=0;lo_type=24;defined=$true;role='function'},@{offset=274;lo_offset=278;original_target=105108;symbol='__tsl9_ble_service_callbacks';addend=0;lo_type=24;defined=$false;role='data'},@{offset=328;lo_offset=332;original_target=34274;symbol='tsl9_runtime_unported_85e2';addend=0;lo_type=24;defined=$true;role='function'})},
 @{name='tsl9_ble_scheduler_init_9058';start=36952;bytes=54;calls=@();pairs=@(@{offset=18;lo_offset=22;original_target=536919560;symbol='__tsl9_scheduler_slots';addend=0;lo_type=24;defined=$false;role='data'},@{offset=32;lo_offset=36;original_target=36856;symbol='tsl9_ble_scheduler_event_8ff8';addend=0;lo_type=24;defined=$true;role='function'})},
 @{name='tsl9_ble_scheduler_event_8ff8';start=36856;bytes=96;calls=@();pairs=@(@{offset=26;lo_offset=30;original_target=536919560;symbol='__tsl9_scheduler_slots';addend=0;lo_type=24;defined=$false;role='data'})},
 @{name='tsl9_ble_param_85c0';start=34240;bytes=34;calls=@();pairs=@()}
)
$bleBodies=@();$bleAllPassed=$true
foreach($expected in $bleSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$bleAllPassed=$false}
 $bleBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $bleAllPassed
$bleReadOnly=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_ble_advertising_19a84'})
if($bleReadOnly.Count -ne 1 -or $bleReadOnly[0].type -ne 1 -or $bleReadOnly[0].index -eq 0 -or $bleReadOnly[0].size -ne 13){throw 'Missing exact readonly AD symbol'}
$bleRo=$bleReadOnly[0];$bleRoSection=$nativeSections[$bleRo.index]
if(($bleRoSection.flags -band 7) -ne 2 -or $bleRo.value+$bleRo.size -gt $bleRoSection.size){throw 'AD section must be allocated readonly data'}
$bleRoBytes=[byte[]]::new(13);[Array]::Copy($nativeBytes,$bleRoSection.offset+$bleRo.value,$bleRoBytes,0,13)
$bleRoOriginal=[byte[]]::new(13);[Array]::Copy($irqBytes,0x19a84-0x8000,$bleRoOriginal,0,13)
$bleRoRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $bleRo.index -and $_.offset -ge $bleRo.value -and $_.offset -lt $bleRo.value+13})
$bleRoExact=[Convert]::ToHexString($bleRoBytes) -eq [Convert]::ToHexString($bleRoOriginal) -and $bleRoRelocs.Count -eq 0
$bleRoProof=[pscustomobject]@{name='tsl9_ble_advertising_19a84';original_va=0x19a84;bytes=13;readonly=$true;relocations=$bleRoRelocs.Count;exact_original_bytes=$bleRoExact;sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bleRoBytes)).ToLowerInvariant()}
$nativePassed=$nativePassed -and $bleRoExact

$busInitSpecs=@(@{name='tsl9_runtime_unported_12b9c';start=76700;bytes=194;calls=@(@{offset=58;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=76;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=88;width=4;target=34072;name='tsl9_internal_memset_8518';rd=1;defined=$true},@{offset=162;width=4;target=100356;name='tsl9_init_can_registers_18804';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;symbol='__tsl9_can_rx_slots';role='data';original_target=536920116;addend=0;lo_type=24;defined=$false;low_opcode='addi'},@{offset=36;lo_offset=40;symbol='__tsl9_can_aux_state';role='data';original_target=536920500;addend=0;lo_type=24;defined=$false;low_opcode='addi'})},@{name='tsl9_runtime_unported_16dac';start=93612;bytes=378;calls=@(@{offset=62;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=164;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=180;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=196;width=4;target=101790;name='tsl9_init_gpio_route_18d9e';rd=1;defined=$true},@{offset=210;width=4;target=101790;name='tsl9_init_gpio_route_18d9e';rd=1;defined=$true},@{offset=234;width=4;target=101232;name='tsl9_init_exti_config_18b70';rd=1;defined=$true},@{offset=248;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=258;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=270;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=284;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=296;width=4;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=342;width=4;target=103448;name='tsl9_init_spi_registers_19418';rd=1;defined=$true},@{offset=352;width=4;target=103538;name='tsl9_init_spi_enable_19472';rd=1;defined=$true});pairs=@(@{offset=30;lo_offset=34;symbol='tsl9_runtime_unported_16c6c';role='callback-address';original_target=93292;addend=0;lo_type=24;defined=$true;low_opcode='addi'})},@{name='tsl9_init_can_registers_18804';start=100356;bytes=242;calls=@();pairs=@()},@{name='tsl9_init_exti_config_18b70';start=101232;bytes=106;calls=@();pairs=@()},@{name='tsl9_init_gpio_route_18d9e';start=101790;bytes=44;calls=@();pairs=@()},@{name='tsl9_init_spi_registers_19418';start=103448;bytes=90;calls=@();pairs=@()},@{name='tsl9_init_spi_enable_19472';start=103538;bytes=30;calls=@();pairs=@()})
$busInitBodies=@();$busInitAllPassed=$true
foreach($expected in $busInitSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$busInitAllPassed=$false}
 $busInitBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $busInitAllPassed

$bridgeFrameSpecs=@(@{name='tsl9_runtime_unported_82c8';start=33480;bytes=190;calls=@(@{offset=150;width=4;target=36090;name='tsl9_ble_frame_8cfa';rd=1;defined=$true});pairs=@(@{offset=32;lo_offset=36;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_ble_frame_8cfa';start=36090;bytes=280;calls=@();pairs=@(@{offset=128;lo_offset=132;original_target=536916364;symbol='__tsl9_ble_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})})
$bridgeFrameBodies=@();$bridgeFrameAllPassed=$true
foreach($expected in $bridgeFrameSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$bridgeFrameAllPassed=$false}
 $bridgeFrameBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $bridgeFrameAllPassed


$featureInitSpecs=@(@{name='tsl9_runtime_unported_aeec';start=44780;bytes=44;calls=@();pairs=@()},@{name='tsl9_feature_init_a2a0';start=41632;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_a936';start=43318;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919760;symbol='__tsl9_feature_state_bed0';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_aed6';start=44758;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919776;symbol='__tsl9_feature_state_bee0';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_af18';start=44824;bytes=78;calls=@();pairs=@(@{offset=44;lo_offset=48;original_target=44780;symbol='tsl9_runtime_unported_aeec';addend=0;lo_type=24;defined=$true;role='callback-address';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_b060';start=45152;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_b46a';start=46186;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919788;symbol='__tsl9_feature_state_beec';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_c25a';start=49754;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919804;symbol='__tsl9_feature_state_befc';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_c516';start=50454;bytes=46;calls=@();pairs=@(@{offset=16;lo_offset=20;original_target=536919832;symbol='__tsl9_feature_state_bf18';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_cd08';start=52488;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919844;symbol='__tsl9_feature_state_bf24';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_cf4c';start=53068;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919860;symbol='__tsl9_feature_state_bf34';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_cff4';start=53236;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_d0cc';start=53452;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919876;symbol='__tsl9_feature_state_bf44';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_d39c';start=54172;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919896;symbol='__tsl9_feature_state_bf58';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_d514';start=54548;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_d5e4';start=54756;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_df2e';start=57134;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919908;symbol='__tsl9_feature_state_bf64';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_ef6a';start=61290;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919936;symbol='__tsl9_feature_state_bf80';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_f6fe';start=63230;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919948;symbol='__tsl9_feature_state_bf8c';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_f906';start=63750;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_f9c2';start=63938;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_fdfa';start=65018;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_fee4';start=65252;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_1000a';start=65546;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919972;symbol='__tsl9_feature_state_bfa4';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_feature_init_10128';start=65832;bytes=18;calls=@();pairs=@()},@{name='tsl9_feature_init_10a9a';start=68250;bytes=22;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536919984;symbol='__tsl9_state_bfb4';addend=-4;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_runtime_unported_1524e';start=86606;bytes=132;calls=@(@{offset=20;width=4;target=68250;name='tsl9_feature_init_10a9a';rd=1;defined=$true},@{offset=24;width=4;target=53452;name='tsl9_feature_init_d0cc';rd=1;defined=$true},@{offset=28;width=4;target=41632;name='tsl9_feature_init_a2a0';rd=1;defined=$true},@{offset=32;width=4;target=44824;name='tsl9_feature_init_af18';rd=1;defined=$true},@{offset=36;width=4;target=54756;name='tsl9_feature_init_d5e4';rd=1;defined=$true},@{offset=40;width=4;target=53236;name='tsl9_feature_init_cff4';rd=1;defined=$true},@{offset=44;width=4;target=65546;name='tsl9_feature_init_1000a';rd=1;defined=$true},@{offset=48;width=4;target=50740;name='tsl9_internal_tx_clear_c634';rd=1;defined=$true},@{offset=52;width=4;target=65252;name='tsl9_feature_init_fee4';rd=1;defined=$true},@{offset=56;width=4;target=54172;name='tsl9_feature_init_d39c';rd=1;defined=$true},@{offset=60;width=4;target=45152;name='tsl9_feature_init_b060';rd=1;defined=$true},@{offset=64;width=4;target=46186;name='tsl9_feature_init_b46a';rd=1;defined=$true},@{offset=68;width=4;target=57134;name='tsl9_feature_init_df2e';rd=1;defined=$true},@{offset=72;width=4;target=52488;name='tsl9_feature_init_cd08';rd=1;defined=$true},@{offset=76;width=4;target=53068;name='tsl9_feature_init_cf4c';rd=1;defined=$true},@{offset=80;width=4;target=63230;name='tsl9_feature_init_f6fe';rd=1;defined=$true},@{offset=84;width=4;target=63938;name='tsl9_feature_init_f9c2';rd=1;defined=$true},@{offset=88;width=4;target=63750;name='tsl9_feature_init_f906';rd=1;defined=$true},@{offset=92;width=4;target=65018;name='tsl9_feature_init_fdfa';rd=1;defined=$true},@{offset=96;width=4;target=44758;name='tsl9_feature_init_aed6';rd=1;defined=$true},@{offset=100;width=4;target=43318;name='tsl9_feature_init_a936';rd=1;defined=$true},@{offset=104;width=4;target=49754;name='tsl9_feature_init_c25a';rd=1;defined=$true},@{offset=108;width=4;target=50454;name='tsl9_feature_init_c516';rd=1;defined=$true},@{offset=112;width=4;target=54548;name='tsl9_feature_init_d514';rd=1;defined=$true},@{offset=116;width=4;target=61290;name='tsl9_feature_init_ef6a';rd=1;defined=$true},@{offset=120;width=4;target=65832;name='tsl9_feature_init_10128';rd=1;defined=$true},@{offset=128;width=4;target=99180;name='tsl9_feature_init_1836c';rd=0;defined=$true});pairs=@()},@{name='tsl9_feature_init_1836c';start=99180;bytes=24;calls=@();pairs=@(@{offset=14;lo_offset=18;original_target=536922396;symbol='__tsl9_feature_state_c91c';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})})
$featureInitBodies=@();$featureInitAllPassed=$true
foreach($expected in $featureInitSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$featureInitAllPassed=$false}
 $featureInitBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $featureInitAllPassed

$settingsLoadSpecs=@(@{name='tsl9_settings_write_12c5e';start=76894;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536921232;symbol='__tsl9_settings_c490';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12c90';start=76944;bytes=118;calls=@(@{offset=114;width=4;target=76894;name='tsl9_settings_write_12c5e';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536921232;symbol='__tsl9_settings_c490';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_write_12d06';start=77062;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536920840;symbol='__tsl9_settings_c308';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12d38';start=77112;bytes=48;calls=@(@{offset=44;width=4;target=77062;name='tsl9_settings_write_12d06';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536920840;symbol='__tsl9_settings_c308';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_write_12d68';start=77160;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536921488;symbol='__tsl9_settings_c590';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12d9a';start=77210;bytes=216;calls=@(@{offset=212;width=4;target=77160;name='tsl9_settings_write_12d68';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536921488;symbol='__tsl9_settings_c590';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_write_12e72';start=77426;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536921744;symbol='__tsl9_settings_c690';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12ea4';start=77476;bytes=82;calls=@(@{offset=78;width=4;target=77426;name='tsl9_settings_write_12e72';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536921744;symbol='__tsl9_settings_c690';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_write_12ef6';start=77558;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536921096;symbol='__tsl9_settings_c408';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12f28';start=77608;bytes=48;calls=@(@{offset=44;width=4;target=77558;name='tsl9_settings_write_12ef6';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536921096;symbol='__tsl9_settings_c408';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_write_12f58';start=77656;bytes=50;calls=@(@{offset=38;width=4;target=39788;name='tsl9_internal_storage_page_9b6c';rd=1;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=536920728;symbol='__tsl9_settings_c298';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_settings_default_12f8a';start=77706;bytes=82;calls=@(@{offset=78;width=4;target=77656;name='tsl9_settings_write_12f58';rd=0;defined=$true});pairs=@(@{offset=12;lo_offset=16;original_target=536920728;symbol='__tsl9_settings_c298';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=58;lo_offset=62;original_target=107316;symbol='__tsl9_settings_default_1a334';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_runtime_unported_12fdc';start=77788;bytes=328;calls=@(@{offset=66;width=4;target=77706;name='tsl9_settings_default_12f8a';rd=1;defined=$true},@{offset=114;width=4;target=76944;name='tsl9_settings_default_12c90';rd=1;defined=$true},@{offset=162;width=4;target=77112;name='tsl9_settings_default_12d38';rd=1;defined=$true},@{offset=210;width=4;target=77210;name='tsl9_settings_default_12d9a';rd=1;defined=$true},@{offset=258;width=4;target=77476;name='tsl9_settings_default_12ea4';rd=1;defined=$true},@{offset=310;width=4;target=77608;name='tsl9_settings_default_12f28';rd=0;defined=$true});pairs=@(@{offset=22;lo_offset=26;original_target=536920728;symbol='__tsl9_settings_c298';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=32;lo_offset=36;original_target=536920728;symbol='__tsl9_settings_c298';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=40;lo_offset=44;original_target=536920732;symbol='__tsl9_settings_c298';addend=4;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=88;lo_offset=92;original_target=536921232;symbol='__tsl9_settings_c490';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=98;lo_offset=102;original_target=536921487;symbol='__tsl9_settings_c490';addend=255;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false},@{offset=136;lo_offset=140;original_target=536920840;symbol='__tsl9_settings_c308';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=146;lo_offset=150;original_target=536921095;symbol='__tsl9_settings_c308';addend=255;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false},@{offset=184;lo_offset=188;original_target=536921488;symbol='__tsl9_settings_c590';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=194;lo_offset=198;original_target=536921743;symbol='__tsl9_settings_c590';addend=255;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false},@{offset=232;lo_offset=236;original_target=536921744;symbol='__tsl9_settings_c690';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=242;lo_offset=246;original_target=536921999;symbol='__tsl9_settings_c690';addend=255;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false},@{offset=280;lo_offset=284;original_target=536921096;symbol='__tsl9_settings_c408';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=290;lo_offset=294;original_target=536921228;symbol='__tsl9_settings_c408';addend=132;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false})})
$settingsLoadBodies=@();$settingsLoadAllPassed=$true
foreach($expected in $settingsLoadSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$settingsLoadAllPassed=$false}
 $settingsLoadBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $settingsLoadAllPassed

$canFilterSpecs=@(@{name='tsl9_can_filter_fill_12780';start=75648;bytes=160;calls=@(@{offset=136;width=4;target=100598;name='tsl9_can_filter_regs_188f6';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_1290a';start=76042;bytes=18;calls=@(@{offset=8;width=4;target=75648;name='tsl9_can_filter_fill_12780';rd=0;defined=$true},@{offset=14;width=4;target=92728;name='tsl9_spi_filters_16a38';rd=0;defined=$true});pairs=@()},@{name='tsl9_spi_select_165cc';start=91596;bytes=62;calls=@();pairs=@()},@{name='tsl9_spi_filters_16a38';start=92728;bytes=232;calls=@(@{offset=84;width=4;target=91984;name='tsl9_internal_spi_wait_16750';rd=1;defined=$true},@{offset=98;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=118;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=186;width=4;target=91730;name='tsl9_internal_spi_write_16652';rd=1;defined=$true},@{offset=198;width=4;target=91984;name='tsl9_internal_spi_wait_16750';rd=1;defined=$true},@{offset=206;width=4;target=91596;name='tsl9_spi_select_165cc';rd=1;defined=$true});pairs=@()},@{name='tsl9_can_filter_regs_188f6';start=100598;bytes=258;calls=@();pairs=@()})
$canFilterBodies=@();$canFilterAllPassed=$true
foreach($expected in $canFilterSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$canFilterAllPassed=$false}
 $canFilterBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $canFilterAllPassed

$rfTimerSpecs=@(@{name='tsl9_rf_flag_81aa';start=33194;bytes=6;calls=@();pairs=@()},@{name='tsl9_rf_enabled_843a';start=33850;bytes=6;calls=@();pairs=@()},@{name='tsl9_timer_start_9388';start=37768;bytes=68;calls=@();pairs=@(@{offset=10;lo_offset=14;original_target=536919744;symbol='__tsl9_timer_state';addend=4;lo_type=24;defined=$false;role='data';low_opcode='lbu';explicit_same_function_relocation=$false},@{offset=22;lo_offset=26;original_target=536919746;symbol='__tsl9_timer_state';addend=6;lo_type=25;defined=$false;role='data';low_opcode='sb';explicit_same_function_relocation=$false},@{offset=30;lo_offset=34;original_target=536919745;symbol='__tsl9_timer_state';addend=5;lo_type=25;defined=$false;role='data';low_opcode='sb';explicit_same_function_relocation=$false},@{offset=38;lo_offset=42;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=25;defined=$false;role='data';low_opcode='sw';explicit_same_function_relocation=$false})},@{name='tsl9_timer_prepare_93ee';start=37870;bytes=68;calls=@(@{offset=44;width=2;target=37836;name='tsl9_internal_timer_stop_93cc';rd=1;defined=$true});pairs=@(@{offset=2;lo_offset=6;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false},@{offset=28;lo_offset=32;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25;defined=$false;role='data';low_opcode='sw';explicit_same_function_relocation=$false},@{offset=36;lo_offset=40;original_target=536919752;symbol='__tsl9_timer_state';addend=12;lo_type=25;defined=$false;role='data';low_opcode='sw';explicit_same_function_relocation=$false})},@{name='tsl9_runtime_unported_9432';start=37938;bytes=154;calls=@(@{offset=28;width=2;target=37870;name='tsl9_timer_prepare_93ee';rd=1;defined=$true},@{offset=82;width=2;target=37768;name='tsl9_timer_start_9388';rd=0;defined=$true},@{offset=108;width=2;target=37870;name='tsl9_timer_prepare_93ee';rd=1;defined=$true});pairs=@(@{offset=30;lo_offset=34;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25;defined=$false;role='data';low_opcode='sw';explicit_same_function_relocation=$false},@{offset=110;lo_offset=114;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25;defined=$false;role='data';low_opcode='sw';explicit_same_function_relocation=$false})},@{name='tsl9_timer_mode_9770';start=38768;bytes=12;calls=@(@{offset=10;width=2;target=37938;name='tsl9_runtime_unported_9432';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_9936';start=39222;bytes=144;calls=@(@{offset=50;width=2;target=39426;name='tsl9_internal_gpio_setup_9a02';rd=1;defined=$true},@{offset=142;width=2;target=37836;name='tsl9_internal_timer_stop_93cc';rd=0;defined=$true});pairs=@(@{offset=14;lo_offset=18;original_target=536919740;symbol='__tsl9_timer_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_rf_flag_9edc';start=40668;bytes=6;calls=@();pairs=@()},@{name='tsl9_rf_cancel_1049a';start=66714;bytes=20;calls=@(@{offset=16;width=4;target=37006;name='tsl9_internal_scheduler_cancel_908e';rd=0;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536919988;symbol='__tsl9_state_bfb4';addend=0;lo_type=25;defined=$false;role='data';low_opcode='sb';explicit_same_function_relocation=$false},@{offset=8;lo_offset=12;original_target=66714;symbol='tsl9_rf_cancel_1049a';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi';explicit_same_function_relocation=$true})},@{name='tsl9_rf_schedule_16f4a';start=94026;bytes=218;calls=@(@{offset=8;width=4;target=33850;name='tsl9_rf_enabled_843a';rd=1;defined=$true},@{offset=142;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=158;width=4;target=40668;name='tsl9_rf_flag_9edc';rd=1;defined=$true});pairs=@()},@{name='tsl9_rf_control_17048';start=94280;bytes=154;calls=@(@{offset=18;width=4;target=94026;name='tsl9_rf_schedule_16f4a';rd=1;defined=$true},@{offset=26;width=4;target=38768;name='tsl9_timer_mode_9770';rd=1;defined=$true},@{offset=82;width=4;target=33194;name='tsl9_rf_flag_81aa';rd=1;defined=$true},@{offset=136;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true},@{offset=150;width=4;target=66714;name='tsl9_rf_cancel_1049a';rd=0;defined=$true});pairs=@(@{offset=128;lo_offset=132;original_target=80732;symbol='tsl9_runtime_unported_13b5c';addend=0;lo_type=24;defined=$true;role='callback-address';low_opcode='addi';explicit_same_function_relocation=$false})},@{name='tsl9_runtime_unported_17176';start=94582;bytes=76;calls=@(@{offset=64;width=4;target=94280;name='tsl9_rf_control_17048';rd=0;defined=$true});pairs=@(@{offset=26;lo_offset=30;original_target=94434;symbol='tsl9_runtime_unported_170e2';addend=0;lo_type=24;defined=$true;role='callback-address';low_opcode='addi';explicit_same_function_relocation=$false})})
$rfTimerBodies=@();$rfTimerAllPassed=$true
foreach($expected in $rfTimerSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$rfTimerAllPassed=$false}
 $rfTimerBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $rfTimerAllPassed

$halInitSpecs=@(@{name='tsl9_runtime_unported_19736';start=104246;bytes=308;calls=@(@{offset=210;width=4;target=101546;name='tsl9_runtime_unported_18caa';rd=1;defined=$true},@{offset=278;width=4;target=101978;name='tsl9_hal_ahb_gate_18e5a';rd=1;defined=$true});pairs=@(@{offset=26;lo_offset=30;original_target=108448;symbol='__tsl9_ble_lib_version_1a7a0';addend=0;lo_type=24;defined=$false;role='opaque-data-address';low_opcode='addi'},@{offset=88;lo_offset=92;original_target=536887692;symbol='__tsl9_ble_heap_2000418c';addend=0;lo_type=24;defined=$false;role='numeric-memory-address';low_opcode='addi'},@{offset=148;lo_offset=152;original_target=103662;symbol='tsl9_runtime_unported_194ee';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'},@{offset=158;lo_offset=162;original_target=103698;symbol='tsl9_runtime_unported_19512';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'},@{offset=176;lo_offset=180;original_target=103748;symbol='tsl9_runtime_unported_19544';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'},@{offset=194;lo_offset=198;original_target=103692;symbol='tsl9_internal_rtc_select_1950c';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'})},@{name='tsl9_hal_ahb_gate_18e5a';start=101978;bytes=30;calls=@();pairs=@()})
$halInitBodies=@();$halInitAllPassed=$true
foreach($expected in $halInitSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$halInitAllPassed=$false}
 $halInitBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $halInitAllPassed

$halCallbackSpecs=@(@{name='tsl9_runtime_unported_194ee';start=103662;bytes=30;calls=@();pairs=@()},@{name='tsl9_runtime_unported_19512';start=103698;bytes=50;calls=@(@{offset=10;width=4;target=101356;name='tsl9_internal_flash_unlock_18bec';rd=1;defined=$true},@{offset=16;width=4;target=101400;name='tsl9_internal_flash_erase_18c18';rd=1;defined=$true},@{offset=26;width=4;target=101446;name='tsl9_internal_flash_program_18c46';rd=1;defined=$true},@{offset=30;width=4;target=101386;name='tsl9_internal_flash_lock_18c0a';rd=1;defined=$true},@{offset=36;width=4;target=103608;name='tsl9_hal_delay_ticks_194b8';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_19544';start=103748;bytes=364;calls=@(@{offset=36;width=4;target=34072;name='tsl9_internal_memset_8518';rd=1;defined=$true},@{offset=126;width=4;target=102008;name='tsl9_internal_rcc_apb2_18e78';rd=1;defined=$true},@{offset=132;width=4;target=101856;name='tsl9_hal_adc_clock_18de0';rd=1;defined=$true},@{offset=138;width=4;target=99894;name='tsl9_hal_adc_reset_18636';rd=1;defined=$true},@{offset=166;width=4;target=99970;name='tsl9_hal_adc_configure_18682';rd=1;defined=$true},@{offset=174;width=4;target=100058;name='tsl9_hal_adc_enable_186da';rd=1;defined=$true},@{offset=182;width=4;target=100332;name='tsl9_hal_adc_buffer_187ec';rd=1;defined=$true},@{offset=188;width=4;target=100290;name='tsl9_hal_adc_temperature_187c2';rd=1;defined=$true},@{offset=200;width=4;target=100098;name='tsl9_hal_adc_channel_18702';rd=1;defined=$true},@{offset=208;width=4;target=100074;name='tsl9_hal_adc_start_186ea';rd=1;defined=$true},@{offset=218;width=4;target=100322;name='tsl9_hal_adc_flag_187e2';rd=1;defined=$true},@{offset=236;width=4;target=100282;name='tsl9_hal_adc_data_187ba';rd=1;defined=$true},@{offset=246;width=4;target=99894;name='tsl9_hal_adc_reset_18636';rd=1;defined=$true});pairs=@()},@{name='tsl9_hal_delay_ticks_194b8';start=103608;bytes=54;calls=@();pairs=@()},@{name='tsl9_hal_adc_reset_18636';start=99894;bytes=76;calls=@(@{offset=22;width=4;target=102068;name='tsl9_internal_rcc_apb2_reset_18eb4';rd=1;defined=$true},@{offset=36;width=4;target=102068;name='tsl9_internal_rcc_apb2_reset_18eb4';rd=0;defined=$true},@{offset=58;width=4;target=102068;name='tsl9_internal_rcc_apb2_reset_18eb4';rd=1;defined=$true});pairs=@()},@{name='tsl9_hal_adc_configure_18682';start=99970;bytes=88;calls=@();pairs=@()},@{name='tsl9_hal_adc_enable_186da';start=100058;bytes=16;calls=@();pairs=@()},@{name='tsl9_hal_adc_start_186ea';start=100074;bytes=24;calls=@();pairs=@()},@{name='tsl9_hal_adc_channel_18702';start=100098;bytes=184;calls=@();pairs=@()},@{name='tsl9_hal_adc_data_187ba';start=100282;bytes=8;calls=@();pairs=@()},@{name='tsl9_hal_adc_temperature_187c2';start=100290;bytes=32;calls=@();pairs=@()},@{name='tsl9_hal_adc_flag_187e2';start=100322;bytes=10;calls=@();pairs=@()},@{name='tsl9_hal_adc_buffer_187ec';start=100332;bytes=24;calls=@();pairs=@()},@{name='tsl9_hal_adc_clock_18de0';start=101856;bytes=18;calls=@();pairs=@()})
$halCallbackBodies=@();$halCallbackAllPassed=$true
foreach($expected in $halCallbackSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$halCallbackAllPassed=$false}
 $halCallbackBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $halCallbackAllPassed

$bleEventSpecs=@(@{name='tsl9_runtime_unported_11844';start=71748;bytes=2884;calls=@(@{offset=418;width=4;target=70098;name='tsl9_internal_service_events_dispatch_111d2';rd=1;defined=$true},@{offset=478;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=1;defined=$true},@{offset=492;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=1;defined=$true},@{offset=516;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=1;defined=$true},@{offset=542;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=1;defined=$true},@{offset=564;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=1;defined=$true},@{offset=2018;width=4;target=70098;name='tsl9_internal_service_events_dispatch_111d2';rd=1;defined=$true},@{offset=2250;width=4;target=68910;name='tsl9_runtime_unported_10d2e';rd=1;defined=$true},@{offset=2416;width=4;target=68572;name='tsl9_runtime_unported_10bdc';rd=1;defined=$true},@{offset=2422;width=4;target=68862;name='tsl9_runtime_unported_10cfe';rd=1;defined=$true},@{offset=2442;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true},@{offset=2454;width=4;target=68680;name='tsl9_internal_service_events_scan_10c48';rd=1;defined=$true},@{offset=2530;width=4;target=33670;name='tsl9_runtime_unported_8386';rd=1;defined=$true},@{offset=2772;width=4;target=68910;name='tsl9_runtime_unported_10d2e';rd=1;defined=$true},@{offset=2806;width=4;target=68910;name='tsl9_runtime_unported_10d2e';rd=1;defined=$true});pairs=@(@{offset=68;lo_offset=72;original_target=536920042;symbol='__tsl9_ble_connections_36';addend=2;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lhu'},@{offset=76;lo_offset=80;original_target=536920040;symbol='__tsl9_ble_connections_36';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=88;lo_offset=92;original_target=536920054;symbol='__tsl9_ble_connections_36';addend=14;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lhu'},@{offset=100;lo_offset=104;original_target=536920066;symbol='__tsl9_ble_connections_36';addend=26;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lhu'},@{offset=178;lo_offset=182;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=214;lo_offset=218;original_target=107080;symbol='__tsl9_ble_event_ro_1a248';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=236;lo_offset=240;original_target=107088;symbol='__tsl9_ble_event_ro_1a250';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=374;lo_offset=378;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=384;lo_offset=388;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=392;lo_offset=396;original_target=536920008;symbol='__tsl9_ble_service_state_12';addend=4;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sw'},@{offset=400;lo_offset=404;original_target=536920012;symbol='__tsl9_ble_service_state_12';addend=8;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sh'},@{offset=410;lo_offset=414;original_target=536920014;symbol='__tsl9_ble_service_state_12';addend=10;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=434;lo_offset=438;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=580;lo_offset=584;original_target=107108;symbol='__tsl9_ble_event_ro_1a264';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=674;lo_offset=678;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=682;lo_offset=686;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=696;lo_offset=700;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=704;lo_offset=708;original_target=536920008;symbol='__tsl9_ble_service_state_12';addend=4;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sw'},@{offset=712;lo_offset=716;original_target=536920012;symbol='__tsl9_ble_service_state_12';addend=8;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sh'},@{offset=720;lo_offset=724;original_target=536920014;symbol='__tsl9_ble_service_state_12';addend=10;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=740;lo_offset=744;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=762;lo_offset=766;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=782;lo_offset=786;original_target=107116;symbol='__tsl9_ble_event_ro_1a26c';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=876;lo_offset=880;original_target=107128;symbol='__tsl9_ble_event_ro_1a278';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=896;lo_offset=900;original_target=107136;symbol='__tsl9_ble_event_ro_1a280';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=916;lo_offset=920;original_target=107144;symbol='__tsl9_ble_event_ro_1a288';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=940;lo_offset=944;original_target=107160;symbol='__tsl9_ble_event_ro_1a298';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1322;lo_offset=1326;original_target=107168;symbol='__tsl9_ble_event_ro_1a2a0';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1566;lo_offset=1570;original_target=107180;symbol='__tsl9_ble_event_ro_1a2ac';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1652;lo_offset=1656;original_target=107216;symbol='__tsl9_ble_event_ro_1a2d0';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1776;lo_offset=1780;original_target=107188;symbol='__tsl9_ble_event_ro_1a2b4';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1882;lo_offset=1886;original_target=107200;symbol='__tsl9_ble_event_ro_1a2c0';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=1902;lo_offset=1906;original_target=107204;symbol='__tsl9_ble_event_ro_1a2c4';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=2010;lo_offset=2014;original_target=536920014;symbol='__tsl9_ble_service_state_12';addend=10;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=2030;lo_offset=2034;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=2080;lo_offset=2084;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=2338;lo_offset=2342;original_target=536920029;symbol='__tsl9_ble_service_state_24';addend=13;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=2356;lo_offset=2360;original_target=536920031;symbol='__tsl9_ble_service_state_24';addend=15;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=2364;lo_offset=2368;original_target=536920030;symbol='__tsl9_ble_service_state_24';addend=14;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'},@{offset=2404;lo_offset=2408;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='addi'},@{offset=2434;lo_offset=2438;original_target=38118;symbol='tsl9_event_reference_94e6';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'},@{offset=2446;lo_offset=2450;original_target=536920028;symbol='__tsl9_ble_service_state_24';addend=12;lo_type=25;defined=$false;role='known-numeric-RAM-reference';low_opcode='sb'},@{offset=2480;lo_offset=2484;original_target=107276;symbol='__tsl9_ble_event_ro_1a30c';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=2488;lo_offset=2492;original_target=107264;symbol='__tsl9_ble_event_ro_1a300';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=2548;lo_offset=2552;original_target=107072;symbol='__tsl9_ble_event_ro_1a240';addend=0;lo_type=24;defined=$false;role='opaque-flash-address';low_opcode='addi'},@{offset=2740;lo_offset=2744;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='known-numeric-RAM-reference';low_opcode='lbu'})})
$bleEventBodies=@();$bleEventAllPassed=$true
foreach($expected in $bleEventSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$bleEventAllPassed=$false}
 $bleEventBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $bleEventAllPassed

$queueCallbackSpecs=@(@{name='tsl9_runtime_unported_13156';start=78166;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=25;defined=$false;role='data-address';low_opcode='sb'})},@{name='tsl9_ble_queue_copy_13960';start=80224;bytes=90;calls=@(@{offset=52;width=4;target=36090;name='tsl9_internal_ble_frame_8cfa';rd=1;defined=$true});pairs=@()},@{name='tsl9_ble_queue_route_13cac';start=81068;bytes=28;calls=@(@{offset=20;width=4;target=36090;name='tsl9_internal_ble_frame_8cfa';rd=0;defined=$true},@{offset=24;width=4;target=80224;name='tsl9_ble_queue_copy_13960';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_13cc8';start=81096;bytes=130;calls=@(@{offset=88;width=4;target=81068;name='tsl9_ble_queue_route_13cac';rd=1;defined=$true});pairs=@(@{offset=24;lo_offset=28;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='addi'})})
$queueCallbackBodies=@();$queueCallbackAllPassed=$true
foreach($expected in $queueCallbackSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$queueCallbackAllPassed=$false}
 $queueCallbackBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $queueCallbackAllPassed

$serviceEventSpecs=@(@{name='tsl9_service_events_slot_10c16';start=68630;bytes=50;calls=@();pairs=@(@{offset=2;lo_offset=6;original_target=536920042;symbol='__tsl9_ble_connections_36';addend=2;lo_type=24;defined=$false;role='data-address';low_opcode='lhu'},@{offset=18;lo_offset=22;original_target=536920054;symbol='__tsl9_ble_connections_36';addend=14;lo_type=24;defined=$false;role='data-address';low_opcode='lhu'},@{offset=32;lo_offset=36;original_target=536920066;symbol='__tsl9_ble_connections_36';addend=26;lo_type=24;defined=$false;role='data-address';low_opcode='lhu'})},@{name='tsl9_service_events_scan_10c48';start=68680;bytes=182;calls=@(@{offset=60;width=4;target=68630;name='tsl9_service_events_slot_10c16';rd=1;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536920029;symbol='__tsl9_ble_service_state_24';addend=13;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=8;lo_offset=12;original_target=536920028;symbol='__tsl9_ble_service_state_24';addend=12;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'},@{offset=144;lo_offset=148;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'},@{offset=172;lo_offset=176;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'})},@{name='tsl9_service_events_dispatch_111d2';start=70098;bytes=236;calls=@(@{offset=104;width=4;target=86904;name='tsl9_runtime_unported_15378';rd=1;defined=$true},@{offset=170;width=4;target=68680;name='tsl9_service_events_scan_10c48';rd=1;defined=$true},@{offset=228;width=4;target=86904;name='tsl9_runtime_unported_15378';rd=1;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='addi'},@{offset=118;lo_offset=122;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'},@{offset=154;lo_offset=158;original_target=536920005;symbol='__tsl9_ble_service_state_12';addend=1;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=162;lo_offset=166;original_target=536920028;symbol='__tsl9_ble_service_state_24';addend=12;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=200;lo_offset=204;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'})},@{name='tsl9_runtime_unported_112be';start=70334;bytes=160;calls=@(@{offset=18;width=4;target=70098;name='tsl9_service_events_dispatch_111d2';rd=1;defined=$true},@{offset=52;width=4;target=70098;name='tsl9_service_events_dispatch_111d2';rd=1;defined=$true},@{offset=78;width=4;target=80624;name='tsl9_service_events_enqueue_13af0';rd=1;defined=$true},@{offset=106;width=4;target=80624;name='tsl9_service_events_enqueue_13af0';rd=1;defined=$true});pairs=@(@{offset=26;lo_offset=30;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=68;lo_offset=72;original_target=536920008;symbol='__tsl9_ble_service_state_12';addend=4;lo_type=24;defined=$false;role='data-address';low_opcode='addi'},@{offset=98;lo_offset=102;original_target=536920008;symbol='__tsl9_ble_service_state_12';addend=4;lo_type=24;defined=$false;role='data-address';low_opcode='addi'},@{offset=138;lo_offset=142;original_target=536920005;symbol='__tsl9_ble_service_state_12';addend=1;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=146;lo_offset=150;original_target=536920015;symbol='__tsl9_ble_service_state_12';addend=11;lo_type=25;defined=$false;role='data-address';low_opcode='sb'})},@{name='tsl9_service_events_pending_133fa';start=78842;bytes=122;calls=@(@{offset=108;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true});pairs=@(@{offset=2;lo_offset=6;original_target=536922002;symbol='__tsl9_config_records';addend=2;lo_type=24;defined=$false;role='data-address';low_opcode='lhu'},@{offset=12;lo_offset=16;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='addi'},@{offset=90;lo_offset=94;original_target=78166;symbol='tsl9_runtime_unported_13156';addend=0;lo_type=24;defined=$true;role='callback-address';low_opcode='addi'},@{offset=100;lo_offset=104;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=25;defined=$false;role='data-address';low_opcode='sb'})},@{name='tsl9_service_events_enqueue_13af0';start=80624;bytes=108;calls=@(@{offset=44;width=4;target=78842;name='tsl9_service_events_pending_133fa';rd=1;defined=$true},@{offset=68;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true});pairs=@(@{offset=60;lo_offset=64;original_target=81096;symbol='tsl9_runtime_unported_13cc8';addend=0;lo_type=24;defined=$true;role='callback-address';low_opcode='addi'})},@{name='tsl9_runtime_unported_196b0';start=104112;bytes=134;calls=@(@{offset=76;width=4;target=103692;name='tsl9_internal_rtc_select_1950c';rd=1;defined=$true});pairs=@()})
$serviceEventBodies=@();$serviceEventAllPassed=$true
foreach($expected in $serviceEventSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$serviceEventAllPassed=$false}
 $serviceEventBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $serviceEventAllPassed


$clockSymbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'sc_native_init'})
if($clockSymbols.Count -ne 1){throw 'Clock symbol absent/ambiguous'}
$clock=$clockSymbols[0];$clockSection=$nativeSections[$clock.index]
$clockBody=[byte[]]@();if($clock.size){$clockBody=[byte[]]$nativeBytes[($clockSection.offset+$clock.value)..($clockSection.offset+$clock.value+$clock.size-1)]}
$clockOracle=[byte[]]$irqBytes[(0x1849e-0x8000)..(0x18588-0x8000-1)]
function Hash-Clock64([byte[]]$b){[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($b)).ToLowerInvariant()}
$clockExact=$clock.size -eq 234 -and [Convert]::ToHexString($clockBody) -ceq [Convert]::ToHexString($clockOracle)
$nativePassed=$nativePassed -and $clockExact -and $clock.type -eq 2
$systemClockBodies=@([pscustomobject]@{name='sc_native_init';original_va=0x1849e;expected_bytes=234;actual_bytes=$clock.size;nonrelocated_bytes_identical=$clockExact;original_body_sha256=(Hash-Clock64 $clockOracle);compiled_body_sha256=(Hash-Clock64 $clockBody);original_instructions=93;calls=0;original_stack_frame=16})
$resetFidelitySpecs=@(@{name='tsl9_reset_entry';start=99326;bytes=138;instructions=37;pairs=@(@{offset=0;lo_offset=4;symbol='__tsl9_data_start';original_target=536887296;hi_type=23;lo_type=24;register='gp';destination='gp';defined=$false},@{offset=8;lo_offset=12;symbol='__tsl9_stack_top';original_target=536936448;hi_type=23;lo_type=24;register='sp';destination='sp';defined=$false},@{offset=16;lo_offset=20;symbol='__tsl9_data_load';original_target=108512;hi_type=23;lo_type=24;register='a0';destination='a0';defined=$false},@{offset=56;lo_offset=60;symbol='__tsl9_bss_end';original_target=536922448;hi_type=23;lo_type=24;register='a1';destination='a1';defined=$false},@{offset=102;lo_offset=106;symbol='__tsl9_vector_table';original_target=32824;hi_type=23;lo_type=24;register='t0';destination='t0';defined=$true},@{offset=122;lo_offset=126;symbol='__tsl9_runtime_entry';original_target=36838;hi_type=23;lo_type=24;register='t0';destination='t0';defined=$true});calls=@(@{offset=118;width=4;target=99486;name='sc_native_init';rd=1;defined=$true},@{offset=134;width=4;target=262144;name='__tsl9_rom_entry';rd=0;defined=$false})},@{name='tsl9_reset_mret_18488';start=99464;bytes=4;instructions=1;pairs=@();calls=@()})
function Hash-Reset65([byte[]]$b){[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($b)).ToLowerInvariant()}
function Jal-Reset65([uint32]$w){
 [long]$v=(($w-shr31)-band1)*1048576+(($w-shr21)-band1023)*2+(($w-shr20)-band1)*2048+(($w-shr12)-band255)*4096
 if($v-ge1048576){$v-=2097152};$v
}
$resetFidelityBodies=@();$resetFidelityAllPassed=$true
foreach($f in $resetFidelitySpecs){
 $matches=@($nativeSymbolLookup.Values|Where-Object {$_.name -ceq $f.name})
 if($matches.Count-ne1){throw 'Missing/ambiguous reset symbol'}
 $ss=$matches[0];$sec=$nativeSections[$ss.index];$actual=[byte[]]@()
 if($ss.size){$actual=[byte[]]$nativeBytes[($sec.offset+$ss.value)..($sec.offset+$ss.value+$ss.size-1)]}
 $oracle=[byte[]]$irqBytes[($f.start-0x8000)..($f.start-0x8000+$f.bytes-1)]
 $an=[byte[]]$actual.Clone();$on=[byte[]]$oracle.Clone();$pairs=@();$calls=@();$ok=$ss.type-eq2 -and $ss.size-eq$f.bytes
 foreach($p in $f.pairs){
  $verified=$false;$anchor=$null;$recovered=$null
  $hh=@($nativeRelocationRecords|Where-Object {$_.target_section-eq$ss.index -and $_.offset-eq($ss.value+$p.offset)})
  $ll=@($nativeRelocationRecords|Where-Object {$_.target_section-eq$ss.index -and $_.offset-eq($ss.value+$p.lo_offset)})
  if($actual.Length-ge($p.lo_offset+4) -and $oracle.Length-ge($p.lo_offset+4)){
   $oh=[BitConverter]::ToUInt32($oracle,$p.offset);$ol=[BitConverter]::ToUInt32($oracle,$p.lo_offset)
   $ah=[BitConverter]::ToUInt32($actual,$p.offset);$al=[BitConverter]::ToUInt32($actual,$p.lo_offset)
   [long]$reset65HighSigned=[BitConverter]::ToInt32([BitConverter]::GetBytes([uint32]($oh-band4294963200)),0)
   [long]$reset65LowSigned=[BitConverter]::ToInt32($oracle,$p.lo_offset)-shr20
   $recovered=([long]$f.start+$p.offset+$reset65HighSigned+$reset65LowSigned)-band4294967295
   if($hh.Count-eq1 -and $ll.Count-eq1){
    $h=$hh[0];$l=$ll[0]
    $anchor=$nativeSymbolLookup[$l.symbol_table.ToString()+':'+$l.symbol_index.ToString()]
    $verified=$h.type-eq23 -and $l.type-eq24 -and $h.symbol-ceq$p.symbol -and $h.addend-eq0 -and $l.addend-eq0 -and $h.defined-eq$p.defined -and $anchor.index-eq$ss.index -and $anchor.value-eq($ss.value+$p.offset) -and ($oh-band4095)-eq($ah-band4095) -and ($ol-band1048575)-eq($al-band1048575) -and ($ah-band4294963200)-eq0 -and ($al-band4293918720)-eq0 -and $recovered-eq$p.original_target
   }
   [BitConverter]::GetBytes([uint32]($oh-band4095)).CopyTo($on,$p.offset);[BitConverter]::GetBytes([uint32]($ah-band4095)).CopyTo($an,$p.offset)
   [BitConverter]::GetBytes([uint32]($ol-band1048575)).CopyTo($on,$p.lo_offset);[BitConverter]::GetBytes([uint32]($al-band1048575)).CopyTo($an,$p.lo_offset)
  }
  if(-not$verified){$ok=$false}
  $pairs+=@([pscustomobject]@{hi_offset=$p.offset;lo_offset=$p.lo_offset;symbol=$p.symbol;original_target=$p.original_target;recovered_original_target=$recovered;HI_records=$hh;LO_records=$ll;anchor=$anchor;opcode_registers_and_zero_placeholders_verified=$verified;verified=$verified})
 }
 foreach($j in $f.calls){
  $verified=$false;$recovered=$null
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section-eq$ss.index -and $_.offset-eq($ss.value+$j.offset)})
  if($actual.Length-ge($j.offset+4)){
   $ow=[BitConverter]::ToUInt32($oracle,$j.offset);$aw=[BitConverter]::ToUInt32($actual,$j.offset)
   $recovered=([long]$f.start+$j.offset+(Jal-Reset65 $ow))-band4294967295
   if($rr.Count-eq1){$r=$rr[0];$verified=$r.type-eq17 -and $r.symbol-ceq$j.name -and $r.addend-eq0 -and $r.defined-eq$j.defined -and ($ow-band4095)-eq($aw-band4095) -and ($ow-band4095)-eq(111+128*$j.rd) -and ($aw-band4294963200)-eq0 -and $recovered-eq$j.target}
   [BitConverter]::GetBytes([uint32]($ow-band4095)).CopyTo($on,$j.offset);[BitConverter]::GetBytes([uint32]($aw-band4095)).CopyTo($an,$j.offset)
  }
  if(-not$verified){$ok=$false}
  $calls+=@([pscustomobject]@{offset=$j.offset;bytes=4;rd=$j.rd;symbol=$j.name;original_target=$j.target;recovered_original_target=$recovered;records=$rr;verified=$verified})
 }
 $same=$actual.Length-eq$oracle.Length -and [Convert]::ToHexString($an)-ceq[Convert]::ToHexString($on)
 $ok=$ok -and $same;if(-not$ok){$resetFidelityAllPassed=$false}
 $resetFidelityBodies+=@([pscustomobject]@{name=$f.name;original_va=$f.start;expected_bytes=$f.bytes;actual_bytes=$ss.size;original_instructions=$f.instructions;nonrelocated_bytes_identical=$ok;original_normalized_sha256=(Hash-Reset65 $on);compiled_normalized_sha256=(Hash-Reset65 $an);symbolic_jumps=$calls;pc_relative_pairs=$pairs;representation_split_not_original_symbol_recovery=$true})
}
$nativePassed=$nativePassed -and $resetFidelityAllPassed
foreach($nativePath in $nativeBefore.Keys){if((Get-FileHash -LiteralPath $nativePath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $nativeBefore[$nativePath]){throw 'Native module input changed'}}
$servicesSpecs=@(@{name='tsl9_runtime_unported_12388';start=74632;bytes=328;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='data'},@{offset=36;lo_offset=40;original_target=536920040;symbol='__tsl9_ble_connections_36';addend=0;lo_type=24;defined=$false;role='data'},@{offset=64;lo_offset=68;original_target=71748;symbol='tsl9_runtime_unported_11844';addend=0;lo_type=24;defined=$true;role='function'},@{offset=266;lo_offset=270;original_target=536920004;symbol='__tsl9_ble_service_state_12';addend=0;lo_type=24;defined=$false;role='data'},@{offset=300;lo_offset=304;original_target=70334;symbol='tsl9_runtime_unported_112be';addend=0;lo_type=24;defined=$true;role='function'})},@{name='tsl9_runtime_unported_1986a';start=104554;bytes=64;calls=@(@{offset=34;width=2;target=104618;name='tsl9_rtc_startup_198aa';rd=1;defined=$true});pairs=@(@{offset=16;lo_offset=20;original_target=104112;symbol='tsl9_runtime_unported_196b0';addend=0;lo_type=24;defined=$true;role='function'})},@{name='tsl9_rtc_startup_198aa';start=104618;bytes=126;calls=@(@{offset=18;width=4;target=102038;name='tsl9_internal_rcc_apb1_18e96';rd=1;defined=$true},@{offset=24;width=4;target=101834;name='tsl9_rtc_startup_18dca';rd=1;defined=$true},@{offset=30;width=4;target=101914;name='tsl9_rtc_startup_18e1a';rd=1;defined=$true},@{offset=36;width=4;target=101874;name='tsl9_rtc_startup_18df2';rd=1;defined=$true},@{offset=44;width=4;target=101934;name='tsl9_rtc_startup_18e2e';rd=1;defined=$true},@{offset=50;width=4;target=101946;name='tsl9_rtc_startup_18e3a';rd=1;defined=$true},@{offset=54;width=4;target=102342;name='tsl9_internal_rtc_wait_18fc6';rd=1;defined=$true},@{offset=58;width=4;target=102342;name='tsl9_internal_rtc_wait_18fc6';rd=1;defined=$true},@{offset=64;width=4;target=102300;name='tsl9_rtc_startup_18f9c';rd=1;defined=$true},@{offset=68;width=4;target=102342;name='tsl9_internal_rtc_wait_18fc6';rd=1;defined=$true},@{offset=74;width=4;target=102260;name='tsl9_rtc_startup_18f74';rd=1;defined=$true},@{offset=78;width=4;target=102342;name='tsl9_internal_rtc_wait_18fc6';rd=1;defined=$true},@{offset=82;width=4;target=103692;name='tsl9_rtc_startup_1950c';rd=1;defined=$true});pairs=@(@{offset=100;lo_offset=104;original_target=102170;symbol='tsl9_rtc_startup_18f1a';addend=0;lo_type=24;defined=$true;role='function'})},@{name='tsl9_rtc_startup_18dca';start=101834;bytes=22;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18df2';start=101874;bytes=40;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18e1a';start=101914;bytes=20;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18e2e';start=101934;bytes=12;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18e3a';start=101946;bytes=32;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18f74';start=102260;bytes=40;calls=@(@{offset=6;width=4;target=102128;name='tsl9_rtc_startup_18ef0';rd=1;defined=$true},@{offset=36;width=4;target=102146;name='tsl9_rtc_startup_18f02';rd=0;defined=$true});pairs=@()},@{name='tsl9_rtc_startup_18f9c';start=102300;bytes=42;calls=@(@{offset=6;width=4;target=102128;name='tsl9_rtc_startup_18ef0';rd=1;defined=$true},@{offset=38;width=4;target=102146;name='tsl9_rtc_startup_18f02';rd=0;defined=$true});pairs=@()},@{name='tsl9_rtc_startup_1950c';start=103692;bytes=6;calls=@(@{offset=2;width=4;target=102382;name='tsl9_rtc_startup_18fee';rd=0;defined=$true});pairs=@()},@{name='tsl9_rtc_startup_18f1a';start=102170;bytes=90;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18ef0';start=102128;bytes=18;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18f02';start=102146;bytes=24;calls=@();pairs=@()},@{name='tsl9_rtc_startup_18fee';start=102382;bytes=1066;calls=@(@{offset=232;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true},@{offset=240;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true},@{offset=512;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true},@{offset=518;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true},@{offset=828;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true},@{offset=834;width=4;target=102170;name='tsl9_rtc_startup_18f1a';rd=1;defined=$true});pairs=@()})
$servicesBodies=@();$servicesAllPassed=$true
foreach($expected in $servicesSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$servicesAllPassed=$false}
 $servicesBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $servicesAllPassed


$rfSpecs=@(@{name='tsl9_rf_complete_171c2';start=94658;bytes=84;calls=@();pairs=@(@{offset=16;lo_offset=20;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=26;lo_offset=30;original_target=536922020;symbol='__tsl9_rf_state';addend=8;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=34;lo_offset=38;original_target=536922021;symbol='__tsl9_rf_state';addend=9;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=42;lo_offset=46;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=64;lo_offset=68;original_target=536922016;symbol='__tsl9_rf_state';addend=4;lo_type=25;defined=$false;role='data';low_opcode='sw'})},@{name='tsl9_rf_retry_17216';start=94742;bytes=52;calls=@(@{offset=26;width=4;target=94658;name='tsl9_rf_complete_171c2';rd=0;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536922020;symbol='__tsl9_rf_state';addend=8;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=14;lo_offset=18;original_target=536922020;symbol='__tsl9_rf_state';addend=8;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=42;lo_offset=46;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='lbu'})},@{name='tsl9_rf_task_1724a';start=94794;bytes=120;calls=@(@{offset=110;width=4;target=94658;name='tsl9_rf_complete_171c2';rd=1;defined=$true});pairs=@(@{offset=76;lo_offset=80;original_target=536922021;symbol='__tsl9_rf_state';addend=9;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=84;lo_offset=88;original_target=536922022;symbol='__tsl9_rf_state';addend=10;lo_type=24;defined=$false;role='data';low_opcode='addi'})},@{name='tsl9_rf_status_172c2';start=94914;bytes=76;calls=@(@{offset=22;width=4;target=94742;name='tsl9_rf_retry_17216';rd=0;defined=$true},@{offset=70;width=4;target=94658;name='tsl9_rf_complete_171c2';rd=0;defined=$true});pairs=@(@{offset=40;lo_offset=44;original_target=536922022;symbol='__tsl9_rf_state';addend=10;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=56;lo_offset=60;original_target=536922023;symbol='__tsl9_rf_state';addend=11;lo_type=24;defined=$false;role='data';low_opcode='lbu'})},@{name='tsl9_runtime_unported_1730e';start=94990;bytes=174;calls=@();pairs=@(@{offset=2;lo_offset=6;original_target=536922021;symbol='__tsl9_rf_state';addend=9;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=42;lo_offset=46;original_target=536922022;symbol='__tsl9_rf_state';addend=10;lo_type=25;defined=$false;role='data';low_opcode='sh'},@{offset=50;lo_offset=54;original_target=536922024;symbol='__tsl9_rf_state';addend=12;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=70;lo_offset=74;original_target=536922020;symbol='__tsl9_rf_state';addend=8;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=84;lo_offset=88;original_target=536922021;symbol='__tsl9_rf_state';addend=9;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=96;lo_offset=100;original_target=536922016;symbol='__tsl9_rf_state';addend=4;lo_type=25;defined=$false;role='data';low_opcode='sw'},@{offset=108;lo_offset=112;original_target=536922025;symbol='__tsl9_rf_state';addend=13;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=134;lo_offset=138;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=148;lo_offset=152;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='lbu'})},@{name='tsl9_runtime_unported_173bc';start=95164;bytes=126;calls=@();pairs=@(@{offset=12;lo_offset=16;original_target=536922012;symbol='__tsl9_rf_state';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=36;lo_offset=40;original_target=94794;symbol='tsl9_rf_task_1724a';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'},@{offset=92;lo_offset=96;original_target=94914;symbol='tsl9_rf_status_172c2';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})})
$rfBodies=@();$rfAllPassed=$true
foreach($expected in $rfSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$rfAllPassed=$false}
 $rfBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $rfAllPassed


$queueSpecs=@(@{name='tsl9_scheduler_cancel_908e';start=37006;bytes=116;calls=@();pairs=@(@{offset=2;lo_offset=6;original_target=536919560;symbol='__tsl9_scheduler_slots';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'})},@{name='tsl9_rf_queue_complete_1743a';start=95290;bytes=58;calls=@(@{offset=40;width=4;target=37006;name='tsl9_scheduler_cancel_908e';rd=1;defined=$true});pairs=@(@{offset=32;lo_offset=36;original_target=95348;symbol='tsl9_rf_queue_handshake_17474';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})},@{name='tsl9_rf_queue_handshake_17474';start=95348;bytes=88;calls=@(@{offset=36;width=4;target=94990;name='tsl9_runtime_unported_1730e';rd=1;defined=$true},@{offset=78;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true});pairs=@(@{offset=16;lo_offset=20;original_target=95290;symbol='tsl9_rf_queue_complete_1743a';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'},@{offset=70;lo_offset=74;original_target=95348;symbol='tsl9_rf_queue_handshake_17474';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})},@{name='tsl9_rf_queue_task_174cc';start=95436;bytes=388;calls=@(@{offset=72;width=4;target=94990;name='tsl9_runtime_unported_1730e';rd=1;defined=$true},@{offset=236;width=4;target=50706;name='tsl9_runtime_unported_c612';rd=1;defined=$true});pairs=@(@{offset=20;lo_offset=24;original_target=536922282;symbol='__tsl9_rf_queue';addend=2;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=28;lo_offset=32;original_target=536922280;symbol='__tsl9_rf_queue';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=52;lo_offset=56;original_target=95290;symbol='tsl9_rf_queue_complete_1743a';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'},@{offset=86;lo_offset=90;original_target=536922280;symbol='__tsl9_rf_queue';addend=0;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=100;lo_offset=104;original_target=536922282;symbol='__tsl9_rf_queue';addend=2;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=322;lo_offset=326;original_target=108396;symbol='__tsl9_rf_queue_lookup';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'})},@{name='tsl9_runtime_unported_17650';start=95824;bytes=124;calls=@(@{offset=110;width=4;target=95290;name='tsl9_rf_queue_complete_1743a';rd=0;defined=$true});pairs=@(@{offset=6;lo_offset=10;original_target=536922282;symbol='__tsl9_rf_queue';addend=2;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=16;lo_offset=20;original_target=536922282;symbol='__tsl9_rf_queue';addend=2;lo_type=24;defined=$false;role='data';low_opcode='lbu'},@{offset=30;lo_offset=34;original_target=536922280;symbol='__tsl9_rf_queue';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=74;lo_offset=78;original_target=536922281;symbol='__tsl9_rf_queue';addend=1;lo_type=25;defined=$false;role='data';low_opcode='sb'},@{offset=88;lo_offset=92;original_target=536922282;symbol='__tsl9_rf_queue';addend=2;lo_type=25;defined=$false;role='data';low_opcode='sb'})},@{name='tsl9_rf_queue_empty_frame_176cc';start=95948;bytes=80;calls=@(@{offset=70;width=4;target=95824;name='tsl9_runtime_unported_17650';rd=1;defined=$true});pairs=@()},@{name='tsl9_rf_queue_frame_1771c';start=96028;bytes=66;calls=@(@{offset=60;width=4;target=95824;name='tsl9_runtime_unported_17650';rd=0;defined=$true});pairs=@()},@{name='tsl9_rf_queue_select_1775e';start=96094;bytes=114;calls=@(@{offset=80;width=4;target=95824;name='tsl9_runtime_unported_17650';rd=1;defined=$true});pairs=@()},@{name='tsl9_rf_queue_start_17966';start=96614;bytes=50;calls=@(@{offset=30;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true});pairs=@(@{offset=16;lo_offset=20;original_target=95348;symbol='tsl9_rf_queue_handshake_17474';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})},@{name='tsl9_rf_queue_enable_17998';start=96664;bytes=50;calls=@(@{offset=14;width=4;target=37006;name='tsl9_scheduler_cancel_908e';rd=1;defined=$true},@{offset=26;width=4;target=96094;name='tsl9_rf_queue_select_1775e';rd=0;defined=$true},@{offset=46;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=95948;symbol='tsl9_rf_queue_empty_frame_176cc';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'},@{offset=38;lo_offset=42;original_target=95948;symbol='tsl9_rf_queue_empty_frame_176cc';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})},@{name='tsl9_runtime_unported_179ca';start=96714;bytes=88;calls=@(@{offset=66;width=4;target=37006;name='tsl9_scheduler_cancel_908e';rd=1;defined=$true},@{offset=74;width=4;target=96094;name='tsl9_rf_queue_select_1775e';rd=1;defined=$true},@{offset=84;width=4;target=96614;name='tsl9_rf_queue_start_17966';rd=0;defined=$true});pairs=@(@{offset=30;lo_offset=34;original_target=536922280;symbol='__tsl9_rf_queue';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'},@{offset=44;lo_offset=48;original_target=95436;symbol='tsl9_rf_queue_task_174cc';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'},@{offset=58;lo_offset=62;original_target=95948;symbol='tsl9_rf_queue_empty_frame_176cc';addend=0;lo_type=24;defined=$true;role='function';low_opcode='addi'})})
$queueBodies=@();$queueAllPassed=$true
foreach($expected in $queueSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$queueAllPassed=$false}
 $queueBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $queueAllPassed

$txSpecs=@(@{name='tsl9_runtime_unported_8202';start=33282;bytes=18;calls=@();pairs=@()},@{name='tsl9_tx_gate_8214';start=33300;bytes=42;calls=@();pairs=@()},@{name='tsl9_tx_memset_8518';start=34072;bytes=168;calls=@();pairs=@()},@{name='tsl9_tx_apply_c544';start=50500;bytes=206;calls=@(@{offset=168;width=4;target=75876;name='tsl9_runtime_unported_12864';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_c612';start=50706;bytes=34;calls=@(@{offset=32;width=2;target=50500;name='tsl9_tx_apply_c544';rd=0;defined=$true});pairs=@(@{offset=22;lo_offset=26;original_target=536920716;symbol='__tsl9_can_status_record';addend=0;lo_type=24;defined=$false;role='data';low_opcode='addi'})},@{name='tsl9_tx_clear_c634';start=50740;bytes=18;calls=@();pairs=@()},@{name='tsl9_runtime_unported_12864';start=75876;bytes=86;calls=@(@{offset=10;width=4;target=33300;name='tsl9_tx_gate_8214';rd=1;defined=$true},@{offset=66;width=4;target=100856;name='tsl9_can_mailbox_189f8';rd=1;defined=$true},@{offset=80;width=4;target=92400;name='tsl9_spi_transmit_168f0';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_byte_1660a';start=91658;bytes=72;calls=@();pairs=@()},@{name='tsl9_spi_write_16652';start=91730;bytes=96;calls=@(@{offset=46;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=56;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=90;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_modify_166b2';start=91826;bytes=86;calls=@(@{offset=42;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=50;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=58;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=66;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_read_16708';start=91912;bytes=72;calls=@(@{offset=38;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=46;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=52;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_wait_16750';start=91984;bytes=84;calls=@(@{offset=24;width=4;target=91826;name='tsl9_spi_modify_166b2';rd=1;defined=$true},@{offset=28;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=36;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=68;width=4;target=91912;name='tsl9_spi_read_16708';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_write_reg_167a4';start=92068;bytes=76;calls=@(@{offset=40;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=48;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=56;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true});pairs=@()},@{name='tsl9_spi_capture_167f0';start=92144;bytes=142;calls=@(@{offset=34;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=46;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=52;width=4;target=91658;name='tsl9_spi_byte_1660a';rd=1;defined=$true},@{offset=126;width=4;target=76248;name='tsl9_internal_can_enqueue_129d8';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_1687e';start=92286;bytes=70;calls=@(@{offset=14;width=4;target=91912;name='tsl9_spi_read_16708';rd=1;defined=$true},@{offset=32;width=4;target=92144;name='tsl9_spi_capture_167f0';rd=1;defined=$true},@{offset=46;width=4;target=92144;name='tsl9_spi_capture_167f0';rd=1;defined=$true},@{offset=66;width=4;target=92068;name='tsl9_spi_write_reg_167a4';rd=0;defined=$true});pairs=@()},@{name='tsl9_spi_transmit_168f0';start=92400;bytes=246;calls=@(@{offset=82;width=4;target=34072;name='tsl9_tx_memset_8518';rd=1;defined=$true},@{offset=144;width=4;target=91912;name='tsl9_spi_read_16708';rd=1;defined=$true},@{offset=176;width=4;target=91730;name='tsl9_spi_write_16652';rd=1;defined=$true},@{offset=190;width=4;target=91826;name='tsl9_spi_modify_166b2';rd=1;defined=$true},@{offset=200;width=4;target=91912;name='tsl9_spi_read_16708';rd=1;defined=$true});pairs=@()},@{name='tsl9_can_mailbox_189f8';start=100856;bytes=212;calls=@();pairs=@()})
$txBodies=@();$txAllPassed=$true
foreach($expected in $txSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$txAllPassed=$false}
 $txBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $txAllPassed

$dispatchSpecs=@(@{name='tsl9_dispatch_mode_8294';start=33428;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919985;symbol='__tsl9_state_bfb4';addend=-3;lo_type=24;defined=$false;role='data';low_opcode='lbu'})},@{name='tsl9_runtime_unported_14af8';start=84728;bytes=1878;calls=@(@{offset=8;width=4;target=33428;name='tsl9_dispatch_mode_8294';rd=1;defined=$true},@{offset=44;width=4;target=68060;name='tsl9_runtime_unported_109dc';rd=0;defined=$false},@{offset=156;width=4;target=52724;name='tsl9_runtime_unported_cdf4';rd=0;defined=$false},@{offset=190;width=4;target=52510;name='tsl9_runtime_unported_cd1e';rd=1;defined=$false},@{offset=202;width=4;target=52538;name='tsl9_runtime_unported_cd3a';rd=0;defined=$false},@{offset=238;width=4;target=45300;name='tsl9_runtime_unported_b0f4';rd=0;defined=$false},@{offset=292;width=4;target=65458;name='tsl9_runtime_unported_ffb2';rd=0;defined=$false},@{offset=370;width=4;target=55550;name='tsl9_runtime_unported_d8fe';rd=0;defined=$false},@{offset=406;width=4;target=53160;name='tsl9_runtime_unported_cfa8';rd=0;defined=$false},@{offset=470;width=4;target=61322;name='tsl9_runtime_unported_ef8a';rd=0;defined=$false},@{offset=556;width=4;target=65270;name='tsl9_runtime_unported_fef6';rd=0;defined=$false},@{offset=586;width=4;target=49934;name='tsl9_runtime_unported_c30e';rd=1;defined=$false},@{offset=598;width=4;target=50346;name='tsl9_runtime_unported_c4aa';rd=0;defined=$false},@{offset=650;width=4;target=65416;name='tsl9_runtime_unported_ff88';rd=0;defined=$false},@{offset=684;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=696;width=4;target=42494;name='tsl9_runtime_unported_a5fe';rd=0;defined=$false},@{offset=744;width=4;target=53264;name='tsl9_runtime_unported_d010';rd=0;defined=$false},@{offset=774;width=4;target=65036;name='tsl9_runtime_unported_fe0c';rd=1;defined=$false},@{offset=786;width=4;target=65112;name='tsl9_runtime_unported_fe58';rd=0;defined=$false},@{offset=798;width=4;target=53474;name='tsl9_runtime_unported_d0e2';rd=0;defined=$false},@{offset=808;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=820;width=4;target=56700;name='tsl9_runtime_unported_dd7c';rd=0;defined=$false},@{offset=832;width=4;target=55634;name='tsl9_runtime_unported_d952';rd=0;defined=$false},@{offset=844;width=4;target=66238;name='tsl9_runtime_unported_102be';rd=0;defined=$false},@{offset=860;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=0;defined=$true},@{offset=872;width=4;target=55894;name='tsl9_runtime_unported_da56';rd=0;defined=$false},@{offset=884;width=4;target=45446;name='tsl9_runtime_unported_b186';rd=0;defined=$false},@{offset=896;width=4;target=43714;name='tsl9_runtime_unported_aac2';rd=0;defined=$false},@{offset=902;width=4;target=51006;name='tsl9_runtime_unported_c73e';rd=1;defined=$false},@{offset=914;width=4;target=51136;name='tsl9_runtime_unported_c7c0';rd=0;defined=$false},@{offset=926;width=4;target=65850;name='tsl9_runtime_unported_1013a';rd=0;defined=$false},@{offset=938;width=4;target=53090;name='tsl9_runtime_unported_cf62';rd=0;defined=$false},@{offset=950;width=4;target=53654;name='tsl9_runtime_unported_d196';rd=0;defined=$false},@{offset=960;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=966;width=4;target=61438;name='tsl9_runtime_unported_effe';rd=1;defined=$false},@{offset=980;width=4;target=61558;name='tsl9_runtime_unported_f076';rd=0;defined=$true},@{offset=992;width=4;target=44998;name='tsl9_runtime_unported_afc6';rd=0;defined=$false},@{offset=1010;width=4;target=44902;name='tsl9_runtime_unported_af66';rd=0;defined=$false},@{offset=1026;width=4;target=45648;name='tsl9_runtime_unported_b250';rd=0;defined=$false},@{offset=1038;width=4;target=53936;name='tsl9_runtime_unported_d2b0';rd=0;defined=$false},@{offset=1050;width=4;target=45416;name='tsl9_runtime_unported_b168';rd=0;defined=$false},@{offset=1072;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=1084;width=4;target=53850;name='tsl9_runtime_unported_d25a';rd=0;defined=$false},@{offset=1096;width=4;target=53724;name='tsl9_runtime_unported_d1dc';rd=0;defined=$false},@{offset=1110;width=4;target=67256;name='tsl9_runtime_unported_106b8';rd=1;defined=$true},@{offset=1118;width=4;target=66916;name='tsl9_runtime_unported_10564';rd=1;defined=$true},@{offset=1130;width=4;target=63252;name='tsl9_runtime_unported_f714';rd=0;defined=$true},@{offset=1142;width=4;target=54052;name='tsl9_runtime_unported_d324';rd=0;defined=$false},@{offset=1160;width=4;target=54304;name='tsl9_runtime_unported_d420';rd=0;defined=$false},@{offset=1170;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=1176;width=4;target=63768;name='tsl9_runtime_unported_f918';rd=1;defined=$true},@{offset=1188;width=4;target=63794;name='tsl9_runtime_unported_f932';rd=0;defined=$true},@{offset=1208;width=4;target=46522;name='tsl9_runtime_unported_b5ba';rd=1;defined=$false},@{offset=1220;width=4;target=48154;name='tsl9_runtime_unported_bc1a';rd=0;defined=$false},@{offset=1230;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=1250;width=4;target=65352;name='tsl9_runtime_unported_ff48';rd=0;defined=$false},@{offset=1268;width=4;target=49776;name='tsl9_runtime_unported_c270';rd=0;defined=$false},@{offset=1278;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=1292;width=4;target=67256;name='tsl9_runtime_unported_106b8';rd=1;defined=$true},@{offset=1302;width=4;target=44310;name='tsl9_runtime_unported_ad16';rd=1;defined=$false},@{offset=1314;width=4;target=64088;name='tsl9_runtime_unported_fa58';rd=0;defined=$false},@{offset=1332;width=4;target=54566;name='tsl9_runtime_unported_d526';rd=0;defined=$false},@{offset=1360;width=4;target=80358;name='tsl9_runtime_unported_139e6';rd=0;defined=$false},@{offset=1406;width=4;target=99162;name='tsl9_runtime_unported_1835a';rd=0;defined=$false},@{offset=1416;width=4;target=33438;name='tsl9_runtime_unported_829e';rd=1;defined=$true},@{offset=1428;width=4;target=50500;name='tsl9_internal_tx_apply_c544';rd=0;defined=$true},@{offset=1434;width=4;target=40814;name='tsl9_runtime_unported_9f6e';rd=1;defined=$false},@{offset=1454;width=4;target=67256;name='tsl9_runtime_unported_106b8';rd=0;defined=$true},@{offset=1466;width=4;target=44402;name='tsl9_runtime_unported_ad72';rd=0;defined=$false},@{offset=1670;width=4;target=67412;name='tsl9_runtime_unported_10754';rd=0;defined=$false},@{offset=1702;width=4;target=67520;name='tsl9_runtime_unported_107c0';rd=0;defined=$false},@{offset=1742;width=4;target=67308;name='tsl9_runtime_unported_106ec';rd=0;defined=$false},@{offset=1754;width=4;target=67648;name='tsl9_runtime_unported_10840';rd=0;defined=$false},@{offset=1766;width=4;target=67708;name='tsl9_runtime_unported_1087c';rd=0;defined=$false},@{offset=1806;width=4;target=67906;name='tsl9_runtime_unported_10942';rd=0;defined=$false},@{offset=1818;width=4;target=67730;name='tsl9_runtime_unported_10892';rd=0;defined=$false},@{offset=1830;width=4;target=67974;name='tsl9_runtime_unported_10986';rd=0;defined=$false},@{offset=1862;width=4;target=67506;name='tsl9_runtime_unported_107b2';rd=0;defined=$true},@{offset=1874;width=4;target=67016;name='tsl9_runtime_unported_105c8';rd=0;defined=$true});pairs=@(@{offset=18;lo_offset=22;original_target=107324;symbol='tsl9_dispatch_mode_table_1a33c';addend=0;lo_type=24;defined=$true;role='readonly-table';low_opcode='addi'},@{offset=1102;lo_offset=1106;original_target=66844;symbol='tsl9_dispatch_reference_1051c';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'},@{offset=1284;lo_offset=1288;original_target=66844;symbol='tsl9_dispatch_reference_1051c';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'},@{offset=1444;lo_offset=1448;original_target=66844;symbol='tsl9_dispatch_reference_1051c';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'},@{offset=1542;lo_offset=1546;original_target=107352;symbol='tsl9_dispatch_bits_table_1a358';addend=0;lo_type=24;defined=$true;role='readonly-table';low_opcode='addi'})})
$dispatchBodies=@();$dispatchAllPassed=$true
foreach($expected in $dispatchSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$dispatchAllPassed=$false}
 $dispatchBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $dispatchAllPassed


$dispatchTableSpecs=@(@{base=107324;bytes=28;raw_hex='e0a7ffffeca7ffff26aeffff46aeffff66aeffffa6aeffffe6aeffff';entries=@(@{ordinal=0;offset=-22560;target=84764;case_offset=36},@{ordinal=1;offset=-22548;target=84776;case_offset=48},@{ordinal=2;offset=-20954;target=86370;case_offset=1642},@{ordinal=3;offset=-20922;target=86402;case_offset=1674},@{ordinal=4;offset=-20890;target=86434;case_offset=1706},@{ordinal=5;offset=-20826;target=86498;case_offset=1770},@{ordinal=6;offset=-20762;target=86562;case_offset=1834});name='tsl9_dispatch_mode_table_1a33c';root_start=84728},@{base=107352;bytes=32;raw_hex='bcadffffc4adffffc8adffffe4adffff04aeffff04aeffff04aeffff00aeffff';entries=@(@{ordinal=0;offset=-21060;target=86292;case_offset=1564},@{ordinal=1;offset=-21052;target=86300;case_offset=1572},@{ordinal=2;offset=-21048;target=86304;case_offset=1576},@{ordinal=3;offset=-21020;target=86332;case_offset=1604},@{ordinal=4;offset=-20988;target=86364;case_offset=1636},@{ordinal=5;offset=-20988;target=86364;case_offset=1636},@{ordinal=6;offset=-20988;target=86364;case_offset=1636},@{ordinal=7;offset=-20992;target=86360;case_offset=1632});name='tsl9_dispatch_bits_table_1a358';root_start=84728})
$dispatchTables=@();$dispatchAllTablesPassed=$true
foreach($t in $dispatchTableSpecs){
 $syms=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $t.name})
 if($syms.Count -ne 1){throw 'Missing unique dispatch table'}
 $ts=$syms[0];$sec=$nativeSections[$ts.index]
 if($ts.type -ne 1 -or ($sec.flags-band7) -ne 2 -or $ts.size -ne $t.bytes -or $ts.value+$ts.size -gt $sec.size){throw 'Invalid readonly dispatch object'}
 $rs=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_runtime_unported_14af8'})[0]
 $entries=@()
 foreach($e in $t.entries){
  $at=$ts.value+4*$e.ordinal
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $ts.index -and $_.offset -eq $at})
  $ar=@($rr|Where-Object {$_.type -eq 35});$sr=@($rr|Where-Object {$_.type -eq 39})
  $word=Read-Native32 ($sec.offset+$at);$effective=$null;$recovered=$null;$ok=$false;$a=$null;$b=$null
  if($rr.Count -eq 2 -and $ar.Count -eq 1 -and $sr.Count -eq 1){
   $a=$nativeSymbolLookup[$ar[0].symbol_table.ToString()+':'+$ar[0].symbol_index.ToString()]
   $b=$nativeSymbolLookup[$sr[0].symbol_table.ToString()+':'+$sr[0].symbol_index.ToString()]
   $effective=([long]$word+$a.value+$ar[0].addend-$rs.value-($b.value+$sr[0].addend-$ts.value))-band4294967295
   $recovered=([long]$t.root_start-$t.base+$effective)-band4294967295
   $oracle=[BitConverter]::ToUInt32($irqBytes,$t.base-0x8000+4*$e.ordinal)
   $ok=$a.index -eq $rs.index -and $b.index -eq $ts.index -and $effective -eq $e.case_offset -and $e.target -eq $t.root_start+$e.case_offset -and $recovered -eq $oracle
  }
  if(-not$ok){$dispatchAllTablesPassed=$false}
  $entries+=@([pscustomobject]@{ordinal=$e.ordinal;target=$e.target;case_offset=$e.case_offset;raw_word=$word;effective_case_offset=$effective;recovered_original_word=$recovered;relocations=$rr;add_symbol=$a;subtract_symbol=$b;verified=$ok})
 }
 $dispatchTables+=@([pscustomobject]@{name=$t.name;original_base=$t.base;bytes=$ts.size;section=$ts.index;value=$ts.value;type=$ts.type;entries=$entries})
}
$dispatchReadonly=@($nativeSections|Where-Object {($_.flags-band2) -and -not($_.flags-band4) -and $_.size})
$dispatchReadonlyBytes=($dispatchReadonly|Measure-Object -Property size -Sum).Sum
if($dispatchReadonlyBytes -ne 1441){throw 'Unexpected allocated non-executable data'}
$nativePassed=$nativePassed -and $dispatchAllTablesPassed



$controlSpecs=@(@{name='tsl9_control_limit_8282';start=33410;bytes=18;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919984;symbol='__tsl9_state_bfb4';addend=-4;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'})},@{name='tsl9_runtime_unported_829e';start=33438;bytes=42;calls=@();pairs=@(@{offset=14;lo_offset=18;original_target=536920500;symbol='__tsl9_state_bfb4';addend=512;lo_type=24;defined=$false;role='data-address';low_opcode='addi'})},@{name='tsl9_runtime_unported_10564';start=66916;bytes=34;calls=@(@{offset=4;width=4;target=33410;name='tsl9_control_limit_8282';rd=1;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536919984;symbol='__tsl9_state_bfb4';addend=-4;lo_type=24;defined=$false;role='data-address';low_opcode='lbu'},@{offset=20;lo_offset=24;original_target=536919984;symbol='__tsl9_state_bfb4';addend=-4;lo_type=25;defined=$false;role='data-address';low_opcode='sb'})},@{name='tsl9_control_zero_1063c';start=67132;bytes=6;calls=@(@{offset=2;width=4;target=67016;name='tsl9_runtime_unported_105c8';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_10642';start=67138;bytes=80;calls=@(@{offset=56;width=4;target=33282;name='tsl9_runtime_unported_8202';rd=1;defined=$true},@{offset=70;width=4;target=67016;name='tsl9_runtime_unported_105c8';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_10692';start=67218;bytes=38;calls=@(@{offset=34;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=14;lo_offset=18;original_target=536919988;symbol='__tsl9_state_bfb4';addend=0;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=26;lo_offset=30;original_target=66714;symbol='tsl9_internal_rf_cancel_1049a';addend=0;lo_type=24;defined=$true;role='code-address';low_opcode='addi'})},@{name='tsl9_runtime_unported_106b8';start=67256;bytes=52;calls=@(@{offset=18;width=4;target=33282;name='tsl9_runtime_unported_8202';rd=1;defined=$true},@{offset=38;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true});pairs=@(@{offset=30;lo_offset=34;original_target=67132;symbol='tsl9_control_zero_1063c';addend=0;lo_type=24;defined=$true;role='code-address';low_opcode='addi'})},@{name='tsl9_runtime_unported_107b2';start=67506;bytes=14;calls=@(@{offset=10;width=4;target=67256;name='tsl9_runtime_unported_106b8';rd=0;defined=$true});pairs=@(@{offset=2;lo_offset=6;original_target=66586;symbol='tsl9_control_reference_1041a';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'})})
$controlBodies=@();$controlAllPassed=$true
foreach($expected in $controlSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$controlAllPassed=$false}
 $controlBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $controlAllPassed


$modeSpecs=@(@{name='tsl9_mode_clear_10586';start=66950;bytes=66;calls=@(@{offset=4;width=4;target=65252;name='tsl9_internal_feature_init_fee4';rd=1;defined=$true},@{offset=10;width=4;target=66714;name='tsl9_internal_rf_cancel_1049a';rd=1;defined=$true},@{offset=34;width=4;target=39630;name='tsl9_internal_sgpio_idle_9ace';rd=1;defined=$true},@{offset=46;width=4;target=37006;name='tsl9_internal_scheduler_cancel_908e';rd=1;defined=$true},@{offset=62;width=4;target=37006;name='tsl9_internal_scheduler_cancel_908e';rd=0;defined=$true});pairs=@(@{offset=24;lo_offset=28;original_target=536919988;symbol='__tsl9_state_bfb4';addend=0;lo_type=24;defined=$false;role='data-address';low_opcode='addi'},@{offset=38;lo_offset=42;original_target=39700;symbol='tsl9_runtime_unported_9b14';addend=0;lo_type=24;defined=$true;role='code-address';low_opcode='addi'},@{offset=52;lo_offset=56;original_target=67132;symbol='tsl9_internal_control_zero_1063c';addend=0;lo_type=24;defined=$true;role='code-address';low_opcode='addi'})},@{name='tsl9_runtime_unported_105c8';start=67016;bytes=116;calls=@(@{offset=8;width=4;target=53452;name='tsl9_internal_feature_init_d0cc';rd=1;defined=$true},@{offset=12;width=4;target=44824;name='tsl9_internal_feature_init_af18';rd=1;defined=$true},@{offset=18;width=4;target=33282;name='tsl9_runtime_unported_8202';rd=1;defined=$true},@{offset=22;width=4;target=65252;name='tsl9_internal_feature_init_fee4';rd=1;defined=$true},@{offset=46;width=4;target=76060;name='tsl9_runtime_unported_1291c';rd=1;defined=$true},@{offset=68;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true},@{offset=74;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=1;defined=$true},@{offset=104;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=30;lo_offset=34;original_target=536919984;symbol='__tsl9_state_bfb4';addend=-4;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=38;lo_offset=42;original_target=536919985;symbol='__tsl9_state_bfb4';addend=-3;lo_type=25;defined=$false;role='data-address';low_opcode='sb'},@{offset=60;lo_offset=64;original_target=39700;symbol='tsl9_runtime_unported_9b14';addend=0;lo_type=24;defined=$true;role='code-address';low_opcode='addi'},@{offset=94;lo_offset=98;original_target=66734;symbol='tsl9_mode_reference_104ae';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'})},@{name='tsl9_mode_filters_clear_12820';start=75808;bytes=68;calls=@(@{offset=46;width=4;target=100598;name='tsl9_internal_can_filter_regs_188f6';rd=1;defined=$true});pairs=@()},@{name='tsl9_mode_channel_clear_128ec';start=76012;bytes=30;calls=@(@{offset=6;width=4;target=66950;name='tsl9_mode_clear_10586';rd=1;defined=$true},@{offset=18;width=4;target=75808;name='tsl9_mode_filters_clear_12820';rd=0;defined=$true},@{offset=26;width=4;target=92960;name='tsl9_mode_channel_flags_16b20';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_1291c';start=76060;bytes=188;calls=@(@{offset=8;width=4;target=66950;name='tsl9_mode_clear_10586';rd=1;defined=$true},@{offset=12;width=4;target=75808;name='tsl9_mode_filters_clear_12820';rd=1;defined=$true},@{offset=18;width=4;target=76012;name='tsl9_mode_channel_clear_128ec';rd=1;defined=$true},@{offset=24;width=4;target=76012;name='tsl9_mode_channel_clear_128ec';rd=1;defined=$true},@{offset=66;width=4;target=75648;name='tsl9_internal_can_filter_fill_12780';rd=1;defined=$true},@{offset=82;width=4;target=76042;name='tsl9_runtime_unported_1290a';rd=1;defined=$true},@{offset=108;width=4;target=104772;name='tsl9_runtime_unported_19944';rd=1;defined=$true},@{offset=118;width=4;target=75648;name='tsl9_internal_can_filter_fill_12780';rd=1;defined=$true},@{offset=124;width=4;target=93000;name='tsl9_mode_channel_mask_16b48';rd=1;defined=$true},@{offset=130;width=4;target=93000;name='tsl9_mode_channel_mask_16b48';rd=1;defined=$true},@{offset=150;width=4;target=75648;name='tsl9_internal_can_filter_fill_12780';rd=1;defined=$true});pairs=@(@{offset=34;lo_offset=38;original_target=107288;symbol='tsl9_mode_table_1a318';addend=0;lo_type=24;defined=$true;role='branch-table';low_opcode='addi'},@{offset=98;lo_offset=102;original_target=104956;symbol='tsl9_mode_reference_199fc';addend=0;lo_type=24;defined=$false;role='opaque-address';low_opcode='addi'})},@{name='tsl9_mode_channel_flags_16b20';start=92960;bytes=40;calls=@(@{offset=28;width=4;target=92728;name='tsl9_internal_spi_filters_16a38';rd=1;defined=$true});pairs=@()},@{name='tsl9_mode_channel_mask_16b48';start=93000;bytes=48;calls=@(@{offset=26;width=4;target=92728;name='tsl9_internal_spi_filters_16a38';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_19944';start=104772;bytes=182;calls=@();pairs=@()})
$modeBodies=@();$modeAllPassed=$true
foreach($expected in $modeSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$modeAllPassed=$false}
 $modeBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $modeAllPassed


$modeTableSpecs=@(@{base=107288;bytes=28;raw_hex='3886ffff6286ffffa086ffffa086ffffa686ffffba86ffff8c86ffff';entries=@(@{ordinal=0;offset=-31176;target=76112;case_offset=52},@{ordinal=1;offset=-31134;target=76154;case_offset=94},@{ordinal=2;offset=-31072;target=76216;case_offset=156},@{ordinal=3;offset=-31072;target=76216;case_offset=156},@{ordinal=4;offset=-31066;target=76222;case_offset=162},@{ordinal=5;offset=-31046;target=76242;case_offset=182},@{ordinal=6;offset=-31092;target=76196;case_offset=136});name='tsl9_mode_table_1a318';root='tsl9_runtime_unported_1291c';root_start=76060})
$modeTables=@();$modeAllTablesPassed=$true
foreach($t in $modeTableSpecs){
 $syms=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $t.name})
 if($syms.Count -ne 1){throw 'Missing unique dispatch table'}
 $ts=$syms[0];$sec=$nativeSections[$ts.index]
 if($ts.type -ne 1 -or ($sec.flags-band7) -ne 2 -or $ts.size -ne $t.bytes -or $ts.value+$ts.size -gt $sec.size){throw 'Invalid readonly dispatch object'}
 $rs=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_runtime_unported_1291c'})[0]
 $entries=@()
 foreach($e in $t.entries){
  $at=$ts.value+4*$e.ordinal
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $ts.index -and $_.offset -eq $at})
  $ar=@($rr|Where-Object {$_.type -eq 35});$sr=@($rr|Where-Object {$_.type -eq 39})
  $word=Read-Native32 ($sec.offset+$at);$effective=$null;$recovered=$null;$ok=$false;$a=$null;$b=$null
  if($rr.Count -eq 2 -and $ar.Count -eq 1 -and $sr.Count -eq 1){
   $a=$nativeSymbolLookup[$ar[0].symbol_table.ToString()+':'+$ar[0].symbol_index.ToString()]
   $b=$nativeSymbolLookup[$sr[0].symbol_table.ToString()+':'+$sr[0].symbol_index.ToString()]
   $effective=([long]$word+$a.value+$ar[0].addend-$rs.value-($b.value+$sr[0].addend-$ts.value))-band4294967295
   $recovered=([long]$t.root_start-$t.base+$effective)-band4294967295
   $oracle=[BitConverter]::ToUInt32($irqBytes,$t.base-0x8000+4*$e.ordinal)
   $ok=$a.index -eq $rs.index -and $b.index -eq $ts.index -and $effective -eq $e.case_offset -and $e.target -eq $t.root_start+$e.case_offset -and $recovered -eq $oracle
  }
  if(-not$ok){$modeAllTablesPassed=$false}
  $entries+=@([pscustomobject]@{ordinal=$e.ordinal;target=$e.target;case_offset=$e.case_offset;raw_word=$word;effective_case_offset=$effective;recovered_original_word=$recovered;relocations=$rr;add_symbol=$a;subtract_symbol=$b;verified=$ok})
 }
 $modeTables+=@([pscustomobject]@{name=$t.name;original_base=$t.base;bytes=$ts.size;section=$ts.index;value=$ts.value;type=$ts.type;entries=$entries})
}
$modeReadonly=@($nativeSections|Where-Object {($_.flags-band2) -and -not($_.flags-band4) -and $_.size})
$modeReadonlyBytes=($modeReadonly|Measure-Object -Property size -Sum).Sum
if($modeReadonlyBytes -ne 1441){throw 'Unexpected allocated non-executable data'}
$nativePassed=$nativePassed -and $modeAllTablesPassed



$bleHelpersSpecs=@(@{name='tsl9_runtime_unported_8386';start=33670;bytes=180;calls=@(@{offset=142;width=4;target=36090;name='tsl9_internal_ble_frame_8cfa';rd=1;defined=$true});pairs=@(@{offset=14;lo_offset=18;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'})},@{name='tsl9_runtime_unported_10bdc';start=68572;bytes=58;calls=@();pairs=@(@{offset=4;lo_offset=8;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=40;lo_offset=44;original_target=536920024;symbol='__tsl9_ble_service_state_24';addend=8;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'})},@{name='tsl9_runtime_unported_10cfe';start=68862;bytes=48;calls=@(@{offset=38;width=4;target=81068;name='tsl9_internal_ble_queue_route_13cac';rd=1;defined=$true});pairs=@(@{offset=2;lo_offset=6;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'})},@{name='tsl9_runtime_unported_10d2e';start=68910;bytes=582;calls=@(@{offset=294;width=4;target=77558;name='tsl9_internal_settings_write_12ef6';rd=1;defined=$true},@{offset=336;width=4;target=68572;name='tsl9_runtime_unported_10bdc';rd=1;defined=$true},@{offset=342;width=4;target=68862;name='tsl9_runtime_unported_10cfe';rd=1;defined=$true},@{offset=382;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true},@{offset=412;width=4;target=68342;name='tsl9_ble_helper_10af6';rd=1;defined=$true},@{offset=568;width=4;target=68342;name='tsl9_ble_helper_10af6';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=52;lo_offset=56;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=304;lo_offset=308;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=320;lo_offset=324;original_target=536920040;symbol='__tsl9_ble_connections_36';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=372;lo_offset=376;original_target=38380;symbol='tsl9_event_reference_95ec';addend=0;lo_type=24;defined=$true;role='opaque-callback-address';low_opcode='addi'},@{offset=392;lo_offset=396;original_target=536920040;symbol='__tsl9_ble_connections_36';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=456;lo_offset=460;original_target=536920040;symbol='__tsl9_ble_connections_36';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'})},@{name='tsl9_runtime_unported_17dfa';start=97786;bytes=44;calls=@(@{offset=40;width=4;target=97618;name='tsl9_ble_helper_17d52';rd=0;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536922399;symbol='__tsl9_feature_state_c91c';addend=3;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sb'},@{offset=8;lo_offset=12;original_target=536922398;symbol='__tsl9_feature_state_c91c';addend=2;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sb'},@{offset=18;lo_offset=22;original_target=536922396;symbol='__tsl9_feature_state_c91c';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=30;lo_offset=34;original_target=536922400;symbol='__tsl9_feature_state_c91c';addend=4;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'})},@{name='tsl9_event_reference_94e6';start=38118;bytes=70;calls=@(@{offset=6;width=2;target=37870;name='tsl9_internal_timer_prepare_93ee';rd=1;defined=$true},@{offset=62;width=2;target=37768;name='tsl9_internal_timer_start_9388';rd=0;defined=$true});pairs=@(@{offset=8;lo_offset=12;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'})},@{name='tsl9_ble_helper_10af6';start=68342;bytes=102;calls=@();pairs=@(@{offset=66;lo_offset=70;original_target=536920016;symbol='__tsl9_ble_service_state_24';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'})},@{name='tsl9_ble_helper_17d52';start=97618;bytes=168;calls=@(@{offset=36;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true},@{offset=64;width=4;target=96802;name='tsl9_runtime_unported_17a22';rd=1;defined=$true},@{offset=136;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true},@{offset=164;width=2;target=97618;name='tsl9_ble_helper_17d52';rd=1;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536922410;symbol='__tsl9_feature_state_c91c';addend=14;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=10;lo_offset=14;original_target=536922428;symbol='__tsl9_feature_state_c91c';addend=32;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=28;lo_offset=32;original_target=97618;symbol='tsl9_ble_helper_17d52';addend=0;lo_type=24;defined=$true;role='self-function-address';low_opcode='addi'},@{offset=44;lo_offset=48;original_target=536922396;symbol='__tsl9_feature_state_c91c';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'},@{offset=56;lo_offset=60;original_target=536922404;symbol='__tsl9_feature_state_c91c';addend=8;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'},@{offset=70;lo_offset=74;original_target=536922398;symbol='__tsl9_feature_state_c91c';addend=2;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=78;lo_offset=82;original_target=536922399;symbol='__tsl9_feature_state_c91c';addend=3;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='lbu'},@{offset=104;lo_offset=108;original_target=536922398;symbol='__tsl9_feature_state_c91c';addend=2;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sb'},@{offset=128;lo_offset=132;original_target=97618;symbol='tsl9_ble_helper_17d52';addend=0;lo_type=24;defined=$true;role='self-function-address';low_opcode='addi'},@{offset=148;lo_offset=152;original_target=536922398;symbol='__tsl9_feature_state_c91c';addend=2;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sh'},@{offset=156;lo_offset=160;original_target=536922400;symbol='__tsl9_feature_state_c91c';addend=4;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'})})
$bleHelpersBodies=@();$bleHelpersAllPassed=$true
foreach($expected in $bleHelpersSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$bleHelpersAllPassed=$false}
 $bleHelpersBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $bleHelpersAllPassed

$bleDependencySpecs=@(@{name='tsl9_runtime_unported_17a22';start=96802;bytes=98;calls=@(@{offset=88;width=4;target=75876;name='tsl9_runtime_unported_12864';rd=1;defined=$true});pairs=@(@{offset=16;lo_offset=20;original_target=536922396;symbol='__tsl9_feature_state_c91c';addend=0;lo_type=24;defined=$false;role='numeric-RAM-reference';low_opcode='addi'})},@{name='tsl9_event_reference_95ec';start=38380;bytes=74;calls=@(@{offset=6;width=2;target=37870;name='tsl9_internal_timer_prepare_93ee';rd=1;defined=$true},@{offset=66;width=2;target=37768;name='tsl9_internal_timer_start_9388';rd=0;defined=$true});pairs=@(@{offset=8;lo_offset=12;original_target=536919756;symbol='__tsl9_timer_state';addend=16;lo_type=25;defined=$false;role='numeric-RAM-reference';low_opcode='sw'})})
$bleDependencyBodies=@();$bleDependencyAllPassed=$true
foreach($expected in $bleDependencySpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$bleDependencyAllPassed=$false}
 $bleDependencyBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $bleDependencyAllPassed

$serviceDispatchSpecs=@(@{name='tsl9_runtime_unported_15378';start=86904;bytes=3494;calls=@(@{offset=64;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=98;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=1;defined=$true},@{offset=152;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=174;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=198;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=222;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=244;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=266;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=290;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=312;width=4;target=97786;name='tsl9_runtime_unported_17dfa';rd=0;defined=$true},@{offset=326;width=4;target=62704;name='tsl9_runtime_unported_f4f0';rd=0;defined=$true},@{offset=342;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=358;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=374;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=390;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=412;width=4;target=63566;name='tsl9_runtime_unported_f84e';rd=0;defined=$true},@{offset=440;width=4;target=94280;name='tsl9_internal_rf_control_17048';rd=0;defined=$true},@{offset=444;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=476;width=4;target=94280;name='tsl9_internal_rf_control_17048';rd=0;defined=$true},@{offset=490;width=4;target=33850;name='tsl9_internal_rf_enabled_843a';rd=1;defined=$true},@{offset=514;width=4;target=94280;name='tsl9_internal_rf_control_17048';rd=0;defined=$true},@{offset=518;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=526;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=548;width=4;target=43818;name='tsl9_runtime_unported_ab2a';rd=0;defined=$false},@{offset=564;width=4;target=43818;name='tsl9_runtime_unported_ab2a';rd=0;defined=$false},@{offset=580;width=4;target=43818;name='tsl9_runtime_unported_ab2a';rd=0;defined=$false},@{offset=594;width=4;target=57392;name='tsl9_runtime_unported_e030';rd=0;defined=$false},@{offset=598;width=4;target=63912;name='tsl9_runtime_unported_f9a8';rd=1;defined=$true},@{offset=620;width=4;target=63900;name='tsl9_runtime_unported_f99c';rd=0;defined=$true},@{offset=634;width=4;target=62692;name='tsl9_runtime_unported_f4e4';rd=0;defined=$true},@{offset=650;width=4;target=61312;name='tsl9_runtime_unported_ef80';rd=0;defined=$false},@{offset=666;width=4;target=53576;name='tsl9_runtime_unported_d148';rd=0;defined=$false},@{offset=682;width=4;target=53576;name='tsl9_runtime_unported_d148';rd=0;defined=$false},@{offset=686;width=4;target=53614;name='tsl9_runtime_unported_d16e';rd=1;defined=$true},@{offset=708;width=4;target=53576;name='tsl9_runtime_unported_d148';rd=0;defined=$false},@{offset=712;width=4;target=53836;name='tsl9_runtime_unported_d24c';rd=1;defined=$true},@{offset=734;width=4;target=53802;name='tsl9_runtime_unported_d22a';rd=0;defined=$false},@{offset=750;width=4;target=53802;name='tsl9_runtime_unported_d22a';rd=0;defined=$false},@{offset=766;width=4;target=53802;name='tsl9_runtime_unported_d22a';rd=0;defined=$false},@{offset=770;width=4;target=62770;name='tsl9_runtime_unported_f532';rd=1;defined=$true},@{offset=792;width=4;target=62758;name='tsl9_runtime_unported_f526';rd=0;defined=$true},@{offset=808;width=4;target=62758;name='tsl9_runtime_unported_f526';rd=0;defined=$true},@{offset=824;width=4;target=62758;name='tsl9_runtime_unported_f526';rd=0;defined=$true},@{offset=838;width=4;target=56694;name='tsl9_runtime_unported_dd76';rd=0;defined=$false},@{offset=852;width=4;target=57036;name='tsl9_runtime_unported_decc';rd=0;defined=$false},@{offset=866;width=4;target=57042;name='tsl9_runtime_unported_ded2';rd=0;defined=$false},@{offset=870;width=4;target=63136;name='tsl9_runtime_unported_f6a0';rd=1;defined=$true},@{offset=892;width=4;target=63120;name='tsl9_runtime_unported_f690';rd=0;defined=$true},@{offset=896;width=4;target=63166;name='tsl9_runtime_unported_f6be';rd=1;defined=$true},@{offset=918;width=4;target=63156;name='tsl9_runtime_unported_f6b4';rd=0;defined=$true},@{offset=934;width=4;target=48128;name='tsl9_runtime_unported_bc00';rd=0;defined=$false},@{offset=950;width=4;target=48128;name='tsl9_runtime_unported_bc00';rd=0;defined=$false},@{offset=968;width=4;target=51958;name='tsl9_runtime_unported_caf6';rd=0;defined=$false},@{offset=986;width=4;target=51958;name='tsl9_runtime_unported_caf6';rd=0;defined=$false},@{offset=1004;width=4;target=62780;name='tsl9_runtime_unported_f53c';rd=0;defined=$true},@{offset=1022;width=4;target=62780;name='tsl9_runtime_unported_f53c';rd=0;defined=$true},@{offset=1040;width=4;target=62880;name='tsl9_runtime_unported_f5a0';rd=0;defined=$true},@{offset=1058;width=4;target=62880;name='tsl9_runtime_unported_f5a0';rd=0;defined=$true},@{offset=1076;width=4;target=62830;name='tsl9_runtime_unported_f56e';rd=0;defined=$true},@{offset=1094;width=4;target=62830;name='tsl9_runtime_unported_f56e';rd=0;defined=$true},@{offset=1112;width=4;target=62930;name='tsl9_runtime_unported_f5d2';rd=0;defined=$true},@{offset=1130;width=4;target=62930;name='tsl9_runtime_unported_f5d2';rd=0;defined=$true},@{offset=1134;width=4;target=63110;name='tsl9_runtime_unported_f686';rd=1;defined=$true},@{offset=1158;width=4;target=63050;name='tsl9_runtime_unported_f64a';rd=0;defined=$true},@{offset=1176;width=4;target=63050;name='tsl9_runtime_unported_f64a';rd=0;defined=$true},@{offset=1194;width=4;target=63050;name='tsl9_runtime_unported_f64a';rd=0;defined=$true},@{offset=1198;width=4;target=63190;name='tsl9_runtime_unported_f6d6';rd=1;defined=$true},@{offset=1218;width=4;target=63180;name='tsl9_runtime_unported_f6cc';rd=0;defined=$true},@{offset=1234;width=4;target=63180;name='tsl9_runtime_unported_f6cc';rd=0;defined=$true},@{offset=1250;width=4;target=63180;name='tsl9_runtime_unported_f6cc';rd=0;defined=$true},@{offset=1296;width=4;target=77656;name='tsl9_internal_settings_write_12f58';rd=1;defined=$true},@{offset=1300;width=4;target=42448;name='tsl9_runtime_unported_a5d0';rd=1;defined=$false},@{offset=1316;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=0;defined=$true},@{offset=1340;width=4;target=77656;name='tsl9_internal_settings_write_12f58';rd=1;defined=$true},@{offset=1354;width=4;target=42448;name='tsl9_runtime_unported_a5d0';rd=0;defined=$false},@{offset=1404;width=4;target=61136;name='tsl9_runtime_unported_eed0';rd=0;defined=$false},@{offset=1408;width=4;target=46046;name='tsl9_runtime_unported_b3de';rd=1;defined=$true},@{offset=1430;width=4;target=46014;name='tsl9_runtime_unported_b3be';rd=0;defined=$false},@{offset=1446;width=4;target=46014;name='tsl9_runtime_unported_b3be';rd=0;defined=$false},@{offset=1462;width=4;target=46014;name='tsl9_runtime_unported_b3be';rd=0;defined=$false},@{offset=1466;width=4;target=45998;name='tsl9_runtime_unported_b3ae';rd=1;defined=$false},@{offset=1488;width=4;target=45980;name='tsl9_runtime_unported_b39c';rd=0;defined=$false},@{offset=1504;width=4;target=45980;name='tsl9_runtime_unported_b39c';rd=0;defined=$false},@{offset=1520;width=4;target=45980;name='tsl9_runtime_unported_b39c';rd=0;defined=$false},@{offset=1540;width=4;target=98012;name='tsl9_runtime_unported_17edc';rd=0;defined=$false},@{offset=1560;width=4;target=98012;name='tsl9_runtime_unported_17edc';rd=0;defined=$false},@{offset=1576;width=4;target=98202;name='tsl9_runtime_unported_17f9a';rd=0;defined=$false},@{offset=1592;width=4;target=98202;name='tsl9_runtime_unported_17f9a';rd=0;defined=$false},@{offset=1612;width=4;target=98012;name='tsl9_runtime_unported_17edc';rd=0;defined=$false},@{offset=1632;width=4;target=98012;name='tsl9_runtime_unported_17edc';rd=0;defined=$false},@{offset=1648;width=4;target=60976;name='tsl9_runtime_unported_ee30';rd=0;defined=$false},@{offset=1674;width=4;target=61136;name='tsl9_runtime_unported_eed0';rd=0;defined=$false},@{offset=1678;width=4;target=49654;name='tsl9_runtime_unported_c1f6';rd=1;defined=$true},@{offset=1700;width=4;target=48128;name='tsl9_runtime_unported_bc00';rd=0;defined=$false},@{offset=1704;width=4;target=52142;name='tsl9_runtime_unported_cbae';rd=1;defined=$true},@{offset=1728;width=4;target=51958;name='tsl9_runtime_unported_caf6';rd=0;defined=$false},@{offset=1732;width=4;target=62820;name='tsl9_runtime_unported_f564';rd=1;defined=$true},@{offset=1756;width=4;target=62780;name='tsl9_runtime_unported_f53c';rd=0;defined=$true},@{offset=1760;width=4;target=62920;name='tsl9_runtime_unported_f5c8';rd=1;defined=$true},@{offset=1784;width=4;target=62880;name='tsl9_runtime_unported_f5a0';rd=0;defined=$true},@{offset=1788;width=4;target=62870;name='tsl9_runtime_unported_f596';rd=1;defined=$true},@{offset=1812;width=4;target=62830;name='tsl9_runtime_unported_f56e';rd=0;defined=$true},@{offset=1816;width=4;target=62970;name='tsl9_runtime_unported_f5fa';rd=1;defined=$true},@{offset=1840;width=4;target=62930;name='tsl9_runtime_unported_f5d2';rd=0;defined=$true},@{offset=1844;width=4;target=63040;name='tsl9_runtime_unported_f640';rd=1;defined=$true},@{offset=1868;width=4;target=62980;name='tsl9_runtime_unported_f604';rd=0;defined=$true},@{offset=1886;width=4;target=62980;name='tsl9_runtime_unported_f604';rd=0;defined=$true},@{offset=1904;width=4;target=62980;name='tsl9_runtime_unported_f604';rd=0;defined=$true},@{offset=1918;width=4;target=51916;name='tsl9_runtime_unported_cacc';rd=0;defined=$false},@{offset=1934;width=4;target=52954;name='tsl9_runtime_unported_ceda';rd=0;defined=$false},@{offset=1950;width=4;target=52954;name='tsl9_runtime_unported_ceda';rd=0;defined=$false},@{offset=1966;width=4;target=52954;name='tsl9_runtime_unported_ceda';rd=0;defined=$false},@{offset=1970;width=4;target=52912;name='tsl9_runtime_unported_ceb0';rd=1;defined=$true},@{offset=1996;width=4;target=52954;name='tsl9_runtime_unported_ceda';rd=0;defined=$false},@{offset=2012;width=4;target=60976;name='tsl9_runtime_unported_ee30';rd=0;defined=$false},@{offset=2028;width=4;target=60976;name='tsl9_runtime_unported_ee30';rd=0;defined=$false},@{offset=2046;width=4;target=52170;name='tsl9_runtime_unported_cbca';rd=0;defined=$false},@{offset=2064;width=4;target=52170;name='tsl9_runtime_unported_cbca';rd=0;defined=$false},@{offset=2082;width=4;target=52170;name='tsl9_runtime_unported_cbca';rd=0;defined=$false},@{offset=2100;width=4;target=52170;name='tsl9_runtime_unported_cbca';rd=0;defined=$false},@{offset=2118;width=4;target=52170;name='tsl9_runtime_unported_cbca';rd=0;defined=$false},@{offset=2122;width=4;target=51948;name='tsl9_runtime_unported_caec';rd=1;defined=$false},@{offset=2144;width=4;target=51938;name='tsl9_runtime_unported_cae2';rd=0;defined=$false},@{offset=2160;width=4;target=51938;name='tsl9_runtime_unported_cae2';rd=0;defined=$false},@{offset=2176;width=4;target=51938;name='tsl9_runtime_unported_cae2';rd=0;defined=$false},@{offset=2180;width=4;target=48118;name='tsl9_runtime_unported_bbf6';rd=1;defined=$false},@{offset=2202;width=4;target=48108;name='tsl9_runtime_unported_bbec';rd=0;defined=$false},@{offset=2218;width=4;target=48108;name='tsl9_runtime_unported_bbec';rd=0;defined=$false},@{offset=2234;width=4;target=48108;name='tsl9_runtime_unported_bbec';rd=0;defined=$false},@{offset=2250;width=4;target=48028;name='tsl9_runtime_unported_bb9c';rd=0;defined=$false},@{offset=2266;width=4;target=48028;name='tsl9_runtime_unported_bb9c';rd=0;defined=$false},@{offset=2280;width=4;target=52454;name='tsl9_runtime_unported_cce6';rd=0;defined=$false},@{offset=2296;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2312;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2328;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2344;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2360;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2376;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2392;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2408;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2424;width=4;target=64702;name='tsl9_runtime_unported_fcbe';rd=0;defined=$false},@{offset=2440;width=4;target=64684;name='tsl9_runtime_unported_fcac';rd=0;defined=$false},@{offset=2456;width=4;target=64684;name='tsl9_runtime_unported_fcac';rd=0;defined=$false},@{offset=2472;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2488;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2504;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2508;width=4;target=48008;name='tsl9_runtime_unported_bb88';rd=1;defined=$false},@{offset=2530;width=4;target=48028;name='tsl9_runtime_unported_bb9c';rd=0;defined=$false},@{offset=2546;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2562;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2576;width=4;target=48076;name='tsl9_runtime_unported_bbcc';rd=0;defined=$false},@{offset=2592;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2608;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2624;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2640;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2656;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2688;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2704;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2720;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2736;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2752;width=4;target=46462;name='tsl9_runtime_unported_b57e';rd=0;defined=$false},@{offset=2756;width=4;target=63560;name='tsl9_runtime_unported_f848';rd=1;defined=$true},@{offset=2778;width=4;target=63538;name='tsl9_runtime_unported_f832';rd=0;defined=$true},@{offset=2794;width=4;target=63538;name='tsl9_runtime_unported_f832';rd=0;defined=$true},@{offset=2810;width=4;target=63538;name='tsl9_runtime_unported_f832';rd=0;defined=$true},@{offset=2826;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2842;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2858;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2874;width=4;target=56618;name='tsl9_runtime_unported_dd2a';rd=0;defined=$false},@{offset=2878;width=4;target=63724;name='tsl9_runtime_unported_f8ec';rd=1;defined=$true},@{offset=2900;width=4;target=63718;name='tsl9_runtime_unported_f8e6';rd=0;defined=$true},@{offset=2904;width=4;target=63712;name='tsl9_runtime_unported_f8e0';rd=1;defined=$true},@{offset=2926;width=4;target=63706;name='tsl9_runtime_unported_f8da';rd=0;defined=$true},@{offset=2930;width=4;target=44992;name='tsl9_runtime_unported_afc0';rd=1;defined=$true},@{offset=2952;width=4;target=44934;name='tsl9_runtime_unported_af86';rd=0;defined=$false},@{offset=2968;width=4;target=64546;name='tsl9_runtime_unported_fc22';rd=0;defined=$true},@{offset=2984;width=4;target=64546;name='tsl9_runtime_unported_fc22';rd=0;defined=$true},@{offset=3000;width=4;target=64546;name='tsl9_runtime_unported_fc22';rd=0;defined=$true},@{offset=3016;width=4;target=64546;name='tsl9_runtime_unported_fc22';rd=0;defined=$true},@{offset=3030;width=4;target=49736;name='tsl9_runtime_unported_c248';rd=0;defined=$false},@{offset=3046;width=4;target=54514;name='tsl9_runtime_unported_d4f2';rd=0;defined=$false},@{offset=3060;width=4;target=45118;name='tsl9_runtime_unported_b03e';rd=0;defined=$false},@{offset=3078;width=4;target=37938;name='tsl9_runtime_unported_9432';rd=0;defined=$true},@{offset=3100;width=4;target=37938;name='tsl9_runtime_unported_9432';rd=0;defined=$true},@{offset=3116;width=4;target=38380;name='tsl9_event_reference_95ec';rd=0;defined=$true},@{offset=3132;width=4;target=38454;name='tsl9_runtime_unported_9636';rd=0;defined=$false},@{offset=3148;width=4;target=38528;name='tsl9_runtime_unported_9680';rd=0;defined=$false},@{offset=3164;width=4;target=38682;name='tsl9_runtime_unported_971a';rd=0;defined=$false},@{offset=3180;width=4;target=38188;name='tsl9_runtime_unported_952c';rd=0;defined=$false},@{offset=3196;width=4;target=38298;name='tsl9_runtime_unported_959a';rd=0;defined=$false},@{offset=3212;width=4;target=38118;name='tsl9_event_reference_94e6';rd=0;defined=$true},@{offset=3234;width=4;target=98228;name='tsl9_runtime_unported_17fb4';rd=0;defined=$false},@{offset=3252;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3272;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3292;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3316;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3322;width=4;target=37938;name='tsl9_runtime_unported_9432';rd=1;defined=$true},@{offset=3342;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3348;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=1;defined=$true},@{offset=3368;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3374;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=1;defined=$true},@{offset=3394;width=4;target=36452;name='tsl9_runtime_unported_8e64';rd=0;defined=$false},@{offset=3422;width=4;target=86746;name='tsl9_runtime_unported_152da';rd=0;defined=$false},@{offset=3438;width=4;target=86746;name='tsl9_runtime_unported_152da';rd=0;defined=$false},@{offset=3454;width=4;target=86746;name='tsl9_runtime_unported_152da';rd=0;defined=$false},@{offset=3460;width=4;target=38528;name='tsl9_runtime_unported_9680';rd=1;defined=$false},@{offset=3490;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=90;lo_offset=94;original_target=86738;symbol='tsl9_service_reference_152d2';addend=0;lo_type=24;defined=$false;role='opaque-address-only';low_opcode='addi'},@{offset=114;lo_offset=118;original_target=107384;symbol='tsl9_service_table_1a378';addend=0;lo_type=24;defined=$true;role='readonly-relative-switch-table';low_opcode='addi'},@{offset=3480;lo_offset=3484;original_target=39366;symbol='tsl9_service_reference_99c6';addend=0;lo_type=24;defined=$false;role='opaque-address-only';low_opcode='addi'})})
$serviceDispatchBodies=@();$serviceDispatchAllPassed=$true
foreach($expected in $serviceDispatchSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$serviceDispatchAllPassed=$false}
 $serviceDispatchBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $serviceDispatchAllPassed

$serviceDispatchTableSpecs=@(@{base=107384;bytes=1012;raw_hex='86b0ffff9cb0ffffb2b0ffffcab0ffffe2b0fffff8b0ffff0eb1ffff26b1ffff3cb1ffff4ab1ffff5ab1ffff6ab1ffff7ab1ffff8ab1ffff8ab1ffff8ab1ffff8ab1ffffa0b1ffffceb1ffffe0b1ffff0eb2ffff28b2ffff38b2ffff48b2ffff56b2ffff70b2ffff7eb2ffff8eb2ffff9eb2ffffaeb2ffffc8b2ffffe2b2ffffe2b2fffff2b2ffff02b3ffff1cb3ffff2cb3ffffc2b1ffffc2b1ffff3cb3ffff4ab3ffff58b3ffff66b3ffff80b3ffff9ab3ffffaab3ffffbab3ffffccb3ffffdeb3fffff0b3ffff02b4ffff14b4ffff26b4ffff38b4ffff4ab4ffff5cb4ffff6eb4ffff8ab4ffff9cb4ffffaeb4ffffc6b4ffffd6b4ffffe6b4ffff28b5ffff4eb5ffff66b5ffff66b5ffff66b5ffff66b5ffff80b5ffff9ab5ffffaab5ffffbab5ffffd4b5ffffe4b5ffffc2b1ffffc2b1fffff4b5ffff08b6ffff1cb6ffff2cb6ffff3cb6ffff50b6ffff64b6ffff74b6ffff74b6ffff74b6ffff74b6ffff74b6ffff8eb6ffffa8b6ffffc4b6ffffe0b6fffffcb6ffff18b7ffff34b7ffff50b7ffff62b7ffff74b7ffff82b7ffff92b7ffffa2b7ffffc2b1ffffb2b7ffffd0b7ffffe0b7fffff0b7ffff02b8ffff14b8ffff26b8ffff38b8ffff4ab8ffff64b8ffff74b8ffff84b8ffff9eb8ffffaeb8ffffbeb8ffffceb8ffffdeb8ffffc2b1ffffecb8fffffcb8ffff0cb9ffff1cb9ffff2cb9ffff3cb9ffff4cb9ffff5cb9ffff6cb9ffff7cb9ffff8cb9ffff9cb9ffffacb9ffffbcb9ffffccb9ffffe6b9fffff6b9ffff06baffff14baffff24baffff34baffff44baffff54baffff64baffff84baffff94baffffa4baffffb4baffffc4baffffdebaffffeebafffffebaffff0ebbffff1ebbffff2ebbffffc2b1ffffc2b1ffff3ebbffff58bbffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffff72bbffff8cbbffff9cbbffffacbbffffbcbbffffccbbffffc2b1ffffc2b1ffffdabbffffeabbfffff8bbffff0abcffff0abcffff0abcffff0abcffff0abcffff20bcffff30bcffff40bcffff50bcffff60bcffff70bcffff80bcffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffff90bcffff90bcffff90bcffff90bcffff90bcffff90bcffff90bcffff90bcffff90bcffff90bcffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffc2b1ffffa6bcffffb8bcffffccbcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffe0bcffffc2b1fffff8bcffff12bdffff2cbdffff46bdffff62bdffff72bdffff82bdffff';entries=@(@{ordinal=0;offset=-20346;target=87038;case_offset=134},@{ordinal=1;offset=-20324;target=87060;case_offset=156},@{ordinal=2;offset=-20302;target=87082;case_offset=178},@{ordinal=3;offset=-20278;target=87106;case_offset=202},@{ordinal=4;offset=-20254;target=87130;case_offset=226},@{ordinal=5;offset=-20232;target=87152;case_offset=248},@{ordinal=6;offset=-20210;target=87174;case_offset=270},@{ordinal=7;offset=-20186;target=87198;case_offset=294},@{ordinal=8;offset=-20164;target=87220;case_offset=316},@{ordinal=9;offset=-20150;target=87234;case_offset=330},@{ordinal=10;offset=-20134;target=87250;case_offset=346},@{ordinal=11;offset=-20118;target=87266;case_offset=362},@{ordinal=12;offset=-20102;target=87282;case_offset=378},@{ordinal=13;offset=-20086;target=87298;case_offset=394},@{ordinal=14;offset=-20086;target=87298;case_offset=394},@{ordinal=15;offset=-20086;target=87298;case_offset=394},@{ordinal=16;offset=-20086;target=87298;case_offset=394},@{ordinal=17;offset=-20064;target=87320;case_offset=416},@{ordinal=18;offset=-20018;target=87366;case_offset=462},@{ordinal=19;offset=-20000;target=87384;case_offset=480},@{ordinal=20;offset=-19954;target=87430;case_offset=526},@{ordinal=21;offset=-19928;target=87456;case_offset=552},@{ordinal=22;offset=-19912;target=87472;case_offset=568},@{ordinal=23;offset=-19896;target=87488;case_offset=584},@{ordinal=24;offset=-19882;target=87502;case_offset=598},@{ordinal=25;offset=-19856;target=87528;case_offset=624},@{ordinal=26;offset=-19842;target=87542;case_offset=638},@{ordinal=27;offset=-19826;target=87558;case_offset=654},@{ordinal=28;offset=-19810;target=87574;case_offset=670},@{ordinal=29;offset=-19794;target=87590;case_offset=686},@{ordinal=30;offset=-19768;target=87616;case_offset=712},@{ordinal=31;offset=-19742;target=87642;case_offset=738},@{ordinal=32;offset=-19742;target=87642;case_offset=738},@{ordinal=33;offset=-19726;target=87658;case_offset=754},@{ordinal=34;offset=-19710;target=87674;case_offset=770},@{ordinal=35;offset=-19684;target=87700;case_offset=796},@{ordinal=36;offset=-19668;target=87716;case_offset=812},@{ordinal=37;offset=-20030;target=87354;case_offset=450},@{ordinal=38;offset=-20030;target=87354;case_offset=450},@{ordinal=39;offset=-19652;target=87732;case_offset=828},@{ordinal=40;offset=-19638;target=87746;case_offset=842},@{ordinal=41;offset=-19624;target=87760;case_offset=856},@{ordinal=42;offset=-19610;target=87774;case_offset=870},@{ordinal=43;offset=-19584;target=87800;case_offset=896},@{ordinal=44;offset=-19558;target=87826;case_offset=922},@{ordinal=45;offset=-19542;target=87842;case_offset=938},@{ordinal=46;offset=-19526;target=87858;case_offset=954},@{ordinal=47;offset=-19508;target=87876;case_offset=972},@{ordinal=48;offset=-19490;target=87894;case_offset=990},@{ordinal=49;offset=-19472;target=87912;case_offset=1008},@{ordinal=50;offset=-19454;target=87930;case_offset=1026},@{ordinal=51;offset=-19436;target=87948;case_offset=1044},@{ordinal=52;offset=-19418;target=87966;case_offset=1062},@{ordinal=53;offset=-19400;target=87984;case_offset=1080},@{ordinal=54;offset=-19382;target=88002;case_offset=1098},@{ordinal=55;offset=-19364;target=88020;case_offset=1116},@{ordinal=56;offset=-19346;target=88038;case_offset=1134},@{ordinal=57;offset=-19318;target=88066;case_offset=1162},@{ordinal=58;offset=-19300;target=88084;case_offset=1180},@{ordinal=59;offset=-19282;target=88102;case_offset=1198},@{ordinal=60;offset=-19258;target=88126;case_offset=1222},@{ordinal=61;offset=-19242;target=88142;case_offset=1238},@{ordinal=62;offset=-19226;target=88158;case_offset=1254},@{ordinal=63;offset=-19160;target=88224;case_offset=1320},@{ordinal=64;offset=-19122;target=88262;case_offset=1358},@{ordinal=65;offset=-19098;target=88286;case_offset=1382},@{ordinal=66;offset=-19098;target=88286;case_offset=1382},@{ordinal=67;offset=-19098;target=88286;case_offset=1382},@{ordinal=68;offset=-19098;target=88286;case_offset=1382},@{ordinal=69;offset=-19072;target=88312;case_offset=1408},@{ordinal=70;offset=-19046;target=88338;case_offset=1434},@{ordinal=71;offset=-19030;target=88354;case_offset=1450},@{ordinal=72;offset=-19014;target=88370;case_offset=1466},@{ordinal=73;offset=-18988;target=88396;case_offset=1492},@{ordinal=74;offset=-18972;target=88412;case_offset=1508},@{ordinal=75;offset=-20030;target=87354;case_offset=450},@{ordinal=76;offset=-20030;target=87354;case_offset=450},@{ordinal=77;offset=-18956;target=88428;case_offset=1524},@{ordinal=78;offset=-18936;target=88448;case_offset=1544},@{ordinal=79;offset=-18916;target=88468;case_offset=1564},@{ordinal=80;offset=-18900;target=88484;case_offset=1580},@{ordinal=81;offset=-18884;target=88500;case_offset=1596},@{ordinal=82;offset=-18864;target=88520;case_offset=1616},@{ordinal=83;offset=-18844;target=88540;case_offset=1636},@{ordinal=84;offset=-18828;target=88556;case_offset=1652},@{ordinal=85;offset=-18828;target=88556;case_offset=1652},@{ordinal=86;offset=-18828;target=88556;case_offset=1652},@{ordinal=87;offset=-18828;target=88556;case_offset=1652},@{ordinal=88;offset=-18828;target=88556;case_offset=1652},@{ordinal=89;offset=-18802;target=88582;case_offset=1678},@{ordinal=90;offset=-18776;target=88608;case_offset=1704},@{ordinal=91;offset=-18748;target=88636;case_offset=1732},@{ordinal=92;offset=-18720;target=88664;case_offset=1760},@{ordinal=93;offset=-18692;target=88692;case_offset=1788},@{ordinal=94;offset=-18664;target=88720;case_offset=1816},@{ordinal=95;offset=-18636;target=88748;case_offset=1844},@{ordinal=96;offset=-18608;target=88776;case_offset=1872},@{ordinal=97;offset=-18590;target=88794;case_offset=1890},@{ordinal=98;offset=-18572;target=88812;case_offset=1908},@{ordinal=99;offset=-18558;target=88826;case_offset=1922},@{ordinal=100;offset=-18542;target=88842;case_offset=1938},@{ordinal=101;offset=-18526;target=88858;case_offset=1954},@{ordinal=102;offset=-20030;target=87354;case_offset=450},@{ordinal=103;offset=-18510;target=88874;case_offset=1970},@{ordinal=104;offset=-18480;target=88904;case_offset=2000},@{ordinal=105;offset=-18464;target=88920;case_offset=2016},@{ordinal=106;offset=-18448;target=88936;case_offset=2032},@{ordinal=107;offset=-18430;target=88954;case_offset=2050},@{ordinal=108;offset=-18412;target=88972;case_offset=2068},@{ordinal=109;offset=-18394;target=88990;case_offset=2086},@{ordinal=110;offset=-18376;target=89008;case_offset=2104},@{ordinal=111;offset=-18358;target=89026;case_offset=2122},@{ordinal=112;offset=-18332;target=89052;case_offset=2148},@{ordinal=113;offset=-18316;target=89068;case_offset=2164},@{ordinal=114;offset=-18300;target=89084;case_offset=2180},@{ordinal=115;offset=-18274;target=89110;case_offset=2206},@{ordinal=116;offset=-18258;target=89126;case_offset=2222},@{ordinal=117;offset=-18242;target=89142;case_offset=2238},@{ordinal=118;offset=-18226;target=89158;case_offset=2254},@{ordinal=119;offset=-18210;target=89174;case_offset=2270},@{ordinal=120;offset=-20030;target=87354;case_offset=450},@{ordinal=121;offset=-18196;target=89188;case_offset=2284},@{ordinal=122;offset=-18180;target=89204;case_offset=2300},@{ordinal=123;offset=-18164;target=89220;case_offset=2316},@{ordinal=124;offset=-18148;target=89236;case_offset=2332},@{ordinal=125;offset=-18132;target=89252;case_offset=2348},@{ordinal=126;offset=-18116;target=89268;case_offset=2364},@{ordinal=127;offset=-18100;target=89284;case_offset=2380},@{ordinal=128;offset=-18084;target=89300;case_offset=2396},@{ordinal=129;offset=-18068;target=89316;case_offset=2412},@{ordinal=130;offset=-18052;target=89332;case_offset=2428},@{ordinal=131;offset=-18036;target=89348;case_offset=2444},@{ordinal=132;offset=-18020;target=89364;case_offset=2460},@{ordinal=133;offset=-18004;target=89380;case_offset=2476},@{ordinal=134;offset=-17988;target=89396;case_offset=2492},@{ordinal=135;offset=-17972;target=89412;case_offset=2508},@{ordinal=136;offset=-17946;target=89438;case_offset=2534},@{ordinal=137;offset=-17930;target=89454;case_offset=2550},@{ordinal=138;offset=-17914;target=89470;case_offset=2566},@{ordinal=139;offset=-17900;target=89484;case_offset=2580},@{ordinal=140;offset=-17884;target=89500;case_offset=2596},@{ordinal=141;offset=-17868;target=89516;case_offset=2612},@{ordinal=142;offset=-17852;target=89532;case_offset=2628},@{ordinal=143;offset=-17836;target=89548;case_offset=2644},@{ordinal=144;offset=-17820;target=89564;case_offset=2660},@{ordinal=145;offset=-17788;target=89596;case_offset=2692},@{ordinal=146;offset=-17772;target=89612;case_offset=2708},@{ordinal=147;offset=-17756;target=89628;case_offset=2724},@{ordinal=148;offset=-17740;target=89644;case_offset=2740},@{ordinal=149;offset=-17724;target=89660;case_offset=2756},@{ordinal=150;offset=-17698;target=89686;case_offset=2782},@{ordinal=151;offset=-17682;target=89702;case_offset=2798},@{ordinal=152;offset=-17666;target=89718;case_offset=2814},@{ordinal=153;offset=-17650;target=89734;case_offset=2830},@{ordinal=154;offset=-17634;target=89750;case_offset=2846},@{ordinal=155;offset=-17618;target=89766;case_offset=2862},@{ordinal=156;offset=-20030;target=87354;case_offset=450},@{ordinal=157;offset=-20030;target=87354;case_offset=450},@{ordinal=158;offset=-17602;target=89782;case_offset=2878},@{ordinal=159;offset=-17576;target=89808;case_offset=2904},@{ordinal=160;offset=-20030;target=87354;case_offset=450},@{ordinal=161;offset=-20030;target=87354;case_offset=450},@{ordinal=162;offset=-20030;target=87354;case_offset=450},@{ordinal=163;offset=-20030;target=87354;case_offset=450},@{ordinal=164;offset=-20030;target=87354;case_offset=450},@{ordinal=165;offset=-20030;target=87354;case_offset=450},@{ordinal=166;offset=-20030;target=87354;case_offset=450},@{ordinal=167;offset=-20030;target=87354;case_offset=450},@{ordinal=168;offset=-20030;target=87354;case_offset=450},@{ordinal=169;offset=-17550;target=89834;case_offset=2930},@{ordinal=170;offset=-17524;target=89860;case_offset=2956},@{ordinal=171;offset=-17508;target=89876;case_offset=2972},@{ordinal=172;offset=-17492;target=89892;case_offset=2988},@{ordinal=173;offset=-17476;target=89908;case_offset=3004},@{ordinal=174;offset=-17460;target=89924;case_offset=3020},@{ordinal=175;offset=-20030;target=87354;case_offset=450},@{ordinal=176;offset=-20030;target=87354;case_offset=450},@{ordinal=177;offset=-17446;target=89938;case_offset=3034},@{ordinal=178;offset=-17430;target=89954;case_offset=3050},@{ordinal=179;offset=-17416;target=89968;case_offset=3064},@{ordinal=180;offset=-17398;target=89986;case_offset=3082},@{ordinal=181;offset=-17398;target=89986;case_offset=3082},@{ordinal=182;offset=-17398;target=89986;case_offset=3082},@{ordinal=183;offset=-17398;target=89986;case_offset=3082},@{ordinal=184;offset=-17398;target=89986;case_offset=3082},@{ordinal=185;offset=-17376;target=90008;case_offset=3104},@{ordinal=186;offset=-17360;target=90024;case_offset=3120},@{ordinal=187;offset=-17344;target=90040;case_offset=3136},@{ordinal=188;offset=-17328;target=90056;case_offset=3152},@{ordinal=189;offset=-17312;target=90072;case_offset=3168},@{ordinal=190;offset=-17296;target=90088;case_offset=3184},@{ordinal=191;offset=-17280;target=90104;case_offset=3200},@{ordinal=192;offset=-20030;target=87354;case_offset=450},@{ordinal=193;offset=-20030;target=87354;case_offset=450},@{ordinal=194;offset=-20030;target=87354;case_offset=450},@{ordinal=195;offset=-20030;target=87354;case_offset=450},@{ordinal=196;offset=-20030;target=87354;case_offset=450},@{ordinal=197;offset=-20030;target=87354;case_offset=450},@{ordinal=198;offset=-20030;target=87354;case_offset=450},@{ordinal=199;offset=-17264;target=90120;case_offset=3216},@{ordinal=200;offset=-17264;target=90120;case_offset=3216},@{ordinal=201;offset=-17264;target=90120;case_offset=3216},@{ordinal=202;offset=-17264;target=90120;case_offset=3216},@{ordinal=203;offset=-17264;target=90120;case_offset=3216},@{ordinal=204;offset=-17264;target=90120;case_offset=3216},@{ordinal=205;offset=-17264;target=90120;case_offset=3216},@{ordinal=206;offset=-17264;target=90120;case_offset=3216},@{ordinal=207;offset=-17264;target=90120;case_offset=3216},@{ordinal=208;offset=-17264;target=90120;case_offset=3216},@{ordinal=209;offset=-20030;target=87354;case_offset=450},@{ordinal=210;offset=-20030;target=87354;case_offset=450},@{ordinal=211;offset=-20030;target=87354;case_offset=450},@{ordinal=212;offset=-20030;target=87354;case_offset=450},@{ordinal=213;offset=-20030;target=87354;case_offset=450},@{ordinal=214;offset=-20030;target=87354;case_offset=450},@{ordinal=215;offset=-20030;target=87354;case_offset=450},@{ordinal=216;offset=-20030;target=87354;case_offset=450},@{ordinal=217;offset=-20030;target=87354;case_offset=450},@{ordinal=218;offset=-20030;target=87354;case_offset=450},@{ordinal=219;offset=-20030;target=87354;case_offset=450},@{ordinal=220;offset=-20030;target=87354;case_offset=450},@{ordinal=221;offset=-20030;target=87354;case_offset=450},@{ordinal=222;offset=-20030;target=87354;case_offset=450},@{ordinal=223;offset=-20030;target=87354;case_offset=450},@{ordinal=224;offset=-17242;target=90142;case_offset=3238},@{ordinal=225;offset=-17224;target=90160;case_offset=3256},@{ordinal=226;offset=-17204;target=90180;case_offset=3276},@{ordinal=227;offset=-17184;target=90200;case_offset=3296},@{ordinal=228;offset=-17184;target=90200;case_offset=3296},@{ordinal=229;offset=-17184;target=90200;case_offset=3296},@{ordinal=230;offset=-17184;target=90200;case_offset=3296},@{ordinal=231;offset=-17184;target=90200;case_offset=3296},@{ordinal=232;offset=-17184;target=90200;case_offset=3296},@{ordinal=233;offset=-17184;target=90200;case_offset=3296},@{ordinal=234;offset=-17184;target=90200;case_offset=3296},@{ordinal=235;offset=-17184;target=90200;case_offset=3296},@{ordinal=236;offset=-17184;target=90200;case_offset=3296},@{ordinal=237;offset=-17184;target=90200;case_offset=3296},@{ordinal=238;offset=-17184;target=90200;case_offset=3296},@{ordinal=239;offset=-17184;target=90200;case_offset=3296},@{ordinal=240;offset=-17184;target=90200;case_offset=3296},@{ordinal=241;offset=-17184;target=90200;case_offset=3296},@{ordinal=242;offset=-17184;target=90200;case_offset=3296},@{ordinal=243;offset=-17184;target=90200;case_offset=3296},@{ordinal=244;offset=-17184;target=90200;case_offset=3296},@{ordinal=245;offset=-20030;target=87354;case_offset=450},@{ordinal=246;offset=-17160;target=90224;case_offset=3320},@{ordinal=247;offset=-17134;target=90250;case_offset=3346},@{ordinal=248;offset=-17108;target=90276;case_offset=3372},@{ordinal=249;offset=-17082;target=90302;case_offset=3398},@{ordinal=250;offset=-17054;target=90330;case_offset=3426},@{ordinal=251;offset=-17038;target=90346;case_offset=3442},@{ordinal=252;offset=-17022;target=90362;case_offset=3458});name='tsl9_service_table_1a378';root='tsl9_runtime_unported_15378';root_start=86904})
$serviceDispatchTables=@();$serviceDispatchAllTablesPassed=$true
foreach($t in $serviceDispatchTableSpecs){
 $syms=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $t.name})
 if($syms.Count -ne 1){throw 'Missing unique dispatch table'}
 $ts=$syms[0];$sec=$nativeSections[$ts.index]
 if($ts.type -ne 1 -or ($sec.flags-band7) -ne 2 -or $ts.size -ne $t.bytes -or $ts.value+$ts.size -gt $sec.size){throw 'Invalid readonly dispatch object'}
 $rs=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_runtime_unported_15378'})[0]
 $entries=@()
 foreach($e in $t.entries){
  $at=$ts.value+4*$e.ordinal
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $ts.index -and $_.offset -eq $at})
  $ar=@($rr|Where-Object {$_.type -eq 35});$sr=@($rr|Where-Object {$_.type -eq 39})
  $word=Read-Native32 ($sec.offset+$at);$effective=$null;$recovered=$null;$ok=$false;$a=$null;$b=$null
  if($rr.Count -eq 2 -and $ar.Count -eq 1 -and $sr.Count -eq 1){
   $a=$nativeSymbolLookup[$ar[0].symbol_table.ToString()+':'+$ar[0].symbol_index.ToString()]
   $b=$nativeSymbolLookup[$sr[0].symbol_table.ToString()+':'+$sr[0].symbol_index.ToString()]
   $effective=([long]$word+$a.value+$ar[0].addend-$rs.value-($b.value+$sr[0].addend-$ts.value))-band4294967295
   $recovered=([long]$t.root_start-$t.base+$effective)-band4294967295
   $oracle=[BitConverter]::ToUInt32($irqBytes,$t.base-0x8000+4*$e.ordinal)
   $ok=$a.index -eq $rs.index -and $b.index -eq $ts.index -and $effective -eq $e.case_offset -and $e.target -eq $t.root_start+$e.case_offset -and $recovered -eq $oracle
  }
  if(-not$ok){$serviceDispatchAllTablesPassed=$false}
  $entries+=@([pscustomobject]@{ordinal=$e.ordinal;target=$e.target;case_offset=$e.case_offset;raw_word=$word;effective_case_offset=$effective;recovered_original_word=$recovered;relocations=$rr;add_symbol=$a;subtract_symbol=$b;verified=$ok})
 }
 $serviceDispatchTables+=@([pscustomobject]@{name=$t.name;original_base=$t.base;bytes=$ts.size;section=$ts.index;value=$ts.value;type=$ts.type;entries=$entries})
}
$serviceDispatchReadonly=@($nativeSections|Where-Object {($_.flags-band2) -and -not($_.flags-band4) -and $_.size})
$serviceDispatchReadonlyBytes=($serviceDispatchReadonly|Measure-Object -Property size -Sum).Sum
if($serviceDispatchReadonlyBytes -ne 1441){throw 'Unexpected allocated non-executable data'}
$nativePassed=$nativePassed -and $serviceDispatchAllTablesPassed

# R67: newly admitted startup reader; exact50B, no identity contents or bypass.
$identity67Matches=@($nativeSymbolLookup.Values|Where-Object {$_.name -ceq 'tsl9_runtime_unported_18caa'})
if($identity67Matches.Count -ne 1){throw 'Identity reader symbol'}
$identity67Symbol=$identity67Matches[0];$identity67Section=$nativeSections[$identity67Symbol.index]
$identity67Actual=[byte[]]$nativeBytes[($identity67Section.offset+$identity67Symbol.value)..($identity67Section.offset+$identity67Symbol.value+$identity67Symbol.size-1)]
$identity67Oracle=[byte[]]$irqBytes[(0x18caa-0x8000)..(0x18cdc-0x8000-1)]
function Hash-Identity67Platform([byte[]]$b){[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($b)).ToLowerInvariant()}
if((Hash-Identity67Platform $identity67Oracle) -ne '5ea71cc5060b528919272111556388a084fe65e49474efa62683825e4df2eedf'){throw 'Identity-reader original scope changed'}
$identity67Relocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $identity67Symbol.index})
$identity67Exact=$identity67Symbol.type -eq 2 -and $identity67Symbol.size -eq 50 -and $identity67Symbol.value -eq 0 -and $identity67Section.size -eq 50 -and $identity67Section.flags -eq 6 -and $identity67Relocs.Count -eq 0 -and [Convert]::ToHexString($identity67Actual) -ceq [Convert]::ToHexString($identity67Oracle)
$identityReaderBodies=@([pscustomobject]@{name='tsl9_runtime_unported_18caa';original_va=0x18caa;original_bytes=50;original_instructions=14;native_bytes=$identity67Symbol.size;exact_original_bytes=$identity67Exact;original_sha256=(Hash-Identity67Platform $identity67Oracle);native_sha256=(Hash-Identity67Platform $identity67Actual);relocations=0;numeric_load_addresses=@(0x1ffff7e8,0x1ffff7ec);output_bytes=6;actual_identity_values_read=$false})
$nativePassed=$nativePassed -and $identity67Exact



function Hash-Check68([byte[]]$b){[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($b)).ToLowerInvariant()}
$checkSpecs=ConvertFrom-Json '[{"name":"tsl9_runtime_unported_935c","start":37724,"end":37768,"bytes":44,"instructions":17,"sha256":"165818a297c434e2ca546b964e6944e6ff9f4e5686f7d9c6b54add4ebd27fe72","global":true},{"name":"tsl9_init_check_value_9312","start":37650,"end":37724,"bytes":74,"instructions":31,"sha256":"e7784c1cddcc75b7b2215a2c15b1862a88b90900fe473b49e96075dac90cef9a","global":false},{"name":"tsl9_init_check_identifier_9298","start":37528,"end":37584,"bytes":56,"instructions":22,"sha256":"c68e81ca8b76f4b7ccec0329967a2c991fedd9115392b899c79301ff86f5ccb6","global":false},{"name":"tsl9_init_check_transform_926e","start":37486,"end":37528,"bytes":42,"instructions":17,"sha256":"e4b80c5cd4c8313a390c9480b805ee93063f5d4dd7cb9e9be089788bb6791b85","global":false}]'
$checkCalls=ConvertFrom-Json '[{"from":37724,"pc":37730,"width":4,"type":17,"target":40350,"symbol":"tsl9_internal_config_read_9d9e","defined":true},{"from":37724,"pc":37742,"width":2,"type":45,"target":37650,"symbol":"tsl9_init_check_value_9312","defined":true},{"from":37650,"pc":37662,"width":2,"type":45,"target":37528,"symbol":"tsl9_init_check_identifier_9298","defined":true},{"from":37650,"pc":37694,"width":2,"type":45,"target":37486,"symbol":"tsl9_init_check_transform_926e","defined":true},{"from":37650,"pc":37698,"width":2,"type":45,"target":37486,"symbol":"tsl9_init_check_transform_926e","defined":true},{"from":37650,"pc":37704,"width":2,"type":45,"target":37486,"symbol":"tsl9_init_check_transform_926e","defined":true}]'
$checkOriginal=Join-Path $nativeRoot '../../apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
if((Get-FileHash -LiteralPath $checkOriginal -Algorithm SHA256).Hash.ToLowerInvariant() -ne '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'){throw 'Fixed original identity mismatch'}
$checkCarrier=[IO.File]::ReadAllBytes($checkOriginal)
if($checkCarrier.Length -ne 76800){throw 'Original length'}
foreach($rel in $nativeRelocationRecords){
 $key=$rel.symbol_table.ToString()+':'+$rel.symbol_index.ToString()
 if(-not $nativeSymbolLookup.ContainsKey($key)){throw 'Invalid relocation symbol'}
 $sym=$nativeSymbolLookup[$key];$rel.symbol=$sym.name;$rel.defined=($sym.index -ne 0)
}
$checkBodies=@();$checkCallResults=@()
foreach($spec in $checkSpecs){
 $oracle=[byte[]]$checkCarrier[($spec.start-0x8000)..($spec.end-0x8000-1)]
 if((Hash-Check68 $oracle) -ne $spec.sha256 -or $oracle.Length -ne $spec.bytes){throw 'Admitted original code changed'}
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -ceq $spec.name -and $_.index -ne 0})
 $bodyPassed=$symbols.Count -eq 1;$actual=[byte[]]@();$section=$null;$sym=$null
 if($bodyPassed){
  $sym=$symbols[0];$section=$nativeSections[$sym.index]
  if($sym.size -gt 0){$actual=[byte[]]$nativeBytes[($section.offset+$sym.value)..($section.offset+$sym.value+$sym.size-1)]}
  $bodyPassed=$sym.type -eq 2 -and $sym.binding -eq $(if($spec.global){1}else{0}) -and $sym.visibility -eq 0 -and $sym.value -eq 0 -and $sym.size -eq $spec.bytes -and $section.size -eq $spec.bytes -and $section.flags -eq 6
 }
 $actualNormalized=[byte[]]$actual.Clone();$originalNormalized=[byte[]]$oracle.Clone()
 foreach($call in @($checkCalls|Where-Object {$_.from -eq $spec.start})){
  $relative=[int]($call.pc-$spec.start);$originalWord=0;$actualWord=0
  if($call.width -eq 4){
   $originalWord=[BitConverter]::ToUInt32($oracle,$relative);$mask=[uint32]0x00000fff
   $imm=([int64](($originalWord-shr31)-band1)-shl20)-bor([int64](($originalWord-shr21)-band1023)-shl1)-bor([int64](($originalWord-shr20)-band1)-shl11)-bor([int64](($originalWord-shr12)-band255)-shl12)
   if($imm-band0x100000){$imm-=0x200000}
   $originalTarget=$call.pc+$imm
   $opcodePassed=($originalWord-band0x7f)-eq 0x6f -and (($originalWord-shr7)-band31)-eq 1
  }else{
   $originalWord=[BitConverter]::ToUInt16($oracle,$relative);$mask=[uint32]0xe003
   $imm=([int64](($originalWord-shr12)-band1)-shl11)-bor([int64](($originalWord-shr11)-band1)-shl4)-bor([int64](($originalWord-shr9)-band3)-shl8)-bor([int64](($originalWord-shr8)-band1)-shl10)-bor([int64](($originalWord-shr7)-band1)-shl6)-bor([int64](($originalWord-shr6)-band1)-shl7)-bor([int64](($originalWord-shr3)-band7)-shl1)-bor([int64](($originalWord-shr2)-band1)-shl5)
   if($imm-band0x800){$imm-=0x1000}
   $originalTarget=$call.pc+$imm
   $opcodePassed=($originalWord-band0xe003)-eq 0x2001
  }
  if(-not $opcodePassed -or $originalTarget -ne $call.target){throw 'Original call decode mismatch'}
  $callPassed=$false;$hits=@()
  if($sym){
   $hits=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $sym.index -and $_.offset -eq $sym.value+$relative})
   if($actual.Length -ge $relative+$call.width){
    $actualWord=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$relative)}else{[BitConverter]::ToUInt16($actual,$relative)}
    $maskedOriginal=[BitConverter]::GetBytes([uint32]($originalWord-band$mask))
    $maskedActual=[BitConverter]::GetBytes([uint32]($actualWord-band$mask))
    [Array]::Copy($maskedOriginal,0,$originalNormalized,$relative,[int]$call.width)
    [Array]::Copy($maskedActual,0,$actualNormalized,$relative,[int]$call.width)
    $callPassed=$hits.Count -eq 1 -and $hits[0].type -eq $call.type -and $hits[0].symbol -ceq $call.symbol -and $hits[0].defined -eq $call.defined -and $hits[0].addend -eq 0 -and $actualWord -eq ($originalWord-band$mask)
   }
  }
  $checkCallResults+=@([pscustomobject]@{original_pc=$call.pc;original_target=$originalTarget;bytes=$call.width;type=$call.type;symbol=$call.symbol;defined_expected=$call.defined;passed=$callPassed})
  $bodyPassed=$bodyPassed -and $callPassed
 }
 $normalizedEqual=[Convert]::ToHexString($actualNormalized) -ceq [Convert]::ToHexString($originalNormalized)
 $bodyPassed=$bodyPassed -and $normalizedEqual
 $checkBodies+=@([pscustomobject]@{name=$spec.name;original_va=$spec.start;original_bytes=$spec.bytes;original_instructions=$spec.instructions;native_bytes=$actual.Length;original_sha256=$spec.sha256;normalized_sha256=(Hash-Check68 $originalNormalized);native_normalized_sha256=(Hash-Check68 $actualNormalized);exact_nonrelocation_bytes=$normalizedEqual;passed=$bodyPassed})
}

$nativePassed=$nativePassed -and $checkBodies.Count -eq 4 -and @($checkBodies|Where-Object {-not $_.passed}).Count -eq 0

$startupSpecs=@(@{name='tsl9_runtime_unported_81de';start=33246;bytes=16;calls=@();pairs=@()},@{name='tsl9_runtime_unported_a128';start=41256;bytes=230;calls=@(@{offset=14;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=32;width=4;target=52922;name='tsl9_runtime_unported_ceba';rd=0;defined=$true},@{offset=202;width=4;target=46452;name='tsl9_runtime_unported_b574';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_a212';start=41490;bytes=142;calls=@(@{offset=10;width=4;target=33428;name='tsl9_internal_dispatch_mode_8294';rd=1;defined=$true},@{offset=20;width=4;target=33246;name='tsl9_runtime_unported_81de';rd=1;defined=$true},@{offset=34;width=2;target=41256;name='tsl9_runtime_unported_a128';rd=1;defined=$true},@{offset=42;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=114;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true},@{offset=128;width=4;target=67218;name='tsl9_runtime_unported_10692';rd=0;defined=$true});pairs=@(@{offset=104;lo_offset=108;original_target=40590;symbol='tsl9_runtime_unported_9e8e';addend=0;lo_type=24;defined=$true})},@{name='tsl9_runtime_unported_a886';start=43142;bytes=14;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919761;symbol='__tsl9_feature_state_bed0';addend=1;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ab12';start=43794;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919776;symbol='__tsl9_feature_state_bee0';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_afc0';start=44992;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_b3de';start=46046;bytes=18;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919791;symbol='__tsl9_feature_state_beec';addend=3;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_b574';start=46452;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919820;symbol='__tsl9_feature_state_bf18';addend=-12;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_c1f6';start=49654;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919826;symbol='__tsl9_feature_state_bf18';addend=-6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_cbae';start=52142;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919846;symbol='__tsl9_feature_state_bf24';addend=2;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ceba';start=52922;bytes=32;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919860;symbol='__tsl9_feature_state_bf34';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d006';start=53254;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919876;symbol='__tsl9_feature_state_bf44';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d16e';start=53614;bytes=14;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919896;symbol='__tsl9_feature_state_bf58';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d24c';start=53836;bytes=14;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919899;symbol='__tsl9_feature_state_bf58';addend=3;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f564';start=62820;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919961;symbol='__tsl9_feature_state_bfa4';addend=-11;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f596';start=62870;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919963;symbol='__tsl9_feature_state_bfa4';addend=-9;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f5c8';start=62920;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919966;symbol='__tsl9_feature_state_bfa4';addend=-6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f5fa';start=62970;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919968;symbol='__tsl9_feature_state_bfa4';addend=-4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f848';start=63560;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_f8e0';start=63712;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_f8ec';start=63724;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_13160';start=78176;bytes=666;calls=@(@{offset=24;width=4;target=40350;name='tsl9_internal_config_read_9d9e';rd=1;defined=$true},@{offset=92;width=4;target=37528;name='tsl9_internal_init_check_identifier_9298';rd=1;defined=$true},@{offset=98;width=4;target=53254;name='tsl9_runtime_unported_d006';rd=1;defined=$true},@{offset=170;width=4;target=63712;name='tsl9_runtime_unported_f8e0';rd=1;defined=$true},@{offset=186;width=4;target=44992;name='tsl9_runtime_unported_afc0';rd=1;defined=$true},@{offset=202;width=4;target=63724;name='tsl9_runtime_unported_f8ec';rd=1;defined=$true},@{offset=226;width=4;target=43142;name='tsl9_runtime_unported_a886';rd=1;defined=$true},@{offset=234;width=4;target=53614;name='tsl9_runtime_unported_d16e';rd=1;defined=$true},@{offset=250;width=4;target=53836;name='tsl9_runtime_unported_d24c';rd=1;defined=$true},@{offset=266;width=4;target=98152;name='tsl9_runtime_unported_17f68';rd=1;defined=$true},@{offset=284;width=4;target=98152;name='tsl9_runtime_unported_17f68';rd=1;defined=$true},@{offset=302;width=4;target=46046;name='tsl9_runtime_unported_b3de';rd=1;defined=$true},@{offset=318;width=4;target=49654;name='tsl9_runtime_unported_c1f6';rd=1;defined=$true},@{offset=334;width=4;target=52142;name='tsl9_runtime_unported_cbae';rd=1;defined=$true},@{offset=350;width=4;target=33850;name='tsl9_internal_rf_enabled_843a';rd=1;defined=$true},@{offset=358;width=4;target=62820;name='tsl9_runtime_unported_f564';rd=1;defined=$true},@{offset=374;width=4;target=62920;name='tsl9_runtime_unported_f5c8';rd=1;defined=$true},@{offset=390;width=4;target=62870;name='tsl9_runtime_unported_f596';rd=1;defined=$true},@{offset=406;width=4;target=62970;name='tsl9_runtime_unported_f5fa';rd=1;defined=$true},@{offset=422;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=438;width=4;target=63560;name='tsl9_runtime_unported_f848';rd=1;defined=$true},@{offset=456;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=492;width=4;target=93990;name='tsl9_runtime_unported_16f26';rd=1;defined=$true},@{offset=500;width=4;target=33428;name='tsl9_internal_dispatch_mode_8294';rd=1;defined=$true},@{offset=514;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=524;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=542;width=4;target=33300;name='tsl9_internal_gate_8214';rd=1;defined=$true},@{offset=604;width=4;target=36090;name='tsl9_internal_ble_frame_8cfa';rd=1;defined=$true});pairs=@(@{offset=78;lo_offset=82;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_13b5c';start=80732;bytes=140;calls=@(@{offset=4;width=4;target=78842;name='tsl9_internal_service_events_pending_133fa';rd=1;defined=$true},@{offset=86;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true},@{offset=90;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=122;width=4;target=78176;name='tsl9_runtime_unported_13160';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536922002;symbol='__tsl9_config_records';addend=2;lo_type=24;defined=$false},@{offset=20;lo_offset=24;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false},@{offset=76;lo_offset=80;original_target=78176;symbol='tsl9_runtime_unported_13160';addend=0;lo_type=24;defined=$true})},@{name='tsl9_runtime_unported_168c4';start=92356;bytes=44;calls=@(@{offset=34;width=4;target=91730;name='tsl9_internal_spi_write_16652';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_16b78';start=93048;bytes=124;calls=@(@{offset=50;width=4;target=91658;name='tsl9_internal_spi_byte_1660a';rd=1;defined=$true},@{offset=64;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=76;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=108;width=4;target=91912;name='tsl9_internal_spi_read_16708';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_16bf4';start=93172;bytes=120;calls=@(@{offset=10;width=4;target=93048;name='tsl9_runtime_unported_16b78';rd=1;defined=$true},@{offset=24;width=4;target=91984;name='tsl9_internal_spi_wait_16750';rd=1;defined=$true},@{offset=36;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=50;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=64;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=72;width=4;target=92356;name='tsl9_runtime_unported_168c4';rd=1;defined=$true},@{offset=80;width=4;target=92356;name='tsl9_runtime_unported_168c4';rd=1;defined=$true},@{offset=92;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true},@{offset=104;width=4;target=92068;name='tsl9_internal_spi_write_reg_167a4';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_16c6c';start=93292;bytes=182;calls=@(@{offset=56;width=4;target=93172;name='tsl9_runtime_unported_16bf4';rd=1;defined=$true},@{offset=64;width=4;target=93000;name='tsl9_internal_mode_channel_mask_16b48';rd=1;defined=$true},@{offset=108;width=4;target=93172;name='tsl9_runtime_unported_16bf4';rd=1;defined=$true},@{offset=116;width=4;target=93000;name='tsl9_internal_mode_channel_mask_16b48';rd=1;defined=$true},@{offset=134;width=4;target=93172;name='tsl9_runtime_unported_16bf4';rd=1;defined=$true},@{offset=142;width=4;target=93172;name='tsl9_runtime_unported_16bf4';rd=1;defined=$true},@{offset=148;width=4;target=39630;name='tsl9_internal_sgpio_idle_9ace';rd=1;defined=$true},@{offset=154;width=4;target=76060;name='tsl9_runtime_unported_1291c';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_16f26';start=93990;bytes=36;calls=@();pairs=@()},@{name='tsl9_runtime_unported_170e2';start=94434;bytes=148;calls=@(@{offset=16;width=4;target=94026;name='tsl9_internal_rf_schedule_16f4a';rd=1;defined=$true},@{offset=44;width=4;target=33428;name='tsl9_internal_dispatch_mode_8294';rd=1;defined=$true},@{offset=70;width=4;target=41490;name='tsl9_runtime_unported_a212';rd=1;defined=$true},@{offset=112;width=4;target=94280;name='tsl9_internal_rf_control_17048';rd=1;defined=$true},@{offset=122;width=4;target=43794;name='tsl9_runtime_unported_ab12';rd=1;defined=$true},@{offset=138;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_17f68';start=98152;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536922396;symbol='__tsl9_feature_state_c91c';addend=0;lo_type=24;defined=$false})})
$startupBodies=@();$startupAllPassed=$true
foreach($expected in $startupSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$startupAllPassed=$false}
 $startupBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $startupAllPassed

$accessorSpecs=@(@{name='tsl9_runtime_unported_81f8';start=33272;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919785;symbol='__tsl9_feature_state_beec';addend=-3;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_9e8e';start=40590;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_a894';start=43156;bytes=70;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919769;symbol='__tsl9_feature_state_bee0';addend=-7;lo_type=24;defined=$false},@{offset=8;lo_offset=12;original_target=536919768;symbol='__tsl9_feature_state_bed0';addend=8;lo_type=24;defined=$false},@{offset=36;lo_offset=40;original_target=536919771;symbol='__tsl9_feature_state_bee0';addend=-5;lo_type=24;defined=$false},@{offset=50;lo_offset=54;original_target=536919770;symbol='__tsl9_feature_state_bee0';addend=-6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_a8da';start=43226;bytes=34;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919766;symbol='__tsl9_feature_state_bed0';addend=6;lo_type=24;defined=$false},@{offset=10;lo_offset=14;original_target=536919767;symbol='__tsl9_feature_state_bed0';addend=7;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_aafe';start=43774;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919783;symbol='__tsl9_feature_state_beec';addend=-5;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ab08';start=43784;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919782;symbol='__tsl9_feature_state_bee0';addend=6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_aea4';start=44708;bytes=50;calls=@(@{offset=4;width=4;target=43142;name='tsl9_runtime_unported_a886';rd=1;defined=$true});pairs=@(@{offset=12;lo_offset=16;original_target=536919776;symbol='__tsl9_feature_state_bee0';addend=0;lo_type=24;defined=$false},@{offset=24;lo_offset=28;original_target=536919784;symbol='__tsl9_feature_state_beec';addend=-4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_b228';start=45608;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919798;symbol='__tsl9_feature_state_befc';addend=-6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_b232';start=45618;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919796;symbol='__tsl9_feature_state_beec';addend=8;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_b23c';start=45628;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919802;symbol='__tsl9_feature_state_befc';addend=-2;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_b246';start=45638;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919800;symbol='__tsl9_feature_state_befc';addend=-4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_c2fe';start=49918;bytes=16;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919832;symbol='__tsl9_feature_state_bf18';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_cea6';start=52902;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919873;symbol='__tsl9_feature_state_bf44';addend=-3;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ceb0';start=52912;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919872;symbol='__tsl9_feature_state_bf44';addend=-4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_cfee';start=53230;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_d17c';start=53628;bytes=26;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919904;symbol='__tsl9_feature_state_bf64';addend=-4;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536919896;symbol='__tsl9_feature_state_bf58';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d2a6';start=53926;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919900;symbol='__tsl9_feature_state_bf58';addend=4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d31a';start=54042;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919902;symbol='__tsl9_feature_state_bf58';addend=6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d388';start=54152;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919905;symbol='__tsl9_feature_state_bf64';addend=-3;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d392';start=54162;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919906;symbol='__tsl9_feature_state_bf64';addend=-2;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_d5de';start=54750;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_dd0c';start=56588;bytes=30;calls=@(@{offset=24;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536919932;symbol='__tsl9_feature_state_bf80';addend=-4;lo_type=24;defined=$false},@{offset=16;lo_offset=20;original_target=54938;symbol='tsl9_runtime_unported_d69a';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_dd6c';start=56684;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919908;symbol='__tsl9_feature_state_bf64';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_dec2';start=57026;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919909;symbol='__tsl9_feature_state_bf64';addend=1;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_dee2';start=57058;bytes=76;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919910;symbol='__tsl9_feature_state_bf64';addend=2;lo_type=24;defined=$false},@{offset=10;lo_offset=14;original_target=536919912;symbol='__tsl9_feature_state_bf64';addend=4;lo_type=24;defined=$false},@{offset=32;lo_offset=36;original_target=536919911;symbol='__tsl9_feature_state_bf64';addend=3;lo_type=24;defined=$false},@{offset=52;lo_offset=56;original_target=536919913;symbol='__tsl9_feature_state_bf64';addend=5;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ebbc';start=60348;bytes=52;calls=@();pairs=@()},@{name='tsl9_runtime_unported_f076';start=61558;bytes=594;calls=@(@{offset=368;width=4;target=52912;name='tsl9_runtime_unported_ceb0';rd=1;defined=$true},@{offset=424;width=4;target=56588;name='tsl9_runtime_unported_dd0c';rd=1;defined=$true},@{offset=540;width=4;target=75876;name='tsl9_runtime_unported_12864';rd=0;defined=$true},@{offset=162;width=4;target=52912;name='tsl9_runtime_unported_ceb0';rd=1;defined=$true});pairs=@(@{offset=12;lo_offset=16;original_target=536919961;symbol='__tsl9_feature_state_bfa4';addend=-11;lo_type=24;defined=$false},@{offset=24;lo_offset=28;original_target=536919948;symbol='__tsl9_feature_state_bf8c';addend=0;lo_type=24;defined=$false},@{offset=58;lo_offset=62;original_target=536919955;symbol='__tsl9_feature_state_bf8c';addend=7;lo_type=24;defined=$false},@{offset=82;lo_offset=86;original_target=536919963;symbol='__tsl9_feature_state_bfa4';addend=-9;lo_type=24;defined=$false},@{offset=118;lo_offset=122;original_target=536919966;symbol='__tsl9_feature_state_bfa4';addend=-6;lo_type=24;defined=$false},@{offset=134;lo_offset=138;original_target=536919959;symbol='__tsl9_feature_state_bf8c';addend=11;lo_type=24;defined=$false},@{offset=186;lo_offset=190;original_target=536919956;symbol='__tsl9_feature_state_bf8c';addend=8;lo_type=24;defined=$false},@{offset=212;lo_offset=216;original_target=536919958;symbol='__tsl9_feature_state_bf8c';addend=10;lo_type=24;defined=$false},@{offset=222;lo_offset=226;original_target=536919958;symbol='__tsl9_feature_state_bf8c';addend=10;lo_type=25;defined=$false},@{offset=244;lo_offset=248;original_target=536919957;symbol='__tsl9_feature_state_bf8c';addend=9;lo_type=24;defined=$false},@{offset=254;lo_offset=258;original_target=536919957;symbol='__tsl9_feature_state_bf8c';addend=9;lo_type=25;defined=$false},@{offset=276;lo_offset=280;original_target=536919950;symbol='__tsl9_feature_state_bf8c';addend=2;lo_type=24;defined=$false},@{offset=304;lo_offset=308;original_target=536919950;symbol='__tsl9_feature_state_bf8c';addend=2;lo_type=25;defined=$false},@{offset=312;lo_offset=316;original_target=536919948;symbol='__tsl9_feature_state_bf8c';addend=0;lo_type=24;defined=$false},@{offset=322;lo_offset=326;original_target=536919948;symbol='__tsl9_feature_state_bf8c';addend=0;lo_type=25;defined=$false},@{offset=348;lo_offset=352;original_target=536919952;symbol='__tsl9_feature_state_bf8c';addend=4;lo_type=24;defined=$false},@{offset=356;lo_offset=360;original_target=536919951;symbol='__tsl9_feature_state_bf8c';addend=3;lo_type=24;defined=$false},@{offset=404;lo_offset=408;original_target=536919949;symbol='__tsl9_feature_state_bf8c';addend=1;lo_type=24;defined=$false},@{offset=452;lo_offset=456;original_target=536919949;symbol='__tsl9_feature_state_bf8c';addend=1;lo_type=25;defined=$false},@{offset=460;lo_offset=464;original_target=536919954;symbol='__tsl9_feature_state_bf8c';addend=6;lo_type=24;defined=$false},@{offset=544;lo_offset=548;original_target=536919968;symbol='__tsl9_feature_state_bfa4';addend=-4;lo_type=24;defined=$false},@{offset=560;lo_offset=564;original_target=536919960;symbol='__tsl9_feature_state_bf8c';addend=12;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f332';start=62258;bytes=82;calls=@(@{offset=32;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=1;defined=$true},@{offset=46;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=0;defined=$true},@{offset=64;width=4;target=61558;name='tsl9_runtime_unported_f076';rd=1;defined=$true},@{offset=76;width=4;target=37006;name='tsl9_internal_scheduler_cancel_908e';rd=1;defined=$true});pairs=@(@{offset=52;lo_offset=56;original_target=536920524;symbol='__tsl9_can_aux_state';addend=24;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f4e4';start=62692;bytes=12;calls=@();pairs=@(@{offset=2;lo_offset=6;original_target=536919954;symbol='__tsl9_feature_state_bf8c';addend=6;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_f4f0';start=62704;bytes=32;calls=@(@{offset=28;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=536919954;symbol='__tsl9_feature_state_bf8c';addend=6;lo_type=25;defined=$false},@{offset=20;lo_offset=24;original_target=61312;symbol='tsl9_runtime_unported_ef80';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f510';start=62736;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919953;symbol='__tsl9_feature_state_bf8c';addend=5;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f526';start=62758;bytes=12;calls=@(@{offset=8;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=0;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536919956;symbol='__tsl9_feature_state_bf8c';addend=8;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_f532';start=62770;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919956;symbol='__tsl9_feature_state_bf8c';addend=8;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f53c';start=62780;bytes=40;calls=@(@{offset=36;width=4;target=62258;name='tsl9_runtime_unported_f332';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=62340;symbol='tsl9_runtime_unported_f384';addend=0;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536919963;symbol='__tsl9_feature_state_bfa4';addend=-9;lo_type=24;defined=$false},@{offset=20;lo_offset=24;original_target=536919961;symbol='__tsl9_feature_state_bfa4';addend=-11;lo_type=24;defined=$false},@{offset=28;lo_offset=32;original_target=536919965;symbol='__tsl9_feature_state_bfa4';addend=-7;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f56e';start=62830;bytes=40;calls=@(@{offset=36;width=4;target=62258;name='tsl9_runtime_unported_f332';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=62340;symbol='tsl9_runtime_unported_f384';addend=0;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536919961;symbol='__tsl9_feature_state_bfa4';addend=-11;lo_type=24;defined=$false},@{offset=20;lo_offset=24;original_target=536919963;symbol='__tsl9_feature_state_bfa4';addend=-9;lo_type=24;defined=$false},@{offset=28;lo_offset=32;original_target=536919965;symbol='__tsl9_feature_state_bfa4';addend=-7;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f5a0';start=62880;bytes=40;calls=@(@{offset=36;width=4;target=62258;name='tsl9_runtime_unported_f332';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=62508;symbol='tsl9_runtime_unported_f42c';addend=0;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536919968;symbol='__tsl9_feature_state_bfa4';addend=-4;lo_type=24;defined=$false},@{offset=20;lo_offset=24;original_target=536919966;symbol='__tsl9_feature_state_bfa4';addend=-6;lo_type=24;defined=$false},@{offset=28;lo_offset=32;original_target=536919970;symbol='__tsl9_feature_state_bfa4';addend=-2;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f5d2';start=62930;bytes=40;calls=@(@{offset=36;width=4;target=62258;name='tsl9_runtime_unported_f332';rd=0;defined=$true});pairs=@(@{offset=4;lo_offset=8;original_target=62508;symbol='tsl9_runtime_unported_f42c';addend=0;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536919966;symbol='__tsl9_feature_state_bfa4';addend=-6;lo_type=24;defined=$false},@{offset=20;lo_offset=24;original_target=536919968;symbol='__tsl9_feature_state_bfa4';addend=-4;lo_type=24;defined=$false},@{offset=28;lo_offset=32;original_target=536919970;symbol='__tsl9_feature_state_bfa4';addend=-2;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f604';start=62980;bytes=60;calls=@(@{offset=30;width=4;target=61558;name='tsl9_runtime_unported_f076';rd=1;defined=$true},@{offset=46;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536919960;symbol='__tsl9_feature_state_bf8c';addend=12;lo_type=25;defined=$false},@{offset=20;lo_offset=24;original_target=536920524;symbol='__tsl9_can_aux_state';addend=24;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f640';start=63040;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919960;symbol='__tsl9_feature_state_bf8c';addend=12;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f64a';start=63050;bytes=60;calls=@(@{offset=30;width=4;target=61558;name='tsl9_runtime_unported_f076';rd=1;defined=$true},@{offset=46;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=0;defined=$true});pairs=@(@{offset=10;lo_offset=14;original_target=536919959;symbol='__tsl9_feature_state_bf8c';addend=11;lo_type=25;defined=$false},@{offset=20;lo_offset=24;original_target=536920524;symbol='__tsl9_can_aux_state';addend=24;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f686';start=63110;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919959;symbol='__tsl9_feature_state_bf8c';addend=11;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f690';start=63120;bytes=16;calls=@();pairs=@(@{offset=6;lo_offset=10;original_target=536919950;symbol='__tsl9_feature_state_bf8c';addend=2;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_f6a0';start=63136;bytes=20;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536920509;symbol='__tsl9_can_aux_state';addend=9;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f6b4';start=63156;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919952;symbol='__tsl9_feature_state_bf8c';addend=4;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_f6be';start=63166;bytes=14;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919952;symbol='__tsl9_feature_state_bf8c';addend=4;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f6cc';start=63180;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919949;symbol='__tsl9_feature_state_bf8c';addend=1;lo_type=25;defined=$false})},@{name='tsl9_runtime_unported_f6d6';start=63190;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919971;symbol='__tsl9_feature_state_bfa4';addend=-1;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f714';start=63252;bytes=286;calls=@(@{offset=36;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=1;defined=$true},@{offset=40;width=4;target=80482;name='tsl9_runtime_unported_13a62';rd=1;defined=$true},@{offset=212;width=4;target=60348;name='tsl9_runtime_unported_ebbc';rd=1;defined=$true},@{offset=234;width=4;target=75876;name='tsl9_runtime_unported_12864';rd=0;defined=$true});pairs=@(@{offset=106;lo_offset=110;original_target=108496;symbol='__tsl9_const_1a7d0';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_f832';start=63538;bytes=22;calls=@(@{offset=8;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=1;defined=$true},@{offset=18;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f84e';start=63566;bytes=12;calls=@();pairs=@()},@{name='tsl9_runtime_unported_f85a';start=63578;bytes=72;calls=@(@{offset=10;width=4;target=52912;name='tsl9_runtime_unported_ceb0';rd=1;defined=$true},@{offset=36;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=1;defined=$true},@{offset=48;width=4;target=80732;name='tsl9_runtime_unported_13b5c';rd=0;defined=$true},@{offset=66;width=4;target=38118;name='tsl9_event_reference_94e6';rd=1;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f8da';start=63706;bytes=6;calls=@(@{offset=2;width=4;target=63578;name='tsl9_runtime_unported_f85a';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f8e6';start=63718;bytes=6;calls=@(@{offset=2;width=4;target=63578;name='tsl9_runtime_unported_f85a';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f918';start=63768;bytes=26;calls=@(@{offset=22;width=2;target=64546;name='tsl9_runtime_unported_fc22';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f932';start=63794;bytes=106;calls=@(@{offset=68;width=4;target=75876;name='tsl9_runtime_unported_12864';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f99c';start=63900;bytes=12;calls=@(@{offset=8;width=4;target=38768;name='tsl9_internal_timer_mode_9770';rd=0;defined=$true});pairs=@()},@{name='tsl9_runtime_unported_f9a8';start=63912;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_fc22';start=64546;bytes=54;calls=@();pairs=@(@{offset=28;lo_offset=32;original_target=536920659;symbol='__tsl9_can_status_record';addend=-57;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ff3c';start=65340;bytes=12;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919972;symbol='__tsl9_feature_state_bfa4';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ff7a';start=65402;bytes=14;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919972;symbol='__tsl9_feature_state_bfa4';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ffa8';start=65448;bytes=10;calls=@();pairs=@(@{offset=0;lo_offset=4;original_target=536919982;symbol='__tsl9_state_bfb4';addend=-6;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_ffe2';start=65506;bytes=40;calls=@();pairs=@(@{offset=20;lo_offset=24;original_target=536919972;symbol='__tsl9_feature_state_bfa4';addend=0;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_10280';start=66176;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_10286';start=66182;bytes=6;calls=@();pairs=@()},@{name='tsl9_runtime_unported_135d4';start=79316;bytes=908;calls=@(@{offset=40;width=4;target=66176;name='tsl9_runtime_unported_10280';rd=1;defined=$true},@{offset=66;width=4;target=52912;name='tsl9_runtime_unported_ceb0';rd=1;defined=$true},@{offset=90;width=4;target=43226;name='tsl9_runtime_unported_a8da';rd=1;defined=$true},@{offset=114;width=4;target=44708;name='tsl9_runtime_unported_aea4';rd=1;defined=$true},@{offset=136;width=4;target=57058;name='tsl9_runtime_unported_dee2';rd=1;defined=$true},@{offset=160;width=4;target=43156;name='tsl9_runtime_unported_a894';rd=1;defined=$true},@{offset=176;width=4;target=54152;name='tsl9_runtime_unported_d388';rd=1;defined=$true},@{offset=202;width=4;target=65448;name='tsl9_runtime_unported_ffa8';rd=1;defined=$true},@{offset=218;width=4;target=62736;name='tsl9_runtime_unported_f510';rd=1;defined=$true},@{offset=234;width=4;target=56684;name='tsl9_runtime_unported_dd6c';rd=1;defined=$true},@{offset=272;width=4;target=63560;name='tsl9_runtime_unported_f848';rd=1;defined=$true},@{offset=290;width=4;target=49918;name='tsl9_runtime_unported_c2fe';rd=1;defined=$true},@{offset=308;width=4;target=57026;name='tsl9_runtime_unported_dec2';rd=1;defined=$true},@{offset=328;width=4;target=65340;name='tsl9_runtime_unported_ff3c';rd=1;defined=$true},@{offset=348;width=4;target=53230;name='tsl9_runtime_unported_cfee';rd=1;defined=$true},@{offset=360;width=4;target=52902;name='tsl9_runtime_unported_cea6';rd=1;defined=$true},@{offset=370;width=4;target=65506;name='tsl9_runtime_unported_ffe2';rd=1;defined=$true},@{offset=400;width=4;target=65506;name='tsl9_runtime_unported_ffe2';rd=1;defined=$true},@{offset=426;width=4;target=65402;name='tsl9_runtime_unported_ff7a';rd=1;defined=$true},@{offset=466;width=4;target=53628;name='tsl9_runtime_unported_d17c';rd=1;defined=$true},@{offset=490;width=4;target=66182;name='tsl9_runtime_unported_10286';rd=1;defined=$true},@{offset=516;width=4;target=33272;name='tsl9_runtime_unported_81f8';rd=1;defined=$true},@{offset=540;width=4;target=54750;name='tsl9_runtime_unported_d5de';rd=1;defined=$true},@{offset=554;width=4;target=45628;name='tsl9_runtime_unported_b23c';rd=1;defined=$true},@{offset=578;width=4;target=45638;name='tsl9_runtime_unported_b246';rd=1;defined=$true},@{offset=622;width=4;target=45608;name='tsl9_runtime_unported_b228';rd=1;defined=$true},@{offset=652;width=4;target=45618;name='tsl9_runtime_unported_b232';rd=1;defined=$true},@{offset=660;width=4;target=54042;name='tsl9_runtime_unported_d31a';rd=1;defined=$true},@{offset=706;width=4;target=53926;name='tsl9_runtime_unported_d2a6';rd=1;defined=$true},@{offset=730;width=4;target=54162;name='tsl9_runtime_unported_d392';rd=1;defined=$true},@{offset=774;width=4;target=43774;name='tsl9_runtime_unported_aafe';rd=1;defined=$true},@{offset=816;width=4;target=43784;name='tsl9_runtime_unported_ab08';rd=1;defined=$true},@{offset=880;width=4;target=36090;name='tsl9_internal_ble_frame_8cfa';rd=1;defined=$true});pairs=@(@{offset=0;lo_offset=4;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false},@{offset=50;lo_offset=54;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false},@{offset=244;lo_offset=248;original_target=536920648;symbol='__tsl9_can_status_record';addend=-68;lo_type=24;defined=$false})},@{name='tsl9_runtime_unported_13a62';start=80482;bytes=142;calls=@(@{offset=80;width=4;target=33200;name='tsl9_internal_periph_clock_81b0';rd=1;defined=$true},@{offset=112;width=4;target=79316;name='tsl9_runtime_unported_135d4';rd=0;defined=$true},@{offset=136;width=4;target=37122;name='tsl9_internal_scheduler_register_9102';rd=0;defined=$true});pairs=@(@{offset=2;lo_offset=6;original_target=536922002;symbol='__tsl9_config_records';addend=2;lo_type=24;defined=$false},@{offset=12;lo_offset=16;original_target=536922000;symbol='__tsl9_config_records';addend=0;lo_type=24;defined=$false},@{offset=126;lo_offset=130;original_target=79316;symbol='tsl9_runtime_unported_135d4';addend=0;lo_type=24;defined=$true})})
$accessorBodies=@();$accessorAllPassed=$true
foreach($expected in $accessorSpecs){
 $symbols=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $expected.name})
 if($symbols.Count -ne 1){throw 'Missing unique peripheral function'}
 $symbol=$symbols[0];$section=$nativeSections[$symbol.index]
 if($symbol.type -ne 2 -or ($section.flags-band7) -ne 6 -or $symbol.value+$symbol.size -gt $section.size){throw 'Invalid peripheral function range'}
 $actual=[byte[]]::new($symbol.size);[Array]::Copy($nativeBytes,$section.offset+$symbol.value,$actual,0,$symbol.size)
 $original=[byte[]]::new($expected.bytes);[Array]::Copy($irqBytes,$expected.start-0x8000,$original,0,$expected.bytes)
 $sameLength=$actual.Length -eq $original.Length;$match=$sameLength;$jumpChecks=@();$pairChecks=@()
 foreach($call in $expected.calls){
  $sourceValue=if($call.width -eq 4){[BitConverter]::ToUInt32($original,$call.offset)}else{[BitConverter]::ToUInt16($original,$call.offset)}
  if($call.width -eq 4){
   if(($sourceValue-band0xfff) -ne (0x6f+128*$call.rd)){throw 'Original JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr31)-band1)*0x100000+(($sourceValue-shr21)-band0x3ff)*2+(($sourceValue-shr20)-band1)*0x800+(($sourceValue-shr12)-band255)*0x1000
   if($imm-band0x100000){$imm-=0x200000};$mask=0xfff;$relocType=17
  }else{
   $compressedOpcode=if($call.rd -eq 0){0xa001}else{0x2001}
   if(($sourceValue-band0xe003) -ne $compressedOpcode){throw 'Original RV32 C.J/C.JAL rd oracle mismatch'}
   $imm=(($sourceValue-shr12)-band1)*2048+(($sourceValue-shr11)-band1)*16+(($sourceValue-shr9)-band3)*256+(($sourceValue-shr8)-band1)*1024+(($sourceValue-shr7)-band1)*64+(($sourceValue-shr6)-band1)*128+(($sourceValue-shr3)-band7)*2+(($sourceValue-shr2)-band1)*32
   if($imm-band2048){$imm-=4096};$mask=0xe003;$relocType=45
  }
  if($expected.start+$call.offset+$imm -ne $call.target){throw 'Original direct call oracle mismatch'}
  $rr=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$call.offset})
  $ok=$false
  if($sameLength -and $rr.Count -eq 1){
   $actualValue=if($call.width -eq 4){[BitConverter]::ToUInt32($actual,$call.offset)}else{[BitConverter]::ToUInt16($actual,$call.offset)}
   $targets=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $call.name})
   if($targets.Count -eq 1){
    $rs=$nativeSymbolLookup[$rr[0].symbol_table.ToString()+':'+$rr[0].symbol_index.ToString()]
    $targetOk=if($call.defined){$targets[0].index -ne 0 -and $rs.index -eq $targets[0].index -and $rs.value -eq $targets[0].value}else{$targets[0].index -eq 0 -and $rs.index -eq 0 -and $rs.name -eq $call.name}
    $ok=$rr[0].type -eq $relocType -and $rr[0].addend -eq 0 -and $targetOk -and ($actualValue-band$mask) -eq ($sourceValue-band$mask)
   }
   if($call.width -eq 4){
    [BitConverter]::GetBytes([uint32]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint32]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }else{
    [BitConverter]::GetBytes([uint16]($actualValue-band$mask)).CopyTo($actual,$call.offset);[BitConverter]::GetBytes([uint16]($sourceValue-band$mask)).CopyTo($original,$call.offset)
   }
  }
  if(-not$ok){$match=$false}
  $jumpChecks+=@([pscustomobject]@{offset=$call.offset;original_target=$call.target;symbol=$call.name;bytes=$call.width;relocation_type=$relocType;verified=$ok})
 }
 foreach($pair in $expected.pairs){
  $hi=[BitConverter]::ToUInt32($original,$pair.offset);$lo=[BitConverter]::ToUInt32($original,$pair.lo_offset)
  if(($hi-band127) -ne 0x17 -or (($hi-shr7)-band31) -ne (($lo-shr15)-band31)){throw 'Original AUIPC/base register oracle mismatch'}
  $upper=[long]($hi-band4294963200);if($upper-ge2147483648){$upper-=4294967296}
  if($pair.lo_type -eq 25){
   if(($lo-band127) -ne 0x23){throw 'Original low must be S form'}
   $lower=(($lo-shr25)-band127)*32+(($lo-shr7)-band31);$loMask=0x01fff07f
  }else{
   if(($lo-band127) -notin @(0x03,0x13)){throw 'Original low must be load/addi I form'}
   $lower=($lo-shr20)-band4095;$loMask=0xfffff
  }
  if($lower-band2048){$lower-=4096}
  $address=($expected.start+$pair.offset+$upper+$lower)-band4294967295
  if($address -ne $pair.original_target){throw 'Original PC-relative address oracle mismatch'}
  $hiRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.offset})
  $loRel=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -eq $symbol.value+$pair.lo_offset})
  $ok=$false
  if($sameLength -and $hiRel.Count -eq 1 -and $loRel.Count -eq 1){
   $ah=[BitConverter]::ToUInt32($actual,$pair.offset);$al=[BitConverter]::ToUInt32($actual,$pair.lo_offset)
   $anchor=$nativeSymbolLookup[$loRel[0].symbol_table.ToString()+':'+$loRel[0].symbol_index.ToString()]
   $hs=$nativeSymbolLookup[$hiRel[0].symbol_table.ToString()+':'+$hiRel[0].symbol_index.ToString()]
   if($pair.defined){
    $dest=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq $pair.symbol})
    $hiOk=$dest.Count -eq 1 -and $dest[0].index -ne 0 -and $hs.index -eq $dest[0].index -and $hs.value+$hiRel[0].addend -eq $dest[0].value+$pair.addend
   }else{$hiOk=-not $hiRel[0].defined -and $hiRel[0].symbol -eq $pair.symbol -and $hiRel[0].addend -eq $pair.addend}
   $ok=$hiRel[0].type -eq 23 -and $hiOk -and $loRel[0].type -eq $pair.lo_type -and $loRel[0].addend -eq 0 -and $anchor.index -eq $symbol.index -and $anchor.value -eq $symbol.value+$pair.offset -and ($ah-band0xfff) -eq ($hi-band0xfff) -and ($al-band$loMask) -eq ($lo-band$loMask)
   [BitConverter]::GetBytes([uint32]($ah-band0xfff)).CopyTo($actual,$pair.offset);[BitConverter]::GetBytes([uint32]($hi-band0xfff)).CopyTo($original,$pair.offset)
   [BitConverter]::GetBytes([uint32]($al-band$loMask)).CopyTo($actual,$pair.lo_offset);[BitConverter]::GetBytes([uint32]($lo-band$loMask)).CopyTo($original,$pair.lo_offset)
  }
  if(-not$ok){$match=$false}
  $pairChecks+=@([pscustomobject]@{hi_offset=$pair.offset;lo_offset=$pair.lo_offset;original_target=$pair.original_target;symbol=$pair.symbol;addend=$pair.addend;hi_type=23;lo_type=$pair.lo_type;anchor_verified=$ok})
 }
 $actualHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($actual)).ToLowerInvariant()
 $originalHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($original)).ToLowerInvariant()
 $bodyRelocs=@($nativeRelocationRecords|Where-Object {$_.target_section -eq $symbol.index -and $_.offset -ge $symbol.value -and $_.offset -lt $symbol.value+$symbol.size}).Count
 $match=$match -and $actualHash -eq $originalHash -and $bodyRelocs -eq @($expected.calls).Count+2*@($expected.pairs).Count
 if(-not$match){$accessorAllPassed=$false}
 $accessorBodies+=@([pscustomobject]@{name=$expected.name;original_va=$expected.start;expected_bytes=$expected.bytes;actual_bytes=$symbol.size;nonrelocated_bytes_identical=$match;original_normalized_sha256=$originalHash;compiled_normalized_sha256=$actualHash;symbolic_jumps=$jumpChecks;pc_relative_pairs=$pairChecks})
}
$nativePassed=$nativePassed -and $accessorAllPassed

[pscustomobject]@{suite=$nativeMode;accessor_bodies=$accessorBodies;accessor_symbolic_jumps=71;accessor_pc_relative_pairs=101;startup_bodies=$startupBodies;startup_symbolic_jumps=69;startup_pc_relative_pairs=20;passed=$nativePassed;init_check_bodies=$checkBodies;init_check_calls=$checkCallResults;init_check_original_code_bytes=216;init_check_original_instructions=87;init_check_ROM_semantics_verified=$false;false_outcome_bypassed=$false;identity_reader_bodies=$identityReaderBodies;reset_fidelity_bodies=$resetFidelityBodies;legacy_reset_in_platform=$false;system_clock_bodies=$systemClockBodies;legacy_clock_model_in_platform=$false;service_dispatch_bodies=$serviceDispatchBodies;service_dispatch_symbolic_jumps=207;service_dispatch_pc_relative_pairs=3;service_dispatch_tables=$serviceDispatchTables;service_dispatch_readonly_table_bytes=1012;service_dispatch_table_relocations=506;ble_dependency_bodies=$bleDependencyBodies;ble_dependency_symbolic_jumps=3;ble_dependency_pc_relative_pairs=2;ble_helpers_bodies=$bleHelpersBodies;ble_helpers_symbolic_jumps=15;ble_helpers_pc_relative_pairs=28;ble_event_bodies=$bleEventBodies;ble_event_symbolic_jumps=15;ble_event_pc_relative_pairs=46;hal_callback_bodies=$halCallbackBodies;hal_callback_symbolic_jumps=@($halCallbackBodies|ForEach-Object {$_.symbolic_jumps}).Count;hal_callback_pc_relative_pairs=0;hal_init_bodies=$halInitBodies;hal_init_symbolic_jumps=@($halInitBodies|ForEach-Object {$_.symbolic_jumps}).Count;hal_init_pc_relative_pairs=@($halInitBodies|ForEach-Object {$_.pc_relative_pairs}).Count;queue_callback_bodies=$queueCallbackBodies;queue_callback_symbolic_jumps=4;queue_callback_pc_relative_pairs=2;service_event_bodies=$serviceEventBodies;service_event_symbolic_jumps=12;service_event_pc_relative_pairs=22;mode_bodies=$modeBodies;mode_tables=$modeTables;mode_symbolic_jumps=30;mode_pc_relative_pairs=9;mode_table_relocations=14;control_bodies=$controlBodies;control_symbolic_jumps=8;control_pc_relative_pairs=8;dispatch_bodies=$dispatchBodies;dispatch_tables=$dispatchTables;dispatch_symbolic_jumps=79;dispatch_pc_relative_pairs=6;dispatch_readonly_table_bytes=60;dispatch_table_relocations=30;bridge_frame_bodies=$bridgeFrameBodies;bridge_frame_symbolic_jumps=1;bridge_frame_pc_relative_pairs=2;feature_init_bodies=$featureInitBodies;feature_init_symbolic_jumps=27;feature_init_pc_relative_pairs=16;settings_load_bodies=$settingsLoadBodies;settings_load_symbolic_jumps=18;settings_load_pc_relative_pairs=26;can_filters_bodies=$canFilterBodies;can_filters_symbolic_jumps=9;can_filters_pc_relative_pairs=0;rf_timer_bodies=$rfTimerBodies;rf_timer_symbolic_jumps=17;rf_timer_pc_relative_pairs=14;bus_init_bodies=$busInitBodies;bus_init_symbolic_jumps=17;bus_init_pc_relative_pairs=3;tx_bodies=$txBodies;tx_symbolic_jumps=35;tx_pc_relative_pairs=1;queue_bodies=$queueBodies;queue_symbolic_jumps=16;queue_pc_relative_pairs=21;rf_bodies=$rfBodies;rf_symbolic_jumps=4;rf_pc_relative_pairs=24;services_bodies=$servicesBodies;services_symbolic_jumps=25;services_pc_relative_pairs=7;internal_aliases=$nativeAliasProofs;ble_bodies=$bleBodies;ble_symbolic_jumps=10;ble_pc_relative_pairs=16;ble_readonly_data=$bleRoProof;config_bodies=$configBodies;config_symbolic_jumps=9;config_pc_relative_pairs=1;sgpio_bodies=$sgpioBodies;sgpio_symbolic_jumps=4;sgpio_pc_relative_pairs=3;board_bodies=$boardBodies;board_symbolic_jumps=6;entry_bodies=$entryBodies;entry_symbolic_jumps=29;entry_pc_relative_pairs=1;peripheral_bodies=$peripheralBodies;symbolic_jumps=8;pc_relative_pairs=19;event_bodies=$eventBodies;event_symbolic_jumps=4;vector_words=82;zero_words=20;pointer_relocations=62;vector_slots=$vectorSlots;default_bodies=$vectorPrimitiveBodies;image_entry_jal_verified=$true;vector_placement_verified=$false;physical_irq_count_verified=$false;irq_bodies=$irqBodies;original_body_equality_verified=$nativePassed;compiler=$nativeClang;compiler_sha256=(Get-FileHash -LiteralPath $nativeClang).Hash.ToLowerInvariant();flags=$nativeFlags;source_sha256=$nativeBefore;object=$nativeObject;object_sha256=(Get-FileHash -LiteralPath $nativeObject).Hash.ToLowerInvariant();object_bytes=$nativeBytes.Length;elf_class=32;elf_type='ET_REL';machine='RISC-V';entry=0;elf_flags=(Read-Native32 36);undefined_symbols=$nativeUndefined;writable_allocated_sections=$nativeWritable;exports=$nativeGlobals;relocations=$nativeRelocations;relocation_records=$nativeRelocationRecords;relocatable_bundle=$true;final_layout_dependencies=$nativeUndefined;direct_clock_c_symbols_closed=$true;linker=$nativeLld;linker_sha256=(Get-FileHash -LiteralPath $nativeLld -Algorithm SHA256).Hash.ToLowerInvariant();linker_flags=@('-r','--no-relax');components=$nativePartRecords;linked_image=$false;native_bin=$false;device_abi_verified=$false;network=$false;original_executed=$false;hardware=$false}|ConvertTo-Json -Depth 10 -Compress
exit $(if($nativePassed){0}else{1})


