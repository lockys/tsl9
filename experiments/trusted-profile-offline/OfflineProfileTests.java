package dev.tsl9.morphe;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;

public final class OfflineProfileTests {
    private static void check(boolean b) { if (!b) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        Path bins = Paths.get(args[0]);
        String[] names = {"ID-2580-V1.0.00-decoded.bin", "ID-2873-V4.1.20-decoded.bin", "ID-2966-V4.1.60-decoded.bin"};
        int[] ids = {2580, 2873, 2966};
        // Synthetic A0, parsed by the actual updater code; not evidence of any real device.
        byte[] a0 = new byte[18]; a0[0] = 7; a0[1] = 0x32; a0[2] = 0x41; a0[3] = 1;
        DeviceInfoSnapshot device = DeviceInfoSnapshot.parse(a0, 1);
        for (int i = 0; i < names.length; i++) {
            byte[] bytes = Files.readAllBytes(bins.resolve(names[i]));
            OfflineProfile.Result r = OfflineProfile.inspect(bytes, device);
            check(r.image == OfflineProfile.ImageEvidence.ARCHIVED_DOWNLOAD_MATCH && r.firmwareId == ids[i]);
            check(r.device == OfflineProfile.DeviceEvidence.A0_OBSERVED_UNVERIFIED && !r.permitted);
            r = OfflineProfile.inspect(bytes, null);
            check(r.device == OfflineProfile.DeviceEvidence.MISSING && !r.permitted);
            byte[] forged = bytes.clone(); forged[forged.length / 2] ^= 1;
            check(OfflineProfile.inspect(forged, device).image == OfflineProfile.ImageEvidence.UNKNOWN);
            check(!OfflineProfile.inspect(forged, device).permitted);
            check(OfflineProfile.inspect(Arrays.copyOf(bytes, bytes.length - 1024), device).image == OfflineProfile.ImageEvidence.UNKNOWN);
            check(!OfflineProfile.inspect(Arrays.copyOf(bytes, bytes.length - 1024), device).permitted);
            check(OfflineProfile.inspect(Arrays.copyOf(bytes, bytes.length + 1024), device).image == OfflineProfile.ImageEvidence.UNKNOWN);
        }
        check(!OfflineProfile.inspect(null, null).permitted);
        check(OfflineProfile.inspect(new byte[76800], device).image == OfflineProfile.ImageEvidence.UNKNOWN);
        try { DeviceInfoSnapshot.parse(new byte[17], 0); throw new AssertionError(); }
        catch (IllegalArgumentException expected) { /* short A0 rejected by updater parser */ }
        System.out.println("OfflineProfileTests: PASS (offline only)");
    }
}
