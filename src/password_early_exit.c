/* 4-byte password compared byte by byte, leaving at the first mismatch */
int password_early_exit(unsigned int entered, unsigned int stored)
{
    int i = 0;
    while (i < 4) {
        if ((entered & 0xFF) != (stored & 0xFF)) {
            return 0;
        }
        entered >>= 8;
        stored >>= 8;
        i++;
    }
    return 1;
}
