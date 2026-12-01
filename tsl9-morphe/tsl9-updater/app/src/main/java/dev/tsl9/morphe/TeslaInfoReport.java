package dev.tsl9.morphe;

import java.util.*;

/**
 * Builds a consolidated "detailed Tesla hardware & CAN info" report from data the module already
 * provides: A0 device identity, the decoded B0 vehicle-status snapshot, and the C0 raw-CAN
 * capture summary. Optionally annotates known CAN IDs with reference-only decoded signals
 * (TeslaCanReference) — these are explicitly marked unverified and are never shown by default.
 *
 * No new BLE commands are issued here; it only formats already-received data. Raw CAN bytes and
 * reference decodes require the caller's opt-in (same masking rules as the Live view: diagnostic
 * IDs and un-opted raw bytes are withheld).
 */
public final class TeslaInfoReport {
    private TeslaInfoReport() {}

    public static String build(DeviceInfoSnapshot info,
                               LiveVehicleData.Snapshot status,
                               List<LiveVehicleData.CanFrame> frames,
                               long now,
                               boolean optInRawAndDecode) {
        StringBuilder b = new StringBuilder();
        b.append("# TSL9 module — Tesla hardware & CAN info\n\n");

        b.append("## Device (A0)\n");
        if (info == null) {
            b.append("- not read (press “Read vehicle status” / query device info)\n");
        } else {
            b.append("- hardware byte: ").append(hex2(info.hardwareByte)).append('\n');
            b.append("- bluetooth prefix: V").append(info.bluetoothPrefix()).append('\n');
            b.append("- application (running fw) prefix: V").append(info.applicationPrefix()).append('\n');
            b.append("- normal mode: ").append(info.normalMode).append('\n');
            b.append("- full OEM revision: not provided by A0 (server metadata); shown as unknown\n");
        }

        b.append("\n## Vehicle status (B0 aggregate)\n");
        if (status == null) {
            b.append("- no B0 snapshot\n");
        } else {
            b.append("- gear: ").append(status.gearLabel()).append('\n');
            b.append("- speed (raw 9-bit): ").append(status.speed)
             .append(status.speed == 511 ? " (invalid/unknown)" : status.speed == 0 ? " (stationary)" : "")
             .append("  [physical unit unverified]\n");
            b.append("- battery: ").append(status.batteryPercent == null ? "n/a" : status.batteryPercent + " %").append('\n');
            b.append("- odometer: ").append(status.odometerKm == null ? "n/a" : fmt(status.odometerKm) + " km").append('\n');
            b.append("- frunk/trunk: ").append(flag(status.frunkOpen)).append(" / ").append(flag(status.trunkOpen)).append('\n');
            if (status.cabinC != null)
                b.append("- cabin/ambient/pack: ").append(fmt(status.cabinC)).append(" C / ")
                 .append(fmt(status.ambientC)).append(" C / ").append(fmt(status.voltage)).append(" V\n");
            b.append("- snapshot bytes: ").append(status.bytes)
             .append(", age: ").append(Math.max(0, now - status.at)).append(" ms\n");
        }

        b.append("\n## CAN capture (C0 raw)\n");
        if (frames == null || frames.isEmpty()) {
            b.append("- no CAN frames captured (start CAN receive in the Live tab)\n");
        } else {
            b.append("- distinct IDs: ").append(frames.size()).append('\n');
            for (LiveVehicleData.CanFrame f : frames) {
                b.append("- ID ").append(hex3(f.id)).append(" DLC ").append(f.length)
                 .append(" count ").append(f.count);
                Double hz = f.averageHz();
                if (hz != null) b.append(String.format(Locale.ROOT, " ~%.1f Hz", hz));
                b.append(" age ").append(Math.max(0, now - f.lastAt)).append(" ms");
                if (f.diagnosticIdentity()) { b.append(" [diagnostic ID — masked]\n"); continue; }
                String hexBytes = f.visibleHex(optInRawAndDecode);
                if (hexBytes != null) b.append(" data ").append(hexBytes);
                b.append('\n');
                if (optInRawAndDecode) {
                    for (TeslaCanReference.Signal s : f.referenceSignals())
                        b.append("    ↳ ").append(s).append('\n');
                }
            }
            b.append("\nNote: CAN-ID signal names above are reference-only (community DBC), not\n");
            b.append("decoded by the TSL9 module; confirm against your own vehicle/firmware.\n");
        }
        return b.toString();
    }

    private static String hex2(int v) { return String.format(Locale.ROOT, "0x%02X", v & 255); }
    private static String hex3(int v) { return String.format(Locale.ROOT, "0x%03X", v & 0xFFF); }
    private static String fmt(double d) { return String.format(Locale.ROOT, "%.1f", d); }
    private static String flag(Boolean v) { return v == null ? "n/a" : v ? "open" : "closed"; }
}
