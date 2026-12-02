#include "model.h"
#include <stdio.h>
#include <string.h>
typedef struct { unsigned x,y,n,reads,value; char log[16]; } state;
static void event(state *s,char c) { if(s->n < sizeof(s->log)-1) s->log[s->n++]=c; }
static uint8_t rd(void *p) { state *s=(state *)p; event(s,'R'); return (uint8_t)(s->reads++ ? s->y : s->x); }
static void wr(void *p,uint8_t v) { state *s=(state *)p; event(s,'W'); s->value=v; }
static void c1(void *p) { state *s=(state *)p; event(s,'A'); if(s->value != (s->y & 247u)) event(s,'!'); }
static void c2(void *p,uint32_t v) { state *s=(state *)p; event(s,'B'); if(v) event(s,'!'); }
int main(void) {
    unsigned x,y;
    for(x=0;x<256;x++) for(y=0;y<256;y++) {
        state s; callbacks cb; uint32_t next;
        memset(&s,0,sizeof(s)); s.x=x; s.y=y; s.value=999;
        cb.context=&s; cb.read4=rd; cb.write4=wr; cb.call13138=c1; cb.call820c=c2;
        next=continuation(&cb);
        if(next!=0x1443eu || strcmp(s.log,(x&8u)?"RRWAB":"RB") ||
           s.reads!=((x&8u)?2u:1u) || s.value!=((x&8u)?(y&247u):999u)) {
            fprintf(stderr,"failure x=%u y=%u log=%s value=%u reads=%u\n",x,y,s.log,s.value,s.reads); return 1;
        }
    }
    puts("65536 synthetic input pairs passed"); return 0;
}
