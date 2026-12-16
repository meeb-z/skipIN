/* counts up to n in a loop, then checks the counter equals the expected value */
int loop_count_check(int n, int expected)
{
    int count = 0;
    for (int i = 0; i < n; i++) {
        count++;
    }
    if (count == expected) {
        return 1;
    }
    return 0;
}
