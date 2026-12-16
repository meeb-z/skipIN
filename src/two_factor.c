int two_factor(int pin_ok, int token_ok)
{
    if (pin_ok == 1 && token_ok == 1) {
        return 1;
    }
    return 0;
}
