package dev.tsl9.morphe;

import java.nio.file.Files;
import java.nio.file.Path;
import java.io.ByteArrayOutputStream;

/** Offline reference adapter: actual updater page and frame implementations. */
public final class OtaFrameReference {
    public static void main(String[] args) throws Exception {
        FirmwareImage image = FirmwareImage.parse(Files.readAllBytes(Path.of(args[0])), FirmwareImage.Format.RAW);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        for (int i = 0; i < image.pageCount(); i++) out.write(Protocol.encode(0x57, image.page(i)));
        Files.write(Path.of(args[1]), out.toByteArray());
    }
}
