#include "runtime_memory_layout.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
static unsigned checks,failures;
#define CK(x) do { ++checks; if (!(x)) { ++failures; printf("FAIL %u\n",(unsigned)__LINE__); } } while(0)
static uint32_t rd32(const unsigned char *p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void wr32(unsigned char *p,uint32_t x){p[0]=(unsigned char)x;p[1]=(unsigned char)(x>>8);p[2]=(unsigned char)(x>>16);p[3]=(unsigned char)(x>>24);}
/* Fixture encoders modify address immediates only; they execute no instruction. */
static void setpair(unsigned char *p,unsigned off,uint32_t pc,uint32_t target){
 uint32_t d=target-(pc+off),hi=(d+UINT32_C(0x800))&UINT32_C(0xfffff000),lo=d-hi;
 wr32(p+off,(rd32(p+off)&UINT32_C(0xfff))|hi);
 wr32(p+off+4,(rd32(p+off+4)&UINT32_C(0xfffff))|((lo&4095u)<<20));
}
static void setaddi(unsigned char *p,unsigned off,unsigned imm){wr32(p+off,(rd32(p+off)&UINT32_C(0xfffff))|((imm&4095u)<<20));}
static void setjal(unsigned char *p,unsigned off,uint32_t pc,uint32_t target){
 uint32_t d=target-(pc+off),w=rd32(p+off)&4095u;
 w|=((d>>20)&1u)<<31|((d>>1)&1023u)<<21|((d>>11)&1u)<<20|((d>>12)&255u)<<12;wr32(p+off,w);
}
static int allzero(const rml_layout *p){const unsigned char *b=(const unsigned char *)p;size_t n;for(n=0;n<sizeof(*p);++n)if(b[n])return 0;return 1;}
static uint32_t codeonly(const char *name,long off,unsigned char *p){FILE *f=fopen(name,"rb");long end;int ok;if(!f)return 0;if(fseek(f,0,SEEK_END)){fclose(f);return 0;}end=ftell(f);ok=fseek(f,off,SEEK_SET)==0&&fread(p,1,148,f)==148;fclose(f);return ok&&end>0?(uint32_t)end:0;}
static rml_status decode(const unsigned char *p,uint32_t n,uint32_t pc,uint32_t base,uint32_t bytes,rml_layout *o){return rml_decode_reset(p,(size_t)n,pc,base,bytes,o);}
static void rejection(unsigned char *p,uint32_t n,uint32_t pc,uint32_t base,uint32_t bytes,rml_status expected){rml_layout o;memset(&o,0xa5,sizeof(o));CK(decode(p,n,pc,base,bytes,&o)==expected);CK(allzero(&o));}
int main(int argc,char **argv){
 unsigned char boot[148],run[148],x[148];uint32_t bn,rn;unsigned i;int good;rml_layout b,r,v;
 if(argc!=3)return 2;bn=codeonly(argv[1],0x1bd8L,boot);rn=codeonly(argv[2],0x103feL,run);if(!bn||!rn)return 3;
 memset(&b,0,sizeof(b));memset(&r,0,sizeof(r));CK(decode(boot,148,0x2bd8,0x1000,bn,&b)==RML_OK);CK(decode(run,148,0x183fe,0x8000,rn,&r)==RML_OK);
 good=b.data_bytes==104u&&r.data_bytes==136u&&b.bss_bytes==22840u&&r.bss_bytes==35016u;
 CK(good);CK(b.gp==UINT32_C(0x20004000)&&r.gp==b.gp&&b.sp==UINT32_C(0x20010000)&&r.sp==b.sp);
 CK(b.vector==0x1038u&&b.mtvec_value==0x103bu&&b.clock_entry==0x2c78u&&b.runtime_entry==0x1a52u&&b.rom_entry==0x40000u);
 CK(r.vector==0x8038u&&r.mtvec_value==0x803bu&&r.clock_entry==0x1849eu&&r.runtime_entry==0x8fe6u&&r.rom_entry==0x40000u);
 CK(b.numeric_gap_to_sp==26208u&&r.numeric_gap_to_sp==14000u);
 /* Classifier fixtures are numeric half-open spans, not memory accesses. */
 CK(rml_classify_range(&b,UINT32_C(0x20004000),104)==RML_RANGE_DATA);
 CK(rml_classify_range(&b,UINT32_C(0x20004068),22840)==RML_RANGE_BSS);
 CK(rml_classify_range(&b,UINT32_C(0x20004068),32)==RML_RANGE_BSS);
 CK(rml_classify_range(&r,UINT32_C(0x20004068),32)==RML_RANGE_DATA);
 CK(rml_classify_range(&r,UINT32_C(0x2000c034),384)==RML_RANGE_BSS);
 CK(rml_classify_range(&b,UINT32_C(0x2000c034),384)==RML_RANGE_OUTSIDE);
 CK(rml_classify_range(&r,UINT32_C(0x2000bebc),20)==RML_RANGE_BSS);
 CK(rml_classify_range(&b,UINT32_C(0x2000bebc),20)==RML_RANGE_OUTSIDE);
 CK(rml_classify_range(&r,UINT32_C(0x2000c790),10)==RML_RANGE_BSS);
 CK(rml_classify_range(&b,UINT32_C(0x2000c790),10)==RML_RANGE_OUTSIDE);
 CK(rml_classify_range(&b,UINT32_C(0x20004066),4)==RML_RANGE_CROSSES);
 CK(rml_classify_range(&b,UINT32_C(0x20003ffe),4)==RML_RANGE_CROSSES);
 CK(rml_classify_range(&b,b.bss_end,4)==RML_RANGE_OUTSIDE);
 CK(rml_classify_range(&b,b.data_start,b.bss_end-b.data_start)==RML_RANGE_CROSSES);
 CK(rml_classify_range(&b,UINT32_MAX,0)==RML_RANGE_EMPTY);
 CK(rml_classify_range(&b,UINT32_C(0xfffffff0),32)==RML_RANGE_WRAP);
 CK(rml_classify_range(NULL,0,4)==RML_RANGE_OUTSIDE);CK(rml_classify_range(NULL,0,0)==RML_RANGE_EMPTY);
 for(i=0;i<148u;++i)rejection(boot,i,0x2bd8,0x1000,bn,RML_BAD_ARGUMENT);
 rejection(boot,149,0x2bd8,0x1000,bn,RML_BAD_ARGUMENT);
 rejection(NULL,148,0x2bd8,0x1000,bn,RML_BAD_ARGUMENT);
 CK(decode(boot,148,0x2bd8,0x1000,bn,NULL)==RML_BAD_ARGUMENT);
 rejection(boot,148,0x2bd8,0x2bd8,147,RML_OUTSIDE_IMAGE);
 rejection(boot,148,0xfffffff0u,0xfffffff0u,148,RML_OUTSIDE_IMAGE);
 rejection(boot,148,0x2bd9,0x1000,bn,RML_BAD_LAYOUT);
 /* Corrupt fixed instruction/control fields, including the two trailing MRETs. */
 {static const unsigned sites[]={0,4,8,12,16,20,24,28,32,36,40,44,46,48,52,56,60,64,68,72,74,78,80,84,86,90,94,98,102,106,110,114,118,122,126,130,134,138,142,146};
  for(i=0;i<sizeof(sites)/sizeof(sites[0]);++i){memcpy(x,boot,148);x[sites[i]]^=1u;rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_PATTERN);}}
 memcpy(x,boot,148);setaddi(x,28,106);rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_LAYOUT);
 memcpy(x,boot,148);setaddi(x,52,108);rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_LAYOUT);
 memcpy(x,boot,148);setpair(x,56,0x2bd8,UINT32_C(0x20004064));rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_LAYOUT);
 memcpy(x,boot,148);setpair(x,8,0x2bd8,UINT32_C(0x20009000));rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_LAYOUT);
 memcpy(x,boot,148);setpair(x,102,0x2bd8,0x1039);rejection(x,148,0x2bd8,0x1000,bn,RML_BAD_LAYOUT);
 memcpy(x,boot,148);setpair(x,102,0x2bd8,0x1000u+bn-324u);rejection(x,148,0x2bd8,0x1000,bn,RML_OUTSIDE_IMAGE);
 memcpy(x,boot,148);setpair(x,16,0x2bd8,0x1000u+bn-100u);rejection(x,148,0x2bd8,0x1000,bn,RML_OUTSIDE_IMAGE);
 memcpy(x,boot,148);setpair(x,122,0x2bd8,0x1a53);rejection(x,148,0x2bd8,0x1000,bn,RML_OUTSIDE_IMAGE);
 /* Negative AUIPC/JAL deltas, still inside the supplied synthetic image extent. */
 memcpy(x,boot,148);setpair(x,16,0x2bd8,0x1800);setpair(x,122,0x2bd8,0x1800);setjal(x,118,0x2bd8,0x1100);CK(decode(x,148,0x2bd8,0x1000,bn,&v)==RML_OK);CK(v.data_load==0x1800u&&v.runtime_entry==0x1800u&&v.clock_entry==0x1100u);
 /* Unsigned high-bit addresses exercise modulo32 PC-pair arithmetic. */
 memcpy(x,boot,148);setpair(x,0,0x2bd8,UINT32_C(0xffffff00));setpair(x,8,0x2bd8,UINT32_C(0xfffffff0));setpair(x,56,0x2bd8,UINT32_C(0xffffffc0));CK(decode(x,148,0x2bd8,0x1000,bn,&v)==RML_OK);CK(v.gp==UINT32_C(0xffffff00)&&v.data_end==UINT32_C(0xffffff68)&&v.bss_bytes==88u&&v.numeric_gap_to_sp==48u);
 /* A relocated code PC with explicit re-encoded targets is a shape fixture only. */
 memcpy(x,boot,148);setpair(x,0,0x2dd8,b.gp);setpair(x,8,0x2dd8,b.sp);setpair(x,16,0x2dd8,b.data_load);setpair(x,56,0x2dd8,b.bss_end);setpair(x,102,0x2dd8,b.vector);setpair(x,122,0x2dd8,b.runtime_entry);setjal(x,118,0x2dd8,b.clock_entry);setjal(x,134,0x2dd8,b.rom_entry);CK(decode(x,148,0x2dd8,0x1000,bn,&v)==RML_OK);CK(v.gp==b.gp&&v.sp==b.sp&&v.data_load==b.data_load&&v.rom_entry==b.rom_entry&&v.reset==0x2dd8u);
 printf("INDEPENDENT_RESET_RESULT {\"checks\":%u,\"failures\":%u,\"passed\":%s,\"host_static_checker_only\":true}\n",checks,failures,failures?"false":"true");return failures?1:0;
}
