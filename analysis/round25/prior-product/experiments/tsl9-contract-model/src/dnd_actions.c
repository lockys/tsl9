#include "dnd_actions.h"
#define GP UINT32_C(0x20004000)
#define CFG_SLOT (GP+84u)
#define FULL UINT32_MAX
static int accept(da_machine *m,da_flow f,uint32_t site,uint32_t address){
 if(f==DA_RETURNED)return 1;m->flow=f;m->boundary_va=site;m->boundary_address=address;return 0;
}
static int read_value(da_machine *m,uint32_t address,unsigned width,uint32_t mask,uint32_t site,uint32_t *out){
 *out=0;return accept(m,m->io.read?m->io.read(m->io.context,address,width,mask,site,out):DA_HALT,site,address);
}
static int write_value(da_machine *m,uint32_t address,uint32_t value,uint32_t site){
 return accept(m,m->io.write?m->io.write(m->io.context,address,value,1,site):DA_HALT,site,address);
}
static int cfg_value(da_machine *m,unsigned offset,uint32_t mask,uint32_t ptrsite,uint32_t site,uint32_t *out){
 uint32_t p;return read_value(m,CFG_SLOT,4,FULL,ptrsite,&p)&&read_value(m,p+offset,1,mask,site,out);
}
static int schedule_value(da_machine *m,uint32_t cb,uint32_t delay,uint32_t site){
 return accept(m,m->io.schedule?m->io.schedule(m->io.context,cb,delay,site):DA_HALT,site,cb);
}
static int native_interval(da_machine *m){
 da_scalar ignored={0,0};
 return accept(m,m->io.call?m->io.call(m->io.context,DA_NATIVE,0x16f4a,0xb594,0,0,&ignored):DA_HALT,0xb594,0);
}
static int random_bit(da_machine *m,uint32_t *out){
 da_scalar r={0,0};
 if(!accept(m,m->io.call?m->io.call(m->io.context,DA_ROM,56,0xa1c2,0,0,&r):DA_HALT,0xa1c2,0))return 0;
 if(!(r.known&1))return accept(m,DA_HALT,0xa1c4,0);
 *out=r.value&1;return 1;
}
static int gear_request(da_machine *m){
 return write_value(m,0x2000bf34,1,0xcec8)&&write_value(m,0x2000bf35,3,0xcecc)&&
        write_value(m,0x2000bf36,0,0xced0)&&write_value(m,0x2000bf37,1,0xced4);
}
static int select_pending(da_machine *m){
 uint32_t branch,value,blocked,request;
 if(!read_value(m,GP+188,1,255,0xa192,&branch))return 0;
 if(!branch){
  if(!read_value(m,GP+182,1,255,0xa198,&blocked))return 0;if(blocked)return 1;
  if(!read_value(m,GP+186,1,255,0xa19e,&value))return 0;request=value?3u:1u;
 }else{
  if(!read_value(m,GP+186,1,255,0xa1f8,&value))return 0;
  request=branch==3?(value?10u:12u):(value?11u:9u);
 }
 return write_value(m,0x2000bf0c,request,0xb578);
}
static int mode_one(da_machine *m,uint32_t raw){
 uint32_t priority,count,p,cfg,old,value;
 if(!read_value(m,GP+180,1,255,0xa12c,&priority))return 0;
 if(priority){
  if(!raw)return 1;if(!read_value(m,0x2000bee0,1,255,0xab16,&value))return 0;
  return !value||gear_request(m);
 }
 if(!read_value(m,GP+187,1,255,0xa14c,&count))return 0;
 if(!raw){
  if(!count)return 1;count=(count-1)&255u;
  if(!write_value(m,GP+187,count,0xa1d4))return 0;if(count)return 1;
  if(!read_value(m,GP+186,1,255,0xa1da,&value)||!write_value(m,GP+186,value==0,0xa1e2))return 0;
  return select_pending(m);
 }
 if(count)return 1;
 if(!write_value(m,GP+187,raw,0xa154)||!read_value(m,CFG_SLOT,4,FULL,0xa15c,&p)||
    !read_value(m,p+4,1,192,0xa160,&cfg))return 0;
 switch((cfg>>6)&3){
 case 0:if(!write_value(m,GP+188,0,0xa174))return 0;break;
 case 1:if(!write_value(m,GP+188,1,0xa1b2))return 0;break;
 case 2:
  if(!read_value(m,GP+188,1,255,0xa1aa,&old)||!write_value(m,GP+188,old==0,0xa1b2))return 0;break;
 default:if(!write_value(m,GP+188,3,0xa1b2))return 0;break;
 }
 if(!read_value(m,p+9,1,3,0xa178,&cfg))return 0;
 switch(cfg&3){
 case 0:if(!write_value(m,GP+186,0,0xa18e))return 0;break;
 case 1:if(!write_value(m,GP+186,1,0xa1e2))return 0;break;
 case 2:break;
 default:
  if(!random_bit(m,&value)||!write_value(m,GP+186,value,0xa1c6))return 0;break;
 }
 return select_pending(m);
}
static int alternate_duration(da_machine *m,uint32_t raw){
 if(!raw)raw=1;
 return write_value(m,0x2000bfb4,1,0x106a4)&&schedule_value(m,0x1049a,raw*UINT32_C(1000),0x106b4);
}
static int selector_value(da_machine *m,uint32_t *out){
 uint32_t value;if(!cfg_value(m,5,3,0x81e2,0x81e4,&value))return 0;
 *out=(value&3)+1;return 1;
}
static int gate_two(da_machine *m,uint32_t *out){
 uint32_t value;if(!cfg_value(m,4,8,0x8218,0x821a,&value))return 0;
 *out=0;if(value&8)return 1;
 if(!read_value(m,GP+195,1,255,0x8232,&value))return 0;*out=value<3;return 1;
}
static int action(da_machine *m,uint32_t raw){
 uint32_t mode,selector,gate,cfg,count,delay;
 if(!read_value(m,0x2000bfb1,1,255,0x8298,&mode))return 0;
 if(mode!=1)return alternate_duration(m,raw);
 if(!selector_value(m,&selector))return 0;
 if((selector&1)&&!mode_one(m,raw))return 0;
 if(!(selector&2))return 1;
 if(!gate_two(m,&gate))return 0;if(!gate||!raw)return 1;
 if(!cfg_value(m,3,15,0xa248,0xa24c,&cfg))return 0;if((cfg&15)==15)return 1;
 delay=raw*UINT32_C(1000);
 if(!read_value(m,GP+184,1,3,0xa25e,&count)||!write_value(m,GP+184,(count+1)&3,0xa268)||
    !write_value(m,GP+183,1,0xa272))return 0;
 return schedule_value(m,0x9e8e,delay,0xa284);
}
static int priority_refresh(da_machine *m){
 uint32_t cfg,observed,value=0;
 if(!cfg_value(m,8,16,0x9e98,0x9e9a,&cfg))return 0;
 if(cfg&16){
  if(!read_value(m,0x2000bee0,1,255,0xab16,&observed))return 0;
  if(observed){if(!read_value(m,GP+354,1,1,0x9eb8,&value))return 0;value^=1;}
 }
 return write_value(m,GP+180,value&1,(cfg&16)?0x9ec4u:0x9ea6u);
}
static int priority_reset(da_machine *m){
 uint32_t cfg,observed,alternate;
 if(!write_value(m,GP+180,0,0x9ee2)||!cfg_value(m,8,16,0x9eea,0x9eec,&cfg))return 0;
 if(!(cfg&16))return 1;
 if(!read_value(m,0x2000bee0,1,255,0xab16,&observed))return 0;if(!observed)return 1;
 if(!read_value(m,GP+354,1,255,0x9efe,&alternate))return 0;if(alternate)return 1;
 return schedule_value(m,0x9e94,10000,0x9f1a);
}
static int pending_setter(da_machine *m,uint32_t raw){
 if(((raw-1u)&255u)>17u)return 1;
 if(!native_interval(m))return 0;
 if((raw<=11||raw==18)&&!priority_reset(m))return 0;
 return write_value(m,0x2000bf0c,raw,0xb5ac);
}
void da_init(da_machine *m,const da_backend *io){
 m->io.context=io?io->context:0;m->io.read=io?io->read:0;m->io.write=io?io->write:0;
 m->io.call=io?io->call:0;m->io.schedule=io?io->schedule:0;
 m->flow=DA_RETURNED;m->boundary_va=0;m->boundary_address=0;
}
int da_recognizes(uint32_t entry){
 switch(entry){case 0x81de:case 0x9e8e:case 0x9e94:case 0x9ee2:case 0xa128:case 0xa20e:
 case 0xa212:case 0xb574:case 0xb57e:case 0x10692:return 1;default:return 0;}
}
da_flow da_run(da_machine *m,uint32_t entry,uint32_t raw,da_scalar *out){
 da_scalar ignored={0,0};uint32_t value;
 if(m->flow==DA_TRANSFER)return m->flow;
 m->flow=DA_RETURNED;m->boundary_va=0;m->boundary_address=0;
 if(!out)out=&ignored;out->value=0;out->known=0;
 switch(entry){
 case 0x81de:if(selector_value(m,&value)){out->value=value;out->known=FULL;}break;
 case 0x9e8e:write_value(m,GP+183,0,0x9e8e);break;
 case 0x9e94:priority_refresh(m);break;
 case 0x9ee2:priority_reset(m);break;
 case 0xa128:mode_one(m,raw);break;
 case 0xa20e:mode_one(m,1);break;
 case 0xa212:action(m,raw);break;
 case 0xb574:write_value(m,0x2000bf0c,raw,0xb578);break;
 case 0xb57e:pending_setter(m,raw);break;
 case 0x10692:alternate_duration(m,raw);break;
 default:accept(m,DA_HALT,entry,0);break;
 }
 return m->flow;
}
