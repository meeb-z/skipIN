/* the same comparison repeated twice */
int double_check(int entered, int stored)
{
    if (entered == stored) {
        if (entered == stored) {
            return 1;
        }
    }
    return 0;
}
