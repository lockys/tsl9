/* Expected compiler rejection: C statements are unsupported in naked entry. */
__attribute__((naked)) void invalid_naked(void) { volatile unsigned value=1; (void)value; }
