int auth_flag(int auth_ok)
{
    if (auth_ok == 0xA5) {
        return 1;
    }
    return 0;
}
