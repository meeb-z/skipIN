/* F1: Comparison Pin  */
int pin_check(int entered, int stored) {
    if (entered == stored) {
        return 1;   /* access granted */
    }
    return 0;       /* access denied */
}
