typedef unsigned char u8;
typedef unsigned int u32;
extern u32 callee(u32);
extern void continuation(u32, u32, u32);

/* Standalone ABI approximation of a mid-function continuation, not a patch. */
__attribute__((noinline, section(".candidate")))
void candidate(volatile u8 *p)
{
    u32 a0 = *p;
    if (a0 >= 1 && a0 <= 5)
        a0 = callee(a0);
    continuation(a0, 0xa2, *p);
}
