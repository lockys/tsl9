#include "runtime_memory_layout.h"
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
static unsigned checks,failures;
#define CHECK(x) do{checks++;if(!(x)){failures++;printf("FAIL line %u\n",(unsigned)__LINE__);}}while(0)
static int block(const char *path,long offset,unsigned char *out){
 FILE *f=fopen(path,"rb");int ok;if(!f)return 0;
 ok=fseek(f,offset,SEEK_SET)==0&&fread(out,1,148,f)==148;fclose(f);return ok;
}
static int cleared(const rml_layout *p){
 const unsigned char *b=(const unsigned char *)p;size_t i;
 for(i=0;i<sizeof(*p);i++)if(b[i])return 0;return 1;
}
static void values(const rml_layout *p,int boot){
 CHECK(p->reset==(boot?UINT32_C(0x2bd8):UINT32_C(0x183fe)));
 CHECK(p->gp==UINT32_C(0x20004000));CHECK(p->sp==UINT32_C(0x20010000));
 CHECK(p->data_load==(boot?UINT32_C(0x3e90):UINT32_C(0x1a7e0)));
 CHECK(p->data_start==UINT32_C(0x20004000));
 CHECK(p->data_end==(boot?UINT32_C(0x20004068):UINT32_C(0x20004088)));
 CHECK(p->bss_start==p->data_end);
 CHECK(p->bss_end==(boot?UINT32_C(0x200099a0):UINT32_C(0x2000c950)));
 CHECK(p->vector==(boot?UINT32_C(0x1038):UINT32_C(0x8038)));
 CHECK(p->mtvec_value==(p->vector|3u));
 CHECK(p->clock_entry==(boot?UINT32_C(0x2c78):UINT32_C(0x1849e)));
 CHECK(p->runtime_entry==(boot?UINT32_C(0x1a52):UINT32_C(0x8fe6)));
 CHECK(p->rom_entry==UINT32_C(0x40000));
 CHECK(p->data_bytes==(boot?104u:136u));CHECK(p->bss_bytes==(boot?22840u:35016u));
 CHECK(p->numeric_gap_to_sp==(boot?26208u:14000u));
}
static void ranges(const rml_layout *p){
 CHECK(rml_classify_range(p,p->data_start,1)==RML_RANGE_DATA);
 CHECK(rml_classify_range(p,p->data_end-4u,4)==RML_RANGE_DATA);
 CHECK(rml_classify_range(p,p->bss_start,4)==RML_RANGE_BSS);
 CHECK(rml_classify_range(p,p->bss_end-1u,1)==RML_RANGE_BSS);
 CHECK(rml_classify_range(p,p->data_end-1u,2)==RML_RANGE_CROSSES);
 CHECK(rml_classify_range(p,p->data_start-1u,2)==RML_RANGE_CROSSES);
 CHECK(rml_classify_range(p,p->bss_end-1u,2)==RML_RANGE_CROSSES);
 CHECK(rml_classify_range(p,p->bss_end,1)==RML_RANGE_OUTSIDE);
 CHECK(rml_classify_range(p,UINT32_C(0x20000004),4)==RML_RANGE_OUTSIDE);
 CHECK(rml_classify_range(p,UINT32_C(0x20000008),4)==RML_RANGE_OUTSIDE);
 CHECK(rml_classify_range(p,UINT32_C(0x20004180),4)==RML_RANGE_BSS);
 CHECK(rml_classify_range(p,p->data_start,0)==RML_RANGE_EMPTY);
 CHECK(rml_classify_range(p,UINT32_C(0xfffffff0),32)==RML_RANGE_WRAP);
 CHECK(rml_classify_range(NULL,p->data_start,1)==RML_RANGE_OUTSIDE);
}
static void negative(const unsigned char *p,uint32_t reset,uint32_t base,uint32_t length){
 static const unsigned corrupt[]={0,4,8,12,24,32,36,40,44,46,48,64,68,72,74,80,86,98,110,114,118,130,134,138,142,146};
 unsigned char q[148];rml_layout v;size_t i;
 for(i=0;i<sizeof(corrupt)/sizeof(corrupt[0]);i++){
  memcpy(q,p,148);q[corrupt[i]]^=1u;memset(&v,0xff,sizeof(v));
  CHECK(rml_decode_reset(q,148,reset,base,length,&v)==RML_BAD_PATTERN);CHECK(cleared(&v));
 }
 CHECK(rml_decode_reset(p,147,reset,base,length,&v)==RML_BAD_ARGUMENT);CHECK(cleared(&v));
 CHECK(rml_decode_reset(NULL,148,reset,base,length,&v)==RML_BAD_ARGUMENT);
 CHECK(rml_decode_reset(p,148,reset,base,length,NULL)==RML_BAD_ARGUMENT);
 CHECK(rml_decode_reset(p,148,reset,base,1,&v)==RML_OUTSIDE_IMAGE);
 memcpy(q,p,148);q[54]^=UINT8_C(0x40); /* BSS start immediate: break the shared endpoint. */
 CHECK(rml_decode_reset(q,148,reset,base,length,&v)==RML_BAD_LAYOUT);CHECK(cleared(&v));
 memcpy(q,p,148);q[55]^=UINT8_C(0x01); /* BSS start differs from copy end by16. */
 CHECK(rml_decode_reset(q,148,reset,base,length,&v)==RML_BAD_LAYOUT);
}
static void emit(const rml_layout *p){
 printf("{\"reset\":%" PRIu32 ",\"gp\":%" PRIu32 ",\"sp\":%" PRIu32
 ",\"data_load\":%" PRIu32 ",\"data_start\":%" PRIu32 ",\"data_end\":%" PRIu32
 ",\"bss_start\":%" PRIu32 ",\"bss_end\":%" PRIu32 ",\"vector\":%" PRIu32
 ",\"mtvec_value\":%" PRIu32 ",\"clock_entry\":%" PRIu32 ",\"runtime_entry\":%" PRIu32
 ",\"rom_entry\":%" PRIu32 ",\"data_bytes\":%" PRIu32 ",\"bss_bytes\":%" PRIu32
 ",\"numeric_gap_to_sp\":%" PRIu32 "}",p->reset,p->gp,p->sp,p->data_load,p->data_start,p->data_end,
 p->bss_start,p->bss_end,p->vector,p->mtvec_value,p->clock_entry,p->runtime_entry,p->rom_entry,
 p->data_bytes,p->bss_bytes,p->numeric_gap_to_sp);
}
int main(int argc,char **argv){
 static const uint32_t origins[]={UINT32_C(0x2000c034),UINT32_C(0x2000bebc),UINT32_C(0x2000be08),UINT32_C(0x2000c790),UINT32_C(0x2000b18c),UINT32_C(0x19a94),UINT32_C(0x2000bfd0),UINT32_C(0x2000bfe8),UINT32_C(0x2000bfc4),UINT32_C(0x2000c79c),UINT32_C(0x2000c8a8),UINT32_C(0x1a76c),UINT32_C(0x2000c28c),UINT32_C(0x2000c1b4),UINT32_C(0x2000bfb4),UINT32_C(0x2000c490),UINT32_C(0x2000c308),UINT32_C(0x2000c590),UINT32_C(0x2000c690),UINT32_C(0x2000c408),UINT32_C(0x2000c298),UINT32_C(0x1a334),UINT32_C(0x2000bed0),UINT32_C(0x2000bee0),UINT32_C(0x2000beec),UINT32_C(0x2000befc),UINT32_C(0x2000bf18),UINT32_C(0x2000bf24),UINT32_C(0x2000bf34),UINT32_C(0x2000bf44),UINT32_C(0x2000bf58),UINT32_C(0x2000bf64),UINT32_C(0x2000bf80),UINT32_C(0x2000bf8c),UINT32_C(0x2000bfa4),UINT32_C(0x2000c91c),UINT32_C(0x2000c790)};
 unsigned char r[148],b[148];rml_layout runtime,boot;size_t i;
 if(argc!=3||!block(argv[1],0x103feL,r)||!block(argv[2],0x1bd8L,b)){fprintf(stderr,"Cannot read declared reset code ranges\n");return 2;}
 CHECK(rml_decode_reset(r,148,UINT32_C(0x183fe),UINT32_C(0x8000),76800,&runtime)==RML_OK);
 CHECK(rml_decode_reset(b,148,UINT32_C(0x2bd8),UINT32_C(0x1000),12288,&boot)==RML_OK);
 values(&runtime,0);values(&boot,1);ranges(&runtime);ranges(&boot);
 negative(r,UINT32_C(0x183fe),UINT32_C(0x8000),76800);negative(b,UINT32_C(0x2bd8),UINT32_C(0x1000),12288);
 for(i=0;i<sizeof(origins)/sizeof(origins[0]);i++){
  int ram=origins[i]>=UINT32_C(0x20000000);
  CHECK(rml_classify_range(&runtime,origins[i],1)==(ram?RML_RANGE_BSS:RML_RANGE_OUTSIDE));
  CHECK(rml_classify_range(&boot,origins[i],1)==RML_RANGE_OUTSIDE);
 }
 CHECK(rml_classify_range(&runtime,UINT32_C(0x2000c91c),52)==RML_RANGE_BSS);
 CHECK(UINT32_C(0x2000c91c)+52u==runtime.bss_end);
 CHECK(rml_classify_range(&runtime,UINT32_C(0x2000c790),10)==RML_RANGE_BSS);
 CHECK(rml_classify_range(&runtime,UINT32_C(0x2000bfb0),20)==RML_RANGE_BSS);
 CHECK(runtime.data_end!=boot.data_end);CHECK(runtime.bss_end!=boot.bss_end);
 printf("RUNTIME_MEMORY_RESULT {\"passed\":%s,\"checks\":%u,\"failures\":%u,\"runtime\":",failures?"false":"true",checks,failures);
 emit(&runtime);printf(",\"boot\":");emit(&boot);
 printf(",\"origin_references_checked\":%u,\"target_executed\":false,\"emulation\":false,\"hardware\":false}\n",(unsigned)(sizeof(origins)/sizeof(origins[0])));
 return failures?1:0;
}
