int range_check(int value, int lo, int hi)
{
    if (value >= lo && value <= hi) {
        return 1;
    }
    return 0;
}
