int retry_counter(int attempts, int pin_ok)
{
    if (attempts >= 3) {
        return 0;
    }
    if (pin_ok) {
        return 1;
    }
    return 0;
}
