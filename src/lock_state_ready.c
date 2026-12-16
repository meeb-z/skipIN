int lock_state_ready(int state, int cmd)
{
    if (state == 2 && cmd == 0x55) {
        return 1;
    }
    return 0;
}
