/* Control: preserves observable byte copies but omits register outcomes. */
typedef unsigned char u8;
void control(u8 frame[60]) {
    unsigned i;
    for (i=0; i<8; ++i) frame[52+i]=frame[39+i];
}
