#include "general_helpers.h"
#include <string.h>
#define AUTH UINT32_C(0x2000c790)
#define REG UINT32_C(0x2000be08)
#define PAT UINT32_C(0x2000bebc)
#define FULL UINT32_MAX
static int halt(gh_model *m,uint32_t va,uint32_t address){m->flow=GB_HALT;m->boundary_va=va;m->boundary_address=address;return 0;}
static int returned(gh_model*m,gb_flow flow,uint32_t va,uint32_t address){if(flow==GB_RETURNED)return 1;if(flow==GB_TRANSFER){m->flow=flow;return 0;}return halt(m,va,address);}
static int inside(uint32_t a,unsigned n){return n<=TF_RAM_SIZE&&a>=TF_RAM_BASE&&a<=TF_RAM_BASE+TF_RAM_SIZE-n;}
static int load(gh_model *m,uint32_t a,unsigned n,uint32_t need,uint32_t *v,uint32_t site){unsigned i;uint32_t k=0;*v=0;
    if(!inside(a,n))return halt(m,site,a);
    for(i=0;i<n;i++){*v|=(uint32_t)m->memory->ram[a-TF_RAM_BASE+i]<<(8*i);k|=(uint32_t)m->memory->known[a-TF_RAM_BASE+i]<<(8*i);}
    return (k&need)==need?1:halt(m,site,a);
}
static int store(gh_model *m,uint32_t a,uint32_t v,unsigned n,uint32_t site){unsigned i;
    if(!inside(a,n))return halt(m,site,a);
    for(i=0;i<n;i++){m->memory->ram[a-TF_RAM_BASE+i]=(uint8_t)(v>>(8*i));m->memory->known[a-TF_RAM_BASE+i]=255;}return 1;
}
static int request(gh_model *m,gh_kind kind,uint32_t target,uint32_t site,
                   const uint32_t *a,unsigned argc,unsigned width,gb_scalar *out){unsigned i;gb_scalar ignored={0,0};gh_request r;
    memset(&r,0,sizeof(r));r.kind=kind;r.target=target;r.callsite=site;r.argument_count=argc;r.width=width;
    for(i=0;i<argc;i++){r.arguments[i]=a[i];r.known[i]=width==2?65535u:FULL;}
    m->last_request=r;++m->calls;if(!out)out=&ignored;out->value=0;out->known=0;
    return returned(m,m->backend.invoke?m->backend.invoke(m->backend.context,m,&r,out):GB_HALT,site,kind==GH_MMIO_READ||kind==GH_MMIO_WRITE?target:0);
}
static int rom(gh_model *m,uint32_t offset,uint32_t site,uint32_t a0,uint32_t a1,unsigned argc,gb_scalar *out){const uint32_t a[2]={a0,a1};return request(m,GH_ROM,offset,site,a,argc,0,out);}
static int need(gh_model *m,const gb_scalar *v,uint32_t mask,uint32_t site,uint32_t address){return (v->known&mask)==mask?1:halt(m,site,address);}
static int schedule(gh_model *m,uint32_t cb,uint32_t delay,uint32_t site,gb_scalar *out){gb_scalar ignored={0,0};gh_request r;
    if(!out)out=&ignored;out->value=0;out->known=0;memset(&r,0,sizeof(r));r.kind=GH_NATIVE;r.target=0x9102;r.callsite=site;r.argument_count=4;
    r.arguments[0]=cb;r.arguments[1]=0;r.arguments[2]=delay;r.arguments[3]=0;r.known[0]=r.known[1]=r.known[2]=r.known[3]=FULL;m->last_request=r;++m->schedules;
    return returned(m,m->backend.schedule?m->backend.schedule(m->backend.context,m,cb,0,delay,0,out):GB_HALT,site,cb);
}
static int reply_af2(gh_model *m,uint16_t handle,uint32_t site){const uint8_t value=2,known=255;gb_reply_request r;gh_request call;
    memset(&r,0,sizeof(r));r.wrapper_va=0x13d7a;r.source_address=0;r.handle=handle;r.command=0xaf;r.data=&value;r.known=&known;r.length=1;
    memset(&call,0,sizeof(call));call.kind=GH_NATIVE;call.target=r.wrapper_va;call.callsite=site;call.argument_count=3;
    call.arguments[0]=handle;call.arguments[1]=0xaf;call.arguments[2]=2;call.known[0]=call.known[1]=call.known[2]=FULL;m->last_request=call;++m->replies;
    return returned(m,m->backend.reply?m->backend.reply(m->backend.context,m,&r):GB_HALT,r.wrapper_va,0);
}
static int clock_value(gh_model *m,gb_scalar *out){gb_scalar r;
    if(!rom(m,124,0x81ba,0,0,0,&r)||!need(m,&r,FULL,0x81ba,0))return 0;
    out->value=(r.value*UINT32_C(10))>>4;out->known=FULL;return 1;
}
static int cancel(gh_model *m,uint32_t callback,gb_scalar *out){unsigned i;uint32_t cb,arg,task;gb_scalar freed;
    for(i=0;i<15;i++){
        uint32_t slot=REG+12*i;
        if(!load(m,slot+4,4,FULL,&cb,0x90a4))return 0;if(cb!=callback)continue;
        if(!load(m,slot+8,4,FULL,&arg,0x90b2))return 0;
        if(arg&&!rom(m,104,0x90bc,arg,0,1,&freed))return 0;
        /* Task load precedes the two slot stores, and follows free callback. */
        if(!load(m,TF_GP+174,1,255,&task,0x90d0))return 0;
        if(!store(m,slot+4,0,4,0x90dc)||!store(m,slot+8,0,4,0x90e0))return 0;
        return rom(m,92,0x90ec,task,(1u<<i)&65535u,2,out);
    }
    out->value=1;out->known=FULL;return 1;
}
/* Transparent query133FA itself can schedule and set pause. */
static int pending(gh_model *m,gb_scalar *out){unsigned i;uint32_t h,mode,auth;
    for(i=0;i<2;i++){
        uint32_t a=AUTH+4*i;
        if(!load(m,a+2,2,65535,&h,i?0x13426:0x13400))return 0;if(h==65534)continue;
        if(!load(m,a+5,1,255,&mode,i?0x13434:0x13412))return 0;if(!mode)continue;
        if(!load(m,a+4,1,255,&auth,i?0x1343e:0x1341c))return 0;if(!auth)continue;
        if(!store(m,AUTH,1,1,0x13462)||!schedule(m,0x13156,300,0x13466,NULL))return 0;
        out->value=1;out->known=FULL;return 1;
    }
    out->value=0;out->known=FULL;return 1;
}
static int deep_builder(gh_model *m,uint32_t target,uint32_t site,gb_scalar *out){const uint32_t args[1]={0};return request(m,GH_NATIVE,target,site,args,1,0,out);}
static int mode0(gh_model *m,gb_scalar *out){gb_scalar p,now;uint32_t h,mode,last;int eligible=0;unsigned i;
    if(!pending(m,&p))return 0;
    for(i=0;i<2;i++){
        uint32_t a=AUTH+4*i;
        if(!load(m,a+2,2,65535,&h,i?0x13b86:0x13b6a))return 0;if(h==65534)continue;
        if(!load(m,a+5,1,255,&mode,i?0x13b92:0x13b7c))return 0;
        if(!mode){eligible=1;break;} /* Native producer gate does not read auth. */
    }
    if(!eligible){*out=p;return 1;}
    if(p.value)return schedule(m,0x13160,100,0x13bb2,out);
    if(!clock_value(m,&now)||!load(m,TF_GP+344,4,FULL,&last,0x13bbe))return 0;
    if((uint32_t)(now.value-last)<=34)return schedule(m,0x13160,35,0x13bb2,out);
    if(!store(m,TF_GP+344,now.value,4,0x13bce))return 0;
    return deep_builder(m,0x13160,0x13bd6,out);
}
static int mode1(gh_model *m,uint32_t argument,gb_scalar *out){gb_scalar now;uint32_t h,mode,auth,last;int eligible=0;unsigned i;
    for(i=0;i<2;i++){
        uint32_t a=AUTH+4*i;
        if(!load(m,a+2,2,65535,&h,i?0x13a8e:0x13a68))return 0;if(h==65534)continue;
        if(!load(m,a+5,1,255,&mode,i?0x13a9a:0x13a7a))return 0;if(mode!=1)continue;
        if(!load(m,a+4,1,255,&auth,i?0x13aa4:0x13a84))return 0;if(auth){eligible=1;break;}
    }
    if(!eligible){out->value=argument;out->known=FULL;return 1;}
    if(!clock_value(m,&now)||!load(m,TF_GP+340,4,FULL,&last,0x13aba))return 0;
    if((uint32_t)(now.value-last)<=34)return schedule(m,0x135d4,35,0x13aea,out);
    if(!store(m,TF_GP+340,now.value,4,0x13aca))return 0;
    return deep_builder(m,0x135d4,0x13ad2,out);
}
static int mmio_write(gh_model *m,uint32_t address,uint16_t value,uint32_t site){const uint32_t args[1]={value};return request(m,GH_MMIO_WRITE,address,site,args,1,2,NULL);}
static int mmio_read(gh_model *m,uint32_t address,uint32_t site,gb_scalar *out){return request(m,GH_MMIO_READ,address,site,NULL,0,2,out)&&need(m,out,65534,site,address);}
static int pattern_stop(gh_model *m,uint32_t argument,gb_scalar *out){gb_scalar state;
    if(!mmio_write(m,0x4000042c,65535,0x93d2)||!mmio_write(m,0x4000043c,0,0x93d6)||!mmio_read(m,0x40000400,0x93da,&state))return 0;
    if(!mmio_write(m,0x40000400,(uint16_t)(state.value&65534u),0x93e8))return 0;
    out->value=argument;out->known=FULL;return 1;
}
static int pattern_allocate(gh_model *m,uint32_t count,gb_scalar *out){uint32_t old;gb_scalar discarded;
    if(!load(m,PAT+16,4,FULL,&old,0x93fc))return 0;
    if(old){
        if(!rom(m,104,0x9408,old,0,1,&discarded)||!store(m,PAT+16,0,4,0x940e)||!store(m,PAT+12,0,4,0x9416))return 0;
        if(!pattern_stop(m,discarded.value,&discarded))return 0;
    }
    return rom(m,112,0x9430,count*UINT32_C(6),0,1,out)&&need(m,out,FULL,0x9430,0);
}
static int pattern_submit(gh_model *m,uint32_t argument,gb_scalar *out){uint32_t cfg,enabled,registered;gb_scalar state;
    if(!load(m,TF_GP+84,4,FULL,&cfg,0x938c)||!load(m,cfg+2,1,255,&enabled,0x938e)||!load(m,PAT+4,1,255,&registered,0x9396))return 0;
    if(enabled|registered){
        if(!store(m,PAT+6,0,1,0x93a2)||!store(m,PAT+5,0,1,0x93aa)||!store(m,PAT,0,4,0x93b2))return 0;
        if(!mmio_write(m,0x40000424,0,0x93ba)||!mmio_read(m,0x40000400,0x93be,&state)||!mmio_write(m,0x40000400,(uint16_t)(state.value|1),0x93c6))return 0;
    }
    out->value=argument;out->known=FULL;return 1;
}
static int pattern_build(gh_model *m,int postsave,gb_scalar *out){gb_scalar allocated;uint32_t p;unsigned i;
    static const uint16_t saved_values[7]={1165,130,0,1465,150,0,0};
    static const unsigned saved_order[7]={0,1,3,2,4,5,6};
    static const uint32_t saved_site[7]={0x9602,0x960a,0x9612,0x961c,0x9620,0x9624,0x9628};
    static const uint16_t error_values[7]={435,80,80,435,130,0,0};
    static const unsigned error_order[7]={0,3,1,2,4,5,6};
    static const uint32_t error_site[7]={0x94fc,0x9504,0x950e,0x9512,0x9516,0x951a,0x951e};
    if(!pattern_allocate(m,3,&allocated))return 0;p=allocated.value;
    if(!store(m,PAT+16,p,4,postsave?0x95f8:0x94f2))return 0;
    if(!p){*out=allocated;return 1;}
    for(i=0;i<7;i++){
        unsigned index=postsave?saved_order[i]:error_order[i];
        uint16_t v=postsave?saved_values[index]:error_values[index];
        if(!store(m,p+2*index,v,2,postsave?saved_site[i]:error_site[i]))return 0;
    }
    return pattern_submit(m,p,out);
}
static int recognized(uint32_t va){if(da_recognizes(va))return 1;switch(va){case 0x908e:case 0x13be8:case 0x13d9c:case 0x95ec:case 0x13a62:case 0x13b5c:case 0x133fa:case 0x13156:case 0x81aa:case 0x81b0:case 0x93ee:case 0x93cc:case 0x9388:case 0x94e6:return 1;default:return 0;}}
static int body(gh_model *,uint32_t,uint32_t,gb_scalar *);
static int register_body(gh_model *m,uint32_t cb,uint32_t a1,uint16_t a2,gb_scalar *out){const uint32_t args[3]={0,a1,a2};
    if(!store(m,PAT+4,1,1,0x94d8)||!store(m,PAT+8,a2,2,0x94dc)||!store(m,PAT+12,a1,4,0x94e0))return 0;
    return recognized(cb)?body(m,cb,0,out):request(m,GH_NATIVE,cb,0x94e4,args,3,0,out);
}
static int activation_report(gh_model *m,gb_scalar *out){unsigned i;uint32_t h,mode,auth;
    for(i=0;i<2;i++){
        uint32_t a=AUTH+4*i;
        if(!load(m,a+2,2,65535,&h,i?0x13ddc:0x13da8))return 0;if(h==65534)continue;
        if(!load(m,a+5,1,255,&mode,i?0x13de8:0x13dba))return 0;if(mode)continue;
        if(!load(m,a+4,1,255,&auth,i?0x13df2:0x13dc4))return 0;if(!auth)continue;
        /* Re-read handle after gates, matching native13DCE/13DFC load. */
        if(!load(m,a+2,2,65535,&h,i?0x13dfc:0x13dce)||!reply_af2(m,(uint16_t)h,i?0x13e06:0x13dd8))return 0;
    }
    return register_body(m,0x94e6,0,1,out);
}
/* R23 fixed-BIN DND core. ROM calls remain typed external contracts.
   Ordinary returns are only defined for the task mask and transparent readers. */
