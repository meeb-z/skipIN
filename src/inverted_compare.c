/* the comparison and its inverse must agree */
int inverted_compare(int entered, int stored)
{
    int ok = (entered == stored);
    int nok = (entered != stored);
    if (ok && !nok) {
        return 1;
    }
    return 0;
}
