package dev.tsl9.morphe;
/** OEM module settings decoded from the original app pages/set/set.js tx() serializer
 *  (app-service.js sha256 c5eb7ae8...). Each writes one field of the 76-byte A3/A0 config.
 *  index==true: stored value is the option position; index==false: the option raw value.
 *  hw empty = all hardware types. Generated from the OEM app; do not hand-edit. */
public final class OemSettings {
    private OemSettings(){}
    public static final class S {
        public final String id,name; public final int offset,shift,mask; public final boolean index,tsl7;
        public final int[] hw,store; public final String[] optionNames;
        S(String id,String name,int offset,int shift,int mask,boolean index,boolean tsl7,int[] hw,int[] store,String[] optionNames){
            this.id=id;this.name=name;this.offset=offset;this.shift=shift;this.mask=mask;this.index=index;this.tsl7=tsl7;this.hw=hw;this.store=store;this.optionNames=optionNames;}
    }
    public static final S[] ALL = {
  new S("autoSportMode","自动运动模式",24,0,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5,6,7},new String[]{"关闭(默认)","电门≥20%时","电门≥30%时","电门≥40%时","电门≥50%时","电门≥60%时","电门≥70%时","电门≥80%时"}),
  new S("backHazardRearFogLight","倒车后雾灯照明",24,3,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("autoParkBrake","自动强驻车",24,4,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("KERS","能量回收制动",24,5,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5},new String[]{"车机设置(默认)","0%","25%","50%","75%","100%"}),
  new S("pluseHighBeam","远光爆闪速度",25,0,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5},new String[]{"关闭(默认)","快","中","慢","关闭(默认)","开启"}),
  new S("frontRightEasyAccess","副驾便利进出",25,3,0x03,true,false,new int[]{},new int[]{0,1,2},new String[]{"关闭(默认)","副驾安全带解系时","副驾车门开关时"}),
  new S("stoppingMode","停止模式设置",25,5,0x03,true,false,new int[]{},new int[]{0,1,2,3},new String[]{"车机设置(默认)","保持","缓行","转动"}),
  new S("OffAPAutoWiper","关闭自动雨刮",25,7,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("beep","提示音音量",26,0,0xff,false,false,new int[]{},new int[]{0,1,2,3,4,5,6,7,8,9,10,20,30,50,70,90,110,130,150,170,255},new String[]{"0%","5%","10%","15%","20%","25%","30%","35%","40%","45%","50%","55%","60%","65%","70%","75%","80%","85%","90%","95%","100%(默认)"}),
  new S("time","滚轮操作时间",27,0,0x0f,false,false,new int[]{},new int[]{1,2,3,4,5,6,7,8,15},new String[]{"每2-3秒随机(默认)","每3-5秒随机","每5-10秒随机","每10-15秒随机","每15-20秒随机","每20-25秒随机","每25-30秒随机","每30-35秒随机","定点辅助"}),
  new S("led","LED灯开关",27,4,0x01,false,false,new int[]{},new int[]{0,1},new String[]{"开启(默认)","关闭"}),
  new S("pluseHorn","脉冲喇叭速度",27,6,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5},new String[]{"关闭(默认)","快","中","慢","关闭(默认)","开启"}),
  new S("rand","滚轮随机时间",28,0,0x01,false,false,new int[]{},new int[]{0,1},new String[]{"关闭","开启(默认)"}),
  new S("apAutoOpenType","AP恢复",28,1,0x0f,true,false,new int[]{},new int[]{0,1,2,3,4,5,6,7,8,9,10,11},new String[]{"关闭(默认)","双击右滚轮","下拉档杆到底","跟随AP","立即恢复AP(默认)","延时1秒后恢复AP","延时2秒后恢复AP","延时3秒后恢复AP","延时4秒后恢复AP","延时5秒后恢复AP","延时6秒后恢复AP","延时7秒后恢复AP"}),
  new S("mianSwitch","模块总开关",28,3,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"启用模块(默认)","停用模块"}),
  new S("automdr","AP自动辅助",28,4,0x01,false,false,new int[]{6,7,8,9,19},new int[]{0,1},new String[]{"关闭(默认)","跟随AP"}),
  new S("fsd","EAP辅助",28,5,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("lr","模块自动操作",28,6,0x03,false,false,new int[]{5,6,7,8,9,19},new int[]{0,1,2,3},new String[]{"左滚轮(默认)","右滚轮","左右滚轮交替","左右滚轮随机"}),
  new S("ModeMDR","AP辅助方式",29,0,0x03,false,false,new int[]{19},new int[]{0,1,2},new String[]{"滚轮辅助(默认)","无感辅助","滚轮+无感"}),
  new S("TimeOpenFrontBox","门把手开关前备箱",29,2,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5,6,7},new String[]{"关闭(默认)","长拉1秒","长拉2秒","长拉3秒","长拉4秒","长拉5秒","长拉6秒","长拉7秒"}),
  new S("TimeOpenChargeDoor","门把手开关充电口",29,5,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5,6,7},new String[]{"关闭(默认)","长拉1秒","长拉2秒","长拉3秒","长拉4秒","长拉5秒","长拉6秒","长拉7秒"}),
  new S("enable_save","是否保存状态",30,0,0x01,false,false,new int[]{3,5},new int[]{0,1},new String[]{"不保存(默认)","保存"}),
  new S("openDoorHazardLight","开门双闪灯",30,4,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("pluseFrontFogLight","前雾灯爆闪",30,5,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("blinkHighBeam","远光闪3次",30,6,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("backHazardLight","倒车双闪灯",30,7,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("BLEPWR","蓝牙信号强度",31,0,0x03,false,false,new int[]{3,6,8,9,19},new int[]{0,1,2},new String[]{"强(默认)","中","弱"}),
  new S("APSpeedExit","AP超速退出",31,2,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("oneClickOpenAP","一键AP",31,3,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("apHighBeam","手动远光",31,4,0x03,true,false,new int[]{},new int[]{0,1,2},new String[]{"关闭(默认)","老-AP手动远光","新-随心远光"}),
  new S("pluseRearFogLight","后雾灯爆闪",31,6,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("jg","加减时间间隔",32,0,0x0f,false,false,new int[]{},new int[]{1,2,3,4,5,6,7,8,9,10},new String[]{"0.1秒(默认)","0.2秒","0.3秒","0.4秒","0.5秒","0.6秒","0.7秒","0.8秒","0.9秒","1.0秒"}),
  new S("hornLinkedHighBeam","喇叭联动远光",32,5,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("highBeamLinkedHorn","远光联动喇叭",32,6,0x01,true,false,new int[]{},new int[]{0,1},new String[]{"关闭(默认)","开启"}),
  new S("dblclickMDR","双击开关辅助",32,7,0x01,false,false,new int[]{3,5},new int[]{0,1},new String[]{"开启(默认)","关闭"}),
  new S("jj","自动加减类型",33,0,0x03,false,false,new int[]{},new int[]{0,1,2,3},new String[]{"先加后减","先减后加(默认)","加减交替","加减随机"}),
  new S("turnLightPriority","转向灯优先",33,2,0x03,true,false,new int[]{},new int[]{0,1,2},new String[]{"关闭(默认)","模式一","模式二"}),
  new S("dynamicBrakeLight","动态刹车灯",33,6,0x03,true,false,new int[]{},new int[]{0,1,2},new String[]{"关闭(默认)","轻踩刹车","深踩刹车"}),
  new S("gentryHorn","低速轻鸣笛",34,4,0x07,true,false,new int[]{},new int[]{0,1,2,3,4,5,6,7},new String[]{"关闭(默认)","车速低于10时","车速低于20时","车速低于30时","轻鸣笛1次","轻鸣笛2次","轻鸣笛3次","轻鸣笛4次"})
    };
}
