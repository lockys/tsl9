/* Ordinary C interface; not the original internal-frame ABI. */
typedef unsigned int u32;
typedef void (*notify_fn)(u32);
typedef void (*finish_fn)(u32, u32);
struct entry { u32 unused, key, payload; };
#ifdef __cplusplus
extern "C"
#endif
void candidate(struct entry *table, u32 index, unsigned char *flag,
               notify_fn notify, finish_fn *finish) {
    u32 payload = table[index].payload;
    if (payload) notify(payload);
    unsigned char live_flag = *flag;
    table[index].key = 0;
    table[index].payload = 0;
    (*finish)(live_flag, (1u << (index & 31u)) & 65535u);
}