static int dnd_cfg(gh_model *m,unsigned offset,uint32_t mask,uint32_t *v,uint32_t ptrsite,uint32_t site){
    uint32_t p;return load(m,TF_GP+84,4,FULL,&p,ptrsite)&&load(m,p+offset,1,mask,v,site);
}
static int dnd_rom3(gh_model *m,uint32_t offset,uint32_t site,uint32_t a0,uint32_t a1,uint32_t a2,gb_scalar *out){
    const uint32_t a[3]={a0,a1,a2};return request(m,GH_ROM,offset,site,a,3,0,out);
}
static int dnd_gate(gh_model *m,uint32_t channel,uint32_t *out){
    uint32_t cfg,value;
    if(!dnd_cfg(m,4,8,&cfg,0x8218,0x821a))return 0;
    *out=0;if((cfg&8)||channel>2)return 1;
    if(!load(m,TF_GP+193+channel,1,255,&value,0x8232))return 0;
    *out=value<3;return 1;
}
static int dnd_interval(gh_model *m){
    uint32_t enabled,n,cfg,gate,priority,base,mod,task;gb_scalar q;
    if(!load(m,TF_GP+364,1,255,&enabled,0x843a))return 0;if(!enabled)return 1;
    if(!dnd_cfg(m,3,15,&n,0x16f5c,0x16f60))return 0;
    if((n&15)==15){
        if(!dnd_gate(m,1,&gate))return 0;
        if(gate){
            if(!dnd_cfg(m,8,16,&cfg,0x16fde,0x16fe0))return 0;if(!(cfg&16))return 1;
            if(!load(m,TF_GP+180,1,255,&priority,0x9edc))return 0;if(!priority)return 1;
        }
    }
    if(!dnd_cfg(m,3,15,&n,0x16f6a,0x16f6c))return 0;n&=15;if(n==15)n=1;
    if(!rom(m,56,0x16f80,0,0,0,&q))return 0;
    base=n<=1?2000:n==2?3000:(n-2)*5000;mod=n<=1?1001:n==2?2001:5001;
    if(!dnd_cfg(m,4,1,&cfg,0x16f94,0x16f96))return 0;
    if(cfg&1){if(!need(m,&q,FULL,0x16f9e,0))return 0;base+=q.value%mod;}
    if(!load(m,TF_GP+365,1,255,&task,0x16fac)||!dnd_rom3(m,88,0x16fbc,task,1,(base*1000)/625,NULL))return 0;
    if(!load(m,TF_GP+365,1,255,&task,0x16fc8))return 0;
    return dnd_rom3(m,88,0x16fd4,task,4,80,NULL);
}
static int dnd_feedback(gh_model *m,uint32_t raw){
    const uint32_t a[1]={raw?250u:2u};return request(m,GH_NATIVE,0x9432,0x977a,a,1,0,NULL);
}
static int dnd_clear(gh_model *m,gb_scalar *out){
    return store(m,0x2000bfb4,0,1,0x1049e)&&cancel(m,0x1049a,out);
}
static int dnd_enable(gh_model *m,uint32_t raw,uint32_t feedback){
    uint32_t eligible,cfg,task;gb_scalar ignored;
    if(raw){if(!load(m,TF_GP+175,1,255,&eligible,0x81aa))return 0;if(!eligible)return 1;}
    if(!store(m,TF_GP+364,raw,1,0x17056)||!dnd_interval(m))return 0;
    if(feedback&&!dnd_feedback(m,raw))return 0;
    if(raw){
        if(!dnd_cfg(m,7,7,&cfg,0x1706c,0x1706e))return 0;cfg&=7;if(!cfg)return 1;
        if(!load(m,TF_GP+365,1,255,&task,0x17090))return 0;
        return dnd_rom3(m,88,0x17098,task,2,cfg*UINT32_C(960000),NULL);
    }
    if(!load(m,TF_GP+365,1,255,&task,0x170b2)||!rom(m,92,0x170b6,task,2,2,NULL))return 0;
    if(!load(m,TF_GP+365,1,255,&task,0x170bc)||!rom(m,92,0x170c0,task,1,2,NULL))return 0;
    if(!schedule(m,0x13b5c,20,0x170d0,NULL))return 0;
    return dnd_clear(m,&ignored);
}
/* R24 adapter: the exact same freestanding action source is also compiled
   alone for RV32. Its callbacks retain this host model's knowledge boundary. */
