int admin_mode(int role, int mfa)
{
    if (role == 3) {
        if (mfa != 0) {
            return 1;
        }
    }
    return 0;
}
