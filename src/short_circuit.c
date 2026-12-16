int short_circuit(int a, int b, int c)
{
    if (a == 1 && (b == 2 || c == 3)) {
        return 1;
    }
    return 0;
}
