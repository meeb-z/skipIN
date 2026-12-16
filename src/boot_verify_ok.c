/* secure boot: image accepted only if the verify result equals the magic OK value */
int boot_verify_ok(int result)
{
    if (result == 0x5A5A) {
        return 1;
    }
    return 0;
}
