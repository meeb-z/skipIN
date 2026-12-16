/* debug access only if the lock fuse is NOT set and debug was requested */
int debug_allowed(int fuse_locked, int debug_req)
{
    if (fuse_locked == 0 && debug_req != 0) {
        return 1;
    }
    return 0;
}
