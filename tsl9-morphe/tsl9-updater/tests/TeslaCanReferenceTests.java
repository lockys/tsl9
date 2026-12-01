package dev.tsl9.morphe;

import java.util.*;

/** Verifies the reference CAN-signal decoder (bit math, masking) and the consolidated report. */
public final class TeslaCanReferenceTests {
    static int checks; static void check(boolean ok, String why){checks++; if(!ok) throw new AssertionError(why);}

    // little-endian frame bytes with a value placed at startBit..startBit+len-1
    static byte[] le(int startBit, int len, long raw, int dlc){
        long frame = (raw & ((len>=64?-1L:(1L<<len)-1))) << startBit;
        byte[] b = new byte[dlc];
        for(int i=0;i<dlc;i++) b[i] = (byte)((frame>>>(8*i))&255);
        return b;
    }

    public static void main(String[] args){
        // 0x292 BMS_socUI: bit10 len10 x0.1% ; encode 742 -> 74.2%
        List<TeslaCanReference.Signal> s = TeslaCanReference.decode(0x292, le(10,10,742,8));
        check(s.size()==1 && s.get(0).name.equals("BMS_socUI"), "soc signal present");
        check(Math.abs(s.get(0).value-74.2)<1e-9 && s.get(0).unit.equals("%"), "soc scaled 74.2%");
        check(!s.get(0).verified, "reference signals are always unverified");

        // 0x33A UI_ratedConsumption: bit32 len10 x0.625 ; encode 200 -> 125 Wh/km
        s = TeslaCanReference.decode(0x33A, le(32,10,200,8));
        check(s.size()==1 && Math.abs(s.get(0).value-125.0)<1e-9, "consumption 125 Wh/km");

        // 0x312 BMS_packTMin: bit44 len9 x0.25 offset -25 ; encode 180 -> 20 C
        s = TeslaCanReference.decode(0x312, le(44,9,180,8));
        check(s.size()==1 && Math.abs(s.get(0).value-20.0)<1e-9 && s.get(0).unit.equals("C"), "pack tmin 20C");

        // 0x118 park button: bit16 len2 ; encode 1
        s = TeslaCanReference.decode(0x118, le(16,2,1,3));
        check(s.size()==1 && s.get(0).raw==1, "park button raw 1");

        // unknown ID -> nothing
        check(TeslaCanReference.decode(0x111, new byte[8]).isEmpty(), "unknown ID yields no signal");
        // diagnostic IDs never decoded even if listed
        check(TeslaCanReference.decode(0x7e8, new byte[8]).isEmpty(), "diagnostic ID masked");
        check(!TeslaCanReference.isKnown(0x7df) && TeslaCanReference.isKnown(0x292), "isKnown excludes diagnostic");
        // too-short frame for a field -> skipped, no crash
        check(TeslaCanReference.decode(0x33A, new byte[2]).isEmpty(), "short frame skips high-bit field");

        // Report integrates device + status + CAN, with reference decode only on opt-in
        long now = 10_000;
        LiveVehicleData live = new LiveVehicleData(()->now);
        live.onStatus(new byte[]{0,2,0,0});                      // gear R (bits9..11 = 1? -> value 2=R)
        live.onCan(concat(new byte[]{0x02,(byte)0x92}, le(10,10,742,8)));  // ID 0x292 + socUI frame
        DeviceInfoSnapshot info = DeviceInfoSnapshot.parse(info76(), now);
        String masked = TeslaInfoReport.build(info, live.status(), live.recent(16), now, false);
        check(masked.contains("ID 0x292") && !masked.contains("BMS_socUI"), "default report hides reference decode");
        String full = TeslaInfoReport.build(info, live.status(), live.recent(16), now, true);
        check(full.contains("BMS_socUI") && full.contains("reference/unverified"), "opt-in report shows labeled reference decode");
        check(full.contains("hardware byte") && full.contains("gear:"), "report includes hardware + vehicle status");

        System.out.println("TeslaCanReferenceTests OK checks="+checks);
    }

    static byte[] concat(byte[] a, byte[] b){byte[] r=new byte[a.length+b.length];System.arraycopy(a,0,r,0,a.length);System.arraycopy(b,0,r,a.length,b.length);return r;}
    static byte[] info76(){byte[] b=new byte[76];b[0]=0x41;b[1]=0x32;b[2]=0x41;b[3]=1;return b;}
}
