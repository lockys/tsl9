param(
 [ValidateSet('target-ble-event-helpers-native','target-ble-event-handler-native','target-ble-hal-callbacks-native','target-ble-hal-init-native','target-ble-queue-callbacks-native','target-ble-service-events-native','target-mode-setup-native','target-dispatch-control-native','target-dispatch-native','runtime-memory-layout','target-bridge-frame-native','target-feature-init-native','target-settings-load-native','target-can-filters-native','target-rf-timer-native','target-bus-init-native','target-can-transmit-native','target-rf-queue-native','target-rf-runtime-native','target-ble-services-native','target-ble-platform-native','target-config-storage-native','target-scheduler-gpio-native','target-board-init-native','target-runtime-entry-native','target-peripherals-native','target-events-native','target-vectors-native','image-platform-native','target-irq-native','platform-native','startup-clock','startup-clock-native','target-reset-native','gatt-parser','gatt-parser-native','gatt-runtime','gatt-runtime-native','ble-lifecycle','ble-lifecycle-native','ble-role','ble-role-native','ble-transport','ble-transport-native','runtime-ble','runtime-ble-native','dnd-report','runtime-native','report-packet','report-native','dnd-effects','dnd-freestanding','dnd-actions','dnd-native','dnd-core','gate-integration','observer-integration','can-receive','current-core','coupled','receive-integration','cache-integration','uart-bridge','native-bridge','deep-bridge','system-bridge','ram-bridge','function-bridge','general-ble','reports-counterexample','flow','features','boot-ram','boot-startup','general-helpers','general-deep','general-reports','native-callbacks','flash-page','rom-candidate','rom-kernel','spi-can')]
 [string]$Suite='gate-integration',
 [switch]$Cpp
)
$ErrorActionPreference='Stop'
$programRoot=$PSScriptRoot
$programScript=Join-Path $programRoot ('experiments\tsl9-contract-model\verify-'+$Suite+'.ps1')
& $programScript -Cpp:$Cpp
exit $LASTEXITCODE