static da_flow action_flow(gb_flow f){return f==GB_RETURNED?DA_RETURNED:f==GB_TRANSFER?DA_TRANSFER:DA_HALT;}
static da_flow action_read(void *p,uint32_t address,unsigned width,uint32_t mask,uint32_t site,uint32_t *out){
 gh_model *m=(gh_model *)p;return load(m,address,width,mask,out,site)?DA_RETURNED:action_flow(m->flow);
}
static da_flow action_write(void *p,uint32_t address,uint32_t value,unsigned width,uint32_t site){
 gh_model *m=(gh_model *)p;return store(m,address,value,width,site)?DA_RETURNED:action_flow(m->flow);
}
static da_flow action_call(void *p,da_kind kind,uint32_t target,uint32_t site,const uint32_t *args,unsigned count,da_scalar *out){
 gh_model *m=(gh_model *)p;gb_scalar value={0,0};int ok;
 if(kind==DA_NATIVE&&target==0x16f4a&&count==0){
  ok=dnd_interval(m);
  if(!ok&&m->flow==GB_TRANSFER&&!m->boundary_va){m->boundary_va=m->last_request.callsite;m->boundary_address=0;}
 }
 else ok=request(m,kind==DA_ROM?GH_ROM:GH_NATIVE,target,site,args,count,0,&value);
 out->value=value.value;out->known=value.known;return ok?DA_RETURNED:action_flow(m->flow);
}
static da_flow action_schedule(void *p,uint32_t callback,uint32_t ticks,uint32_t site){
 gh_model *m=(gh_model *)p;return schedule(m,callback,ticks,site,NULL)?DA_RETURNED:action_flow(m->flow);
}
static int actions_body(gh_model *m,uint32_t entry,uint32_t raw,gb_scalar *out){
 da_machine machine;da_backend io;da_scalar result;da_flow f;
 io.context=m;io.read=action_read;io.write=action_write;io.call=action_call;io.schedule=action_schedule;
 da_init(&machine,&io);f=da_run(&machine,entry,raw,&result);
 out->value=result.value;out->known=result.known;
 if(f!=DA_RETURNED){
  /* Keep a deeper implemented helper's location; DA records B594 only as
     its declared native-callee edge when it cannot inspect that helper. */
  if(m->flow==GB_RETURNED||!m->boundary_va){m->boundary_va=machine.boundary_va;m->boundary_address=machine.boundary_address;}
  m->flow=f==DA_TRANSFER?GB_TRANSFER:GB_HALT;return 0;
 }
 return 1;
}

