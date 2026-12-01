package dev.tsl9.morphe;

import java.util.*;

/**
 * Optional, reference-only decoding of raw C0 Tesla CAN frames into named signals.
 *
 * POLICY: the module forwards raw CAN; it does not decode signals, and this project does not
 * assert unverified CAN semantics (LIVE-CAN.md). Every result here is therefore flagged
 * verified=false and carries its community-DBC source. The decoder ONLY emits signals for a
 * small curated set of well-known IDs with a documented layout; unknown IDs yield nothing (never
 * guessed). Diagnostic transport IDs (7DF / 7E0-7EF) are never decoded. This is a correlation
 * aid for the Live CAN view, not a confirmed vehicle-signal source.
 *
 * Sources: community DBCs commaai/opendbc, joshwardell/model3dbc, onyx-m2/onyx-m2-dbc, as used
 * by github.com/hypery11/flipper-tesla-fsd and github.com/tuncasoftbildik/tesla-can-mod.
 * HW4 vehicles may have shifted layouts; always confirm with a live capture on the specific car.
 */
public final class TeslaCanReference {
    private TeslaCanReference() {}

    /** A decoded signal; always reference/unverified. */
    public static final class Signal {
        public final String name; public final long raw; public final double value;
        public final String unit; public final String source; public final boolean verified = false;
        Signal(String name, long raw, double value, String unit, String source) {
            this.name = name; this.raw = raw; this.value = value; this.unit = unit; this.source = source;
        }
        @Override public String toString() {
            String v = (value == Math.rint(value)) ? String.valueOf((long) value)
                                                    : String.format(Locale.ROOT, "%.3f", value);
            return name + "=" + v + (unit.isEmpty() ? "" : " " + unit) + " [reference/unverified: " + source + "]";
        }
    }

    private static final class Def {
        final String name; final int startBit, len; final double factor, offset;
        final boolean signed; final String unit, source;
        Def(String name, int startBit, int len, double factor, double offset, boolean signed, String unit, String source) {
            this.name = name; this.startBit = startBit; this.len = len; this.factor = factor;
            this.offset = offset; this.signed = signed; this.unit = unit; this.source = source;
        }
    }

    private static final String DBC = "opendbc/model3dbc/onyx-m2";
    private static final Map<Integer, List<Def>> KNOWN = new HashMap<>();
    private static void add(int id, Def d) {   // minSdk 23: avoid Map.computeIfAbsent (API 24)
        List<Def> list = KNOWN.get(id);
        if (list == null) { list = new ArrayList<>(); KNOWN.put(id, list); }
        list.add(d);
    }
    static {
        // Little-endian (Intel) bit numbering: startBit = byte*8 + bitInByte.
        add(0x292, new Def("BMS_socUI", 10, 10, 0.1, 0, false, "%", DBC));          // both repos agree
        add(0x33A, new Def("UI_ratedConsumption", 32, 10, 0.625, 0, false, "Wh/km", DBC));
        add(0x312, new Def("BMS_packTMin", 44, 9, 0.25, -25, false, "C", DBC));
        add(0x118, new Def("SCCM_parkButtonStatus", 16, 2, 1, 0, false, "", DBC));  // enum: 0..3
        add(0x132, new Def("BMS_packVoltage?", 0, 16, 0.01, 0, false, "V", DBC + " (0x132 ambiguous: DI_vehicleSpeed vs BMS_hvBusStatus across sources)"));
        add(0x370, new Def("EPAS_handsOnLevel? (nag)", 0, 8, 1, 0, false, "", DBC + " (nag/hands-on reference)"));
    }

    /** True for diagnostic transport IDs that must never be decoded. */
    public static boolean diagnostic(int id) { return id == 0x7df || (id >= 0x7e0 && id <= 0x7ef); }

    /** Decode a raw CAN frame into reference signals; empty if the ID is unknown or diagnostic. */
    public static List<Signal> decode(int id, byte[] data) {
        List<Def> defs = KNOWN.get(id);
        if (defs == null || data == null || diagnostic(id)) return Collections.emptyList();
        long frame = 0;
        for (int i = 0; i < Math.min(8, data.length); i++) frame |= (long) (data[i] & 255) << (8 * i);
        List<Signal> out = new ArrayList<>();
        for (Def d : defs) {
            if (d.startBit + d.len > data.length * 8) continue;      // not enough bytes for this field
            long mask = d.len >= 64 ? -1L : (1L << d.len) - 1;
            long raw = (frame >>> d.startBit) & mask;
            if (d.signed && d.len < 64 && (raw & (1L << (d.len - 1))) != 0) raw -= (1L << d.len);
            out.add(new Signal(d.name, raw, raw * d.factor + d.offset, d.unit, d.source));
        }
        return out;
    }

    public static boolean isKnown(int id) { return KNOWN.containsKey(id) && !diagnostic(id); }
}
