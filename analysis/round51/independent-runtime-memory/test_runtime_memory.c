#include "runtime_memory_layout.h"
#include <stdio.h>
#include <string.h>
#include <stdint.h>
static const unsigned char reset_code[148]={
 0x97,0xc1,0xfe,0x1f,0x93,0x81,0x21,0xc0,0x17,0x81,0xff,0x1f,
 0x13,0x01,0xa1,0xbf,0x17,0x25,0x00,0x00,0x13,0x05,0x25,0x3d,
 0x93,0x85,0x01,0x00,0x13,0x86,0x81,0x08,0x63,0xfa,0xc5,0x00,
 0x83,0x22,0x05,0x00,0x23,0xa0,0x55,0x00,0x11,0x05,0x91,0x05,
 0xe3,0xea,0xc5,0xfe,0x13,0x85,0x81,0x08,0x97,0x45,0xff,0x1f,
 0x93,0x85,0xa5,0x51,0x63,0x77,0xb5,0x00,0x23,0x20,0x05,0x00,
 0x11,0x05,0xe3,0x6d,0xb5,0xfe,0xfd,0x42,0x73,0x90,0x02,0xbc,
 0x8d,0x42,0x73,0x90,0x42,0x80,0xb7,0x22,0x00,0x00,0x93,0x82,
 0x82,0x88,0x73,0xa0,0x02,0x30,0x97,0x02,0xff,0xff,0x93,0x82,
 0x42,0xbd,0x93,0xe2,0x32,0x00,0x73,0x90,0x52,0x30,0xef,0x00,
 0xa0,0x02,0x97,0x12,0xff,0xff,0x93,0x82,0xe2,0xb6,0x73,0x90,
 0x12,0x34,0x6f,0x70,0xd2,0x37,0x73,0x00,0x20,0x30,0x73,0x00,
 0x20,0x30,0x01,0xa0
};
static unsigned checks,failures;
static void check(int value,const char *id){checks++;if(!value){if(failures<12u)printf("FAIL %s\n",id);failures++;}}
static uint32_t rd(const unsigned char *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
static void wr(unsigned char *p,uint32_t v){p[0]=(unsigned char)v;p[1]=(unsigned char)(v>>8);p[2]=(unsigned char)(v>>16);p[3]=(unsigned char)(v>>24);}
static void pair_to(unsigned char *p,unsigned off,uint32_t to){uint32_t delta=to-(UINT32_C(0x183fe)+off),hi=(delta+UINT32_C(0x800))&UINT32_C(0xfffff000),lo=delta-hi;wr(p+off,(rd(p+off)&UINT32_C(0xfff))|hi);wr(p+off+4,(rd(p+off+4)&UINT32_C(0xfffff))|((lo&UINT32_C(0xfff))<<20));}
static void imm(unsigned char *p,unsigned off,uint32_t v){wr(p+off,(rd(p+off)&UINT32_C(0xfffff))|((v&UINT32_C(0xfff))<<20));}
static int zeroed(const rml_layout *p){const unsigned char *b=(const unsigned char *)p;size_t i;for(i=0;i<sizeof(*p);i++)if(b[i])return 0;return 1;}
static void bad(const unsigned char *p,size_t n,uint32_t reset,uint32_t base,uint32_t span,rml_status want,const char *id){rml_layout out;rml_status got;memset(&out,0xa5,sizeof(out));got=rml_decode_reset(p,n,reset,base,span,&out);check(got==want,id);check(zeroed(&out),"failure-zeroes-output");}
static rml_status decode(const unsigned char *p,rml_layout *out){return rml_decode_reset(p,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),out);}
int main(void){
 rml_layout v,q;unsigned char w[150];rml_status s;
 s=decode(reset_code,&v);check(s==RML_OK,"real-code-recognized");
 check(v.reset==UINT32_C(0x183fe),"reset");check(v.gp==UINT32_C(0x20004000),"GP");check(v.sp==UINT32_C(0x20010000),"SP");
 check(v.data_load==UINT32_C(0x1a7e0),"data-load-address-only");check(v.data_start==UINT32_C(0x20004000),"data-start");
 check(v.data_end==UINT32_C(0x20004088),"data-end");check(v.bss_start==UINT32_C(0x20004088),"BSS-start");check(v.bss_end==UINT32_C(0x2000c950),"BSS-end");
 check(v.data_bytes==136u,"data-136");check(v.bss_bytes==35016u,"BSS-35016");check(v.numeric_gap_to_sp==14000u,"gap-arithmetic-only");
 check(v.vector==UINT32_C(0x8038),"vector-base");check(v.mtvec_value==UINT32_C(0x803b),"mtvec-OR3");
 check(v.clock_entry==UINT32_C(0x1849e),"SystemInit");check(v.runtime_entry==UINT32_C(0x8fe6),"runtime-MEPC");check(v.rom_entry==UINT32_C(0x40000),"ROM-jump-address-only");
 check(rml_classify_range(&v,UINT32_C(0x20004000),136u)==RML_RANGE_DATA,"whole-data-half-open");
 check(rml_classify_range(&v,UINT32_C(0x20004084),4u)==RML_RANGE_DATA,"last-data-word");
 check(rml_classify_range(&v,UINT32_C(0x20004088),4u)==RML_RANGE_BSS,"shared-data-end-BSS-start");
 check(rml_classify_range(&v,UINT32_C(0x20004180),4u)==RML_RANGE_BSS,"GP384-pointer-in-BSS");
 check(rml_classify_range(&v,UINT32_C(0x2000c91c),52u)==RML_RANGE_BSS,"C91C52-exact-right-boundary");
 check(rml_classify_range(&v,UINT32_C(0x2000c950),1u)==RML_RANGE_OUTSIDE,"BSS-end-not-content");
 check(rml_classify_range(&v,UINT32_C(0x20000004),4u)==RML_RANGE_OUTSIDE,"callback4-not-in-reset-ranges");
 check(rml_classify_range(&v,UINT32_C(0x20000008),4u)==RML_RANGE_OUTSIDE,"callback8-not-in-reset-ranges");
 check(rml_classify_range(&v,UINT32_C(0x20003fff),2u)==RML_RANGE_CROSSES,"cross-data-lower-boundary");
 check(rml_classify_range(&v,UINT32_C(0x20004084),8u)==RML_RANGE_CROSSES,"cross-data-BSS-boundary");
 check(rml_classify_range(&v,UINT32_C(0x2000c94e),4u)==RML_RANGE_CROSSES,"cross-BSS-upper-boundary");
 check(rml_classify_range(&v,UINT32_C(0x20010000),4u)==RML_RANGE_OUTSIDE,"SP-gap-not-initialized");
 check(rml_classify_range(&v,UINT32_MAX,0u)==RML_RANGE_EMPTY,"empty-no-address-read");
 check(rml_classify_range(&v,UINT32_MAX-1u,4u)==RML_RANGE_WRAP,"range-end-wrap");
 check(rml_classify_range(NULL,1u,1u)==RML_RANGE_OUTSIDE,"null-range-context");
 bad(NULL,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_ARGUMENT,"null-code");
 check(rml_decode_reset(reset_code,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),NULL)==RML_BAD_ARGUMENT,"null-output");
 bad(reset_code,147u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_ARGUMENT,"truncated-before-final-CJ");
 memset(w,0,sizeof(w));memcpy(w,reset_code,148u);
 bad(w,149u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_ARGUMENT,"extra-byte-not-ignored");
 bad(w,148u,UINT32_C(0x7ffe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_OUTSIDE_IMAGE,"reset-before-image");
 bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),0u,RML_OUTSIDE_IMAGE,"empty-image");
 bad(w,148u,UINT32_C(0xffffff00),UINT32_C(0xffffff00),UINT32_C(0x200),RML_OUTSIDE_IMAGE,"image-extent-overflow");
 bad(w,148u,UINT32_C(0x183ff),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"odd-PC-derived-addresses");
 check(rml_decode_reset(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12868),&q)==RML_OK,"data-source-exact-image-end");
 bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12867),RML_OUTSIDE_IMAGE,"data-source-one-byte-outside");
 memcpy(w,reset_code,148u);w[37]^=0x10u;bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_PATTERN,"copy-load-width-corruption");
 memcpy(w,reset_code,148u);w[33]^=0x10u;bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_PATTERN,"unsigned-guard-polarity-corruption");
 memcpy(w,reset_code,148u);w[44]^=0x04u;bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_PATTERN,"word-increment-corruption");
 memcpy(w,reset_code,148u);w[147]^=0x04u;bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_PATTERN,"terminal-selfloop-not-ignored");
 memcpy(w,reset_code,148u);pair_to(w,0u,UINT32_C(0x20004002));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"unaligned-GP");
 memcpy(w,reset_code,148u);pair_to(w,8u,UINT32_C(0x20010002));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"unaligned-SP");
 memcpy(w,reset_code,148u);pair_to(w,16u,UINT32_C(0x1a7e2));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"unaligned-data-load");
 memcpy(w,reset_code,148u);pair_to(w,102u,UINT32_C(0x803a));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"unaligned-vector");
 memcpy(w,reset_code,148u);imm(w,28u,138u);imm(w,52u,138u);bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"unaligned-range-end");
 memcpy(w,reset_code,148u);imm(w,28u,132u);bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"noncontiguous-data-BSS");
 memcpy(w,reset_code,148u);imm(w,28u,UINT32_C(0xffc));imm(w,52u,UINT32_C(0xffc));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"negative-data-span");
 memcpy(w,reset_code,148u);pair_to(w,56u,UINT32_C(0x20004084));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"negative-BSS-span");
 memcpy(w,reset_code,148u);pair_to(w,8u,UINT32_C(0x2000c94c));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"SP-before-BSS-end");
 memcpy(w,reset_code,148u);pair_to(w,0u,UINT32_C(0xfffffffc));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_BAD_LAYOUT,"GP-plus-span-wrap");
 memcpy(w,reset_code,148u);pair_to(w,16u,UINT32_C(0x1ac00));bad(w,148u,UINT32_C(0x183fe),UINT32_C(0x8000),UINT32_C(0x12c00),RML_OUTSIDE_IMAGE,"source-past-fixed-image");
 memcpy(w,reset_code,148u);imm(w,28u,0u);imm(w,52u,0u);check(decode(w,&q)==RML_OK,"synthetic-empty-data-shape");
 check(q.data_bytes==0u&&q.data_start==q.data_end,"empty-data-metadata");check(rml_classify_range(&q,UINT32_C(0x20004000),4u)==RML_RANGE_BSS,"empty-data-skip-guard-range");
 memcpy(w,reset_code,148u);pair_to(w,56u,UINT32_C(0x20004088));check(decode(w,&q)==RML_OK,"synthetic-empty-BSS-shape");
 check(q.bss_bytes==0u&&q.bss_start==q.bss_end,"empty-BSS-metadata");check(rml_classify_range(&q,UINT32_C(0x20004088),1u)==RML_RANGE_OUTSIDE,"empty-BSS-boundary");
 printf("R51_MEMORY_RESULT {\"passed\":%s,\"groups\":5,\"checks\":%u,\"failures\":%u}\n",failures?"false":"true",checks,failures);
 return failures?1:0;
}

