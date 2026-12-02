package dev.tsl9.morphe;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** Offline evidence classification only; deliberately not an OTA authorization API. */
public final class OfflineProfile {
    public enum ImageEvidence { ARCHIVED_DOWNLOAD_MATCH, UNKNOWN }
    public enum DeviceEvidence { MISSING, A0_OBSERVED_UNVERIFIED }
    public static final class Result {
        public final ImageEvidence image;
        public final DeviceEvidence device;
        public final int firmwareId; // -1 when unknown; server ID, not a device model
        public final String serverLabel;
        public final boolean permitted = false;
        private Result(ImageEvidence image, DeviceEvidence device, int id, String label) {
            this.image = image; this.device = device; this.firmwareId = id; this.serverLabel = label;
        }
    }
    // Fixed subset of decoded bytes from the local catalog, not trusted device/image pairs.
    private static final String[][] ARCHIVE = {
        {"2580", "V1.0.00", "12288", "650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb"},
        {"2873", "V4.1.20", "77824", "e6aca84b3cbadb1dee072ca079eb172fa1f6f359b3cf131a20a0b789147ea2c6"},
        {"2966", "V4.1.60", "76800", "0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667"}
    };
    private OfflineProfile() {}
    public static Result inspect(byte[] image, DeviceInfoSnapshot device) {
        DeviceEvidence d = device == null ? DeviceEvidence.MISSING : DeviceEvidence.A0_OBSERVED_UNVERIFIED;
        if (image != null) {
            String hash = sha256(image);
            for (String[] row : ARCHIVE) {
                if (image.length == Integer.parseInt(row[2]) && hash.equals(row[3]))
                    return new Result(ImageEvidence.ARCHIVED_DOWNLOAD_MATCH, d, Integer.parseInt(row[0]), row[1]);
            }
        }
        return new Result(ImageEvidence.UNKNOWN, d, -1, null);
    }
    private static String sha256(byte[] bytes) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(bytes);
            StringBuilder out = new StringBuilder();
            for (byte b : digest) out.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
            return out.toString();
        } catch (NoSuchAlgorithmException impossible) { throw new AssertionError(impossible); }
    }
}
