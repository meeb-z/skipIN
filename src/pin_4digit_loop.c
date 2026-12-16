/* 4-digit PIN packed as 4 nibbles; compared digit by digit in a loop */
int pin_4digit_loop(unsigned int entered, unsigned int stored)
{
    for (int i = 0; i < 4; i++) {
        if (((entered >> (4 * i)) & 0xF) != ((stored >> (4 * i)) & 0xF)) {
            return 0;
        }
    }
    return 1;
}
