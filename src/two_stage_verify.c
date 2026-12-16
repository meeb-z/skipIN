int two_stage_verify(int stage1, int stage2)
{
    if (stage1 != 0xAA) {
        return 0;
    }
    if (stage2 != 0x55) {
        return 0;
    }
    return 1;
}
