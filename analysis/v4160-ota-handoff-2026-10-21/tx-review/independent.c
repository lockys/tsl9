#include "apk_tx.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks,groups;
#define Q(x) do{checks++;if(!(x)){fprintf(stderr,"own line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static void conn(at_sender *s){s->transport.notify=1;s->transport.device_id="own-d";s->transport.service_id="own-s";s->transport.characteristic_id="own-c";}
static void bytes(void){
 unsigned cmd,i,k;size_t n;uint8_t p[513],b[519];const size_t lens[]={0,1,255,256,513};groups++;
 for(i=0;i<513;i++)p[i]=(uint8_t)(i*37u+11u);
 for(cmd=0;cmd<256;cmd++)for(k=0;k<5;k++){
  unsigned sum=cmd+(unsigned)((lens[k]/256)%256)+(unsigned)(lens[k]%256);
  Q(at_encode((uint8_t)cmd,p,lens[k],b,sizeof b,&n)==AT_OK);
  Q(n==lens[k]+6&&b[0]==85&&b[1]==127&&b[2]==cmd);
  Q(b[3]==lens[k]/256&&b[4]==lens[k]%256);
  for(i=0;i<lens[k];i++){sum+=p[i];Q(b[5+i]==p[i]);}
  Q(b[n-1]==(sum%256));
 }
}
static void chunks(void){
 uint8_t p[35],b[41],expected[41],saved[7];at_sender s;at_observation o;size_t n,at=0;unsigned i;groups++;
 for(i=0;i<35;i++)p[i]=(uint8_t)(3u*i);Q(at_encode(91,p,35,expected,sizeof expected,&n)==AT_OK);
 at_init(&s,b,sizeof b);conn(&s);s.transport.mtu=7;o=at_begin(&s,91,p,35);memcpy(saved,o.value,7);
 memset(p,0xee,sizeof p);s.transport.mtu=244;s.transport.write_no_response=1;
 while(o.kind==AT_WRITE){Q(o.value_defined&&o.length==(n-at>7?7:n-at));Q(!memcmp(o.value,expected+at,o.length));at+=o.length;o=at_success(&s);}
 Q(at==41&&s.index==6&&o.kind==AT_IDLE);Q(!memcmp(saved,expected,7));
}
static void failures(void){
 uint8_t b[60],p[43]={0};at_sender s;at_observation o;unsigned i;groups++;
 at_init(&s,b,sizeof b);conn(&s);s.transport.mtu=10;o=at_begin(&s,1,p,sizeof p);Q(o.kind==AT_WRITE);
 for(i=0;i<9;i++)o=at_failure(&s);Q(o.retry_count==9&&o.kind==AT_WRITE);
 s.transport.device_id="";o=at_failure(&s);Q(o.kind==AT_DISCONNECTED&&s.retry_count==9&&s.index==0);
 o=at_success(&s);Q(o.kind==AT_DISCONNECTED&&s.index==1&&s.retry_count==9);
 conn(&s);o=at_failure(&s);Q(o.kind==AT_IDLE&&s.retry_count==10&&s.index==1);
 o=at_success(&s);Q(o.kind==AT_WRITE&&o.index==2&&o.retry_count==0&&o.length==10);
}
static void stale(void){
 uint8_t b[80],p[50]={0},retained[20];at_sender s;at_observation a,o;groups++;
 at_init(&s,b,sizeof b);conn(&s);a=at_begin(&s,7,p,50);memcpy(retained,a.value,20);
 s.transport.mtu=244;o=at_begin(&s,8,NULL,0);Q(o.kind==AT_WRITE&&s.chunks==1);
 o=at_success(&s);Q(o.kind==AT_IDLE&&s.index==1);
 o=at_failure(&s);Q(o.kind==AT_WRITE&&!o.value_defined&&o.length==0&&s.retry_count==1);
 s.transport.notify=0;o=at_begin(&s,9,p,50);Q(o.kind==AT_DISCONNECTED&&s.index==0&&s.retry_count==1);
 conn(&s);o=at_failure(&s);Q(o.kind==AT_WRITE&&o.value_defined&&o.retry_count==2&&o.value[2]==9);
 Q(retained[2]==7); /* retained copied submission survives backing-store reuse */
}
static void progress_boundary(void){
 uint8_t b[8],copy[8];at_sender s,before;at_observation o;groups++;
 at_init(&s,b,sizeof b);conn(&s);o=at_begin(&s,1,NULL,0);Q(o.kind==AT_WRITE);o=at_failure(&s);Q(s.retry_count==1);
 s.transport.mtu=0;s.transport.notify=0;o=at_begin(&s,2,NULL,0);
 Q(o.kind==AT_BOUNDARY&&o.status==AT_NO_PROGRESS&&s.index==0&&s.retry_count==1&&s.chunks==0&&s.wire_length==6);
 Q(b[2]==2); /* framing happened before observed non-progress, no fake send */
 memcpy(copy,b,sizeof b);before=s;
 Q(at_success(&s).status==AT_NO_PROGRESS);Q(at_failure(&s).status==AT_NO_PROGRESS);
 Q(at_begin(&s,9,NULL,0).status==AT_NO_PROGRESS);
 Q(!memcmp(copy,b,sizeof b)&&!memcmp(&before,&s,sizeof s));
 at_init(&s,b,sizeof b);conn(&s);s.transport.mtu=-1;o=at_begin(&s,3,NULL,0);
 Q(o.status==AT_NO_PROGRESS&&s.stalled);
}
static void boundary(void){
 uint8_t b[16],before[16],p[4]={1,2,3,4};size_t n=77;at_sender s;at_observation o;groups++;
 memset(b,0x9a,sizeof b);memcpy(before,b,sizeof b);
 Q(at_encode(1,p,4,b,9,&n)==AT_CAPACITY&&n==77&&!memcmp(b,before,16));
 Q(at_encode(1,NULL,4,b,16,&n)==AT_DOMAIN&&n==77&&!memcmp(b,before,16));
 o=at_begin(NULL,1,NULL,0);Q(o.kind==AT_BOUNDARY&&o.status==AT_DOMAIN);
 at_init(&s,NULL,16);o=at_begin(&s,1,NULL,0);Q(o.kind==AT_BOUNDARY&&!s.initialized);
 Q(at_success(NULL).status==AT_DOMAIN&&at_failure(NULL).status==AT_DOMAIN);
}
static void uid(void){
 uint8_t p[32],out[14];unsigned n,i;groups++;
 for(i=0;i<32;i++)p[i]=(uint8_t)(0x20+i);
 for(n=0;n<=32;n++){memset(out,0x77,14);Q(at_uid14(1,p,n,out)==AT_OK);for(i=0;i<14;i++)Q(out[i]==(n<18?0:p[4+i]));}
 memset(out,0x88,14);Q(at_uid14(0,p,32,out)==AT_DOMAIN&&out[0]==0x88);
 Q(at_uid14(1,NULL,0,out)==AT_OK&&out[0]==0&&out[13]==0);
}
static void reset(void){
 uint8_t b[80],p[35]={0};at_sender s;at_observation o;groups++;
 at_init(&s,b,sizeof b);conn(&s);s.transport.mtu=7;o=at_begin(&s,1,p,35);Q(o.kind==AT_WRITE);
 o=at_failure(&s);Q(s.retry_count==1);at_transport_init(&s,NULL);
 Q(!s.transport.notify&&s.transport.mtu==20&&s.stride==7&&s.chunks==6&&s.index==0&&s.retry_count==1);
 o=at_success(&s);Q(o.kind==AT_DISCONNECTED&&s.index==1&&s.retry_count==1);
 conn(&s);s.transport.characteristic_id="next-c";o=at_failure(&s);
 Q(o.kind==AT_WRITE&&o.length==7&&o.index==1&&o.retry_count==2&&!strcmp(o.characteristic_id,"next-c"));
}
int main(void){bytes();chunks();failures();stale();progress_boundary();boundary();uid();reset();printf("{\"passed\":true,\"groups\":%u,\"checks\":%u,\"synthetic_only\":true}\n",groups,checks);return 0;}
