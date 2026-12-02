#include "runtime_memory_layout.h"
#include <string.h>
rml_status rml_decode_reset(const unsigned char *p,size_t n,uint32_t a,uint32_t b,uint32_t c,rml_layout *out){
 (void)p;(void)n;(void)a;(void)b;(void)c;if(out)memset(out,0,sizeof(*out));return RML_BAD_PATTERN;
}
rml_range rml_classify_range(const rml_layout *p,uint32_t a,uint32_t n){
 (void)p;(void)a;(void)n;return RML_RANGE_OUTSIDE;
}
