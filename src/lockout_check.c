int lockout_check(int fail_count, int locked)
{
    if (locked) {
        return 0;
    }
    if (fail_count >= 5) {
        return 0;
    }
    return 1;
}
