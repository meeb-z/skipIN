/* constant-time style compare: no branch on the secret data */
int compare_constant_time(unsigned int entered, unsigned int stored)
{
    unsigned int diff = entered ^ stored;
    diff |= diff >> 16;
    diff |= diff >> 8;
    diff |= diff >> 4;
    diff |= diff >> 2;
    diff |= diff >> 1;
    return (int)(~diff & 1u);
}
