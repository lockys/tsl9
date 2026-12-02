package dev.tsl9.morphe;
import java.util.*;
public final class VehicleControlsTests {
    static int checks;static void check(boolean ok,String why){checks++;if(!ok)throw new AssertionError(why);}
    static class Rig implements VehicleControls.Listener {
        long now;int cmd;byte[] data;Runnable done;List<Integer> actions=new ArrayList<>();
        VehicleControls v=new VehicleControls(this,()->now);
        public void send(int c,byte[] p,Runnable callback){cmd=c;data=p.clone();done=callback;if(c==0xa7)actions.add(p[0]&255);}
        public void changed(UiMessage m){}public void log(String s){}
        void written(){Runnable r=done;done=null;if(r!=null)r.run();}
        void park(){v.onTelemetry(new byte[]{0,2,0,0});}
        byte[] info(){byte[] b=new byte[76];b[1]=0x32;b[2]=0x41;b[3]=1;for(int i=4;i<18;i++)b[i]=(byte)(i+7);for(int i=18;i<76;i++)b[i]=(byte)(i*3);b[30]&=~0x40;return b;}
        void ready(){v.setAvailable(true);v.onInfo(info());park();}
    }
    public static void main(String[] args){
        Rig r=new Rig();check(!r.v.canOperate(),"disconnected default blocks control");r.v.setAvailable(true);check(!r.v.canOperate(),"normal module info still required");r.ready();
        check(r.v.perform(VehicleControls.Action.LOCK)&&r.cmd==0xa7&&r.data[0]==22,"lock OEM wire command");check(!r.v.perform(VehicleControls.Action.UNLOCK),"no overlapping actions");r.written();check(r.v.perform(VehicleControls.Action.UNLOCK)&&r.data[0]==23,"unlock OEM wire command");r.written();
        check(r.v.beginSeat(VehicleControls.Action.DRIVER_UP)&&r.data[0]==28,"OEM driver up");r.v.stopSeat();check(r.data[0]==16&&r.v.active(),"stop waits for local drain");int n=r.actions.size();r.v.stopSeat();check(r.actions.size()==n,"duplicate release sends only one stop");r.written();check(!r.v.active(),"drained stop releases channel");
        r.v.beginSeat(VehicleControls.Action.PASSENGER_LEFT);check(r.data[0]==12,"OEM passenger left");r.written();r.now+=1001;r.v.tick();check(r.data[0]==16,"hold deadline requests stop");r.written();
        r.v.beginSeat(VehicleControls.Action.DRIVER_DOWN);r.written();r.v.setAvailable(false);r.v.tick();check(r.data[0]==16,"transport/auth/lifecycle unavailability requests stop");r.v.transportLost();check(!r.v.active()&&!r.v.canOperate(),"transport loss clears control state");
        r.ready();r.v.beginSeat(VehicleControls.Action.DRIVER_RIGHT);r.written();byte[] other=r.info();other[4]^=1;int before=r.v.identityEpoch();r.v.onInfo(other);check(r.data[0]==16&&r.v.identityEpoch()>before,"module identity change requests stop");r.written();
        r.ready();r.v.beginSeat(VehicleControls.Action.DRIVER_UP);r.written();r.v.onInfo(new byte[2]);check(!r.v.canOperate()&&r.data[0]==16,"short A0 invalidates mode and requests stop");r.written();
        r.ready();byte[] baseline=r.info();check(!r.v.setBlinkHighBeam(true,false),"lighting layout still explicitly confirmed");r.v.onTelemetry(new byte[4]);check(r.v.lightingAvailable()&&r.v.canOperate(),"OEM feature setting does not require known gear");r.now+=2600;check(r.v.lightingAvailable(),"stale B0 does not block a fresh OEM feature snapshot");r.v.onTelemetry(new byte[]{42,8,0,0});check(r.v.lightingAvailable(),"OEM configuration is independent of B0 gear and speed");r.park();
        check(r.v.setBlinkHighBeam(true,true)&&r.cmd==0xa3&&r.data.length==76,"OEM full A3 configuration");byte[] expected=baseline.clone();Arrays.fill(expected,18,24,(byte)0);expected[30]|=0x40;check(Arrays.equals(r.data,expected),"lighting bit mask preserves unrelated configuration");check(!r.v.perform(VehicleControls.Action.LOCK),"configuration excludes direct action");r.written();check(r.cmd==0xa0&&r.v.active(),"A0 query follows config write");r.v.onInfo(expected);check(r.v.lightReadbackConfirmed()&&!r.v.active(),"matching A0 confirms setting");
        r.ready();r.v.setBlinkHighBeam(true,true);r.written();byte[] wrong=expected.clone();wrong[4]^=1;r.v.onInfo(wrong);check(!r.v.lightReadbackConfirmed(),"wrong UID cannot confirm configuration");r.now+=3001;r.v.tick();check(!r.v.active(),"configuration wait is bounded");
        r.ready();r.v.perform(VehicleControls.Action.LOCK);int sent=r.actions.size();r.now+=8001;r.v.tick();check(!r.v.active()&&r.actions.size()==sent,"timed-out direct action is not retried");
        r.ready();r.now+=10001;check(r.v.lightingGate()==VehicleControls.LightGate.STALE,"old full configuration has an explicit stale reason");
        r.ready();byte[] unsupported=r.info();unsupported[0]=7;r.v.onInfo(unsupported);check(r.v.lightingGate()==VehicleControls.LightGate.HARDWARE,"OEM hw7 hides the non-tsl7 triple-beam item");unsupported[0]=9;r.v.onInfo(unsupported);check(!r.v.lightingAvailable(),"lighting module layout cannot use Tesla config bit");
        r.ready();r.v.onInfo(Arrays.copyOf(r.info(),28));check(r.v.lightingGate()==VehicleControls.LightGate.CONFIG_LENGTH,"short configuration does not write a guessed full snapshot");
        r.ready();byte[] noUid=r.info();Arrays.fill(noUid,4,18,(byte)0);r.v.onInfo(noUid);check(r.v.lightingGate()==VehicleControls.LightGate.IDENTITY,"missing configuration identity is explicit");
        r.ready();int replies=r.actions.size();r.v.onControlReply(new byte[]{23,0});check(r.actions.size()==replies&&!r.v.active()&&!r.v.lightReadbackConfirmed(),"raw A7 reply neither sends another action nor proves execution");
        r.ready();r.v.onTelemetry(new byte[]{42,8,0,0});check(!r.v.setAccess(VehicleControls.AccessSetting.PASSENGER_EASY,1,true),"non-P nonzero speed cannot write access settings");r.now+=2600;check(!r.v.accessWritable(VehicleControls.AccessSetting.PASSENGER_EASY),"stale telemetry blocks access writes");
        r.ready();byte[] snap=r.info();snap[25]=(byte)0xFF;snap[28]=0;snap[29]=(byte)0xFF;snap[30]=0x40;r.v.onInfo(snap);r.park();
        check(r.v.lightingAvailable(),"access work keeps 0.7.10 lighting available on the Tesla layout");
        check(!r.v.setAccess(VehicleControls.AccessSetting.PASSENGER_EASY,2,false),"access layout still explicitly confirmed");
        check(r.v.setAccess(VehicleControls.AccessSetting.PASSENGER_EASY,2,true)&&r.cmd==0xa3&&r.data[25]==(byte)0xF7&&r.data[29]==(byte)0xFF&&r.data[30]==0x40,"easy-entry write clears stale field bits and keeps siblings");
        check(!r.v.lightReadbackConfirmed(),"access write does not mark the high-beam readback confirmed");
        int beforeOpen=r.actions.size();byte[] readback=r.data.clone();r.written();r.v.onInfo(readback);check(r.v.configReadbackConfirmed()&&!r.v.lightReadbackConfirmed()&&!r.v.active()&&r.actions.size()==beforeOpen,"A0 confirms access without an A7 open or lighting flag");
        r.ready();snap=r.info();snap[0]=7;snap[28]=(byte)0x08;snap[29]=(byte)0xFF;r.v.onInfo(snap);r.park();
        check(r.v.lightingGate()==VehicleControls.LightGate.HARDWARE&&r.v.accessShown(VehicleControls.AccessSetting.FRONT_BOX_HANDLE)&&!r.v.accessShown(VehicleControls.AccessSetting.CHARGE_DOOR_HANDLE),"0.7.10 still hides lighting on hw7 while the tsl7 frunk timer remains");
        check(!r.v.setAccess(VehicleControls.AccessSetting.CHARGE_DOOR_HANDLE,1,true)&&r.v.setAccess(VehicleControls.AccessSetting.FRONT_BOX_HANDLE,1,true)&&r.data[29]==(byte)0xE7,"hw7 write replaces only the frunk field");r.written();
        // Generic OEM settings (decoded from the original app set.js tx()); representative encodings.
        OemSettings.S led=null,fre=null,autoSport=null;
        for(OemSettings.S z:OemSettings.ALL){if(z.id.equals("led"))led=z;if(z.id.equals("frontRightEasyAccess"))fre=z;if(z.id.equals("autoSportMode"))autoSport=z;}
        check(led!=null&&led.offset==27&&led.shift==4&&led.mask==1&&!led.index,"OEM led = byte27 bit4 (val-encoded)");
        check(fre!=null&&fre.offset==25&&fre.shift==3&&fre.mask==3&&fre.index,"OEM frontRightEasyAccess = byte25 bits3-4 (index-encoded)");
        check(autoSport!=null&&autoSport.offset==24&&autoSport.shift==0&&autoSport.mask==7,"OEM autoSportMode = byte24 bits0-2");
        r.v.transportLost();r.ready();byte[] ob=r.info();ob[27]=0;r.v.onInfo(ob);r.park();
        check(r.v.oemShown(led)&&r.v.oemValue(led)==0,"OEM led shown on Tesla layout and reads 0");
        check(!r.v.setOem(led,1,false),"OEM write requires explicit layout confirm");
        check(r.v.setOem(led,1,true)&&r.cmd==0xa3&&r.data.length==76&&(r.data[27]&0x10)!=0,"OEM led store=1 sets byte27 bit4");
        byte[] oExp=ob.clone();Arrays.fill(oExp,18,24,(byte)0);oExp[27]|=0x10;check(Arrays.equals(r.data,oExp),"OEM write preserves unrelated config bytes");
        r.written();check(r.cmd==0xa0&&r.v.active(),"OEM A0 query follows config write");r.v.onInfo(oExp);check(!r.v.active()&&r.v.oemValue(led)==1,"matching A0 confirms OEM setting");
        check(!r.v.setOem(autoSport,8,true),"OEM store beyond field mask is rejected");
        r.v.transportLost();r.ready();byte[] ob2=r.info();ob2[25]=0;r.v.onInfo(ob2);r.park();
        check(r.v.setOem(fre,2,true)&&(r.data[25]&0x18)==0x10,"OEM index-encoded frontRightEasyAccess store=2 writes byte25 bits3-4");r.written();
        System.out.println("VehicleControlsTests passed: "+checks+" synthetic assertions; no car actuation.");
    }
}
