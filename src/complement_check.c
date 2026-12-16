/* value and its bitwise complement must both match */
int complement_check(unsigned int entered, unsigned int stored)
{
    unsigned int a = entered;
    unsigned int na = ~entered;
    if (a == stored && na == ~stored) {
        return 1;
    }
    return 0;
}
