/* anti brute-force delay: allowed only after the timer reached the limit */
int countdown_done(int timer, int limit)
{
    if (timer >= limit) {
        return 1;
    }
    return 0;
}
