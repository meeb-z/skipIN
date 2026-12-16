/* granted with the admin key OR the service key */
int or_check(int a, int b)
{
    if (a == 0x11 || b == 0x22) {
        return 1;
    }
    return 0;
}