static int dnd_task(gh_model *m,uint32_t events,gb_scalar *out){
    uint32_t p,cfg,mode,value,selected;gb_scalar ignored;
    if(events&1){
        if(!dnd_interval(m)||!load(m,TF_GP+84,4,FULL,&p,0x170fa)||
           !load(m,p+8,1,15,&selected,0x170fe)||!load(m,p+3,1,15,&cfg,0x17102))return 0;
        selected&=15;
        if((cfg&15)==15){if(!load(m,0x2000bfb1,1,255,&mode,0x8298))return 0;if(mode==1&&selected>3)selected=3;}
        if(!actions_body(m,0xa212,selected,&ignored))return 0;
        out->value=events^1u;
    }else if(events&2){
        if(!dnd_cfg(m,4,16,&cfg,0x17144,0x17146))return 0;
        value=0;if((cfg&16)&&!load(m,0x2000bee0,1,255,&value,0xab16))return 0;
        if(!value&&!dnd_enable(m,0,1))return 0;out->value=events^2u;
    }else if(events&4){
        if(!body(m,0x13b5c,0,&ignored))return 0;out->value=events^4u;
    }else out->value=0;
    out->known=FULL;return 1;
}
static int dnd_body(gh_model *m,uint32_t entry,uint32_t a0,uint32_t a1,gb_scalar *out){
    uint32_t value,task;gb_scalar registration;
    switch(entry){
    case 0x16f4a:return dnd_interval(m);
    case 0x17024:
        if(!load(m,TF_GP+364,1,255,&value,0x843a))return 0;if(!value)return 1;
        if(!load(m,TF_GP+365,1,255,&task,0x17038))return 0;
        return rom(m,80,0x17040,task,1,2,NULL);
    case 0x17048:return dnd_enable(m,a0,a1);
    case 0x170e2:return dnd_task(m,a1,out);
    case 0x17176:
        if(!dnd_rom3(m,72,0x1718a,TF_GP+364,0,1,NULL)||!rom(m,128,0x17198,0x170e2,0,1,&registration))return 0;
        if(!need(m,&registration,255,0x1719a,0)||!store(m,TF_GP+365,registration.value,1,0x1719a))return 0;
        if(!dnd_cfg(m,6,1,&value,0x171a2,0x171a4))return 0;
        return !(value&1)||dnd_enable(m,1,0);
    default:return halt(m,entry,0);
    }
}
static int dnd_entry(uint32_t va){
    return va==0x16f4a||va==0x17024||va==0x17048||va==0x170e2||va==0x17176;
}
static int body(gh_model *m,uint32_t entry,uint32_t argument,gb_scalar *out){gb_scalar ignored;uint32_t eligible;
    if(da_recognizes(entry))return actions_body(m,entry,argument,out);
    switch(entry){
    case 0x908e:return cancel(m,argument,out);
    case 0x133fa:return pending(m,out);
    case 0x13b5c:return mode0(m,out);
    case 0x13156:if(!store(m,AUTH,0,1,0x1315a))return 0;out->value=argument;out->known=FULL;return 1;
    case 0x13a62:return mode1(m,argument,out);
    case 0x13d9c:return activation_report(m,out);
    case 0x95ec:return pattern_build(m,1,out);
    case 0x94e6:return pattern_build(m,0,out);
    case 0x9388:return pattern_submit(m,argument,out);
    case 0x93cc:return pattern_stop(m,argument,out);
    case 0x93ee:return pattern_allocate(m,argument,out);
    case 0x81aa:if(!load(m,TF_GP+175,1,255,&eligible,0x81aa))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0x81b0:return clock_value(m,out);
    case 0x843a:if(!load(m,TF_GP+364,1,255,&eligible,0x843a))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0x8214:if(!dnd_gate(m,argument,&eligible))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0x8294:if(!load(m,0x2000bfb1,1,255,&eligible,0x8298))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0x9edc:if(!load(m,TF_GP+180,1,255,&eligible,0x9edc))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0xab12:if(!load(m,0x2000bee0,1,255,&eligible,0xab16))return 0;out->value=eligible;out->known=FULL;return 1;
    case 0x1049a:return dnd_clear(m,out);
    case 0x9770:return dnd_feedback(m,argument);
    case 0x13be8:
        if(!cancel(m,0x13be8,&ignored)||!mode0(m,&ignored)||!load(m,TF_GP+175,1,255,&eligible,0x81aa))return 0;
        if(!eligible)return schedule(m,0x13d9c,300,0x13c18,out);
        out->value=eligible;out->known=FULL;return 1;
    default:return halt(m,entry,0);
    }
}
void gh_init(gh_model *m,tf_model *ram,const gh_backend *io){memset(m,0,sizeof(*m));m->memory=ram;if(io)m->backend=*io;m->flow=GB_RETURNED;}
gb_flow gh_dispatch_pair(gh_model *m,uint32_t entry,uint32_t arg,uint32_t a1,gb_scalar *out){if(m->flow==GB_TRANSFER)return m->flow;gb_scalar ignored={0,0};m->entry=entry;m->argument=arg;m->recognized=(uint8_t)(recognized(entry)||dnd_entry(entry)||entry==0x843a||entry==0x8214||entry==0x8294||entry==0x9edc||entry==0xab12||entry==0x1049a||entry==0x9770);m->flow=GB_RETURNED;m->boundary_va=m->boundary_address=0;
    if(!out)out=&ignored;out->value=0;out->known=0;
    if(!m->memory)halt(m,entry,0);else if(dnd_entry(entry))dnd_body(m,entry,arg,a1,out);else body(m,entry,arg,out);return m->flow;
}
gb_flow gh_dispatch(gh_model *m,uint32_t entry,uint32_t arg,gb_scalar *out){return gh_dispatch_pair(m,entry,arg,0,out);}
gb_flow gh_pattern_register(gh_model *m,uint32_t cb,uint32_t value_a1,uint16_t value_a2,gb_scalar *out){if(m->flow==GB_TRANSFER)return m->flow;gb_scalar ignored={0,0};m->entry=0x94cc;m->argument=cb;m->recognized=1;m->flow=GB_RETURNED;m->boundary_va=m->boundary_address=0;
    if(!out)out=&ignored;out->value=0;out->known=0;
    if(!m->memory)halt(m,0x94cc,0);else register_body(m,cb,value_a1,value_a2,out);return m->flow;
}
