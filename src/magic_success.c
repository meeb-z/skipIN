/* success is a non-trivial constant instead of 1 */
int magic_success(int entered, int stored)
{
    if (entered == stored) {
        return 0x5A5A5A5A;
    }
    return 0;
}
