extern volatile unsigned char target;
__attribute__((noinline,used)) void probe(unsigned char value) { if (value) target = value; }
