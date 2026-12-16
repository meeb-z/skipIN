int signature_status(int status, int hash_match)
{
    if (status != 0) {
        return 0;
    }
    if (hash_match != 1) {
        return 0;
    }
    return 1;
}
