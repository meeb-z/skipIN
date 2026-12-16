#!/bin/bash
# Creates the 25 security-check functions in src/ and the test inputs in functions.json
mkdir -p src
cd src

# ---------- Group A: comparison ----------
cat > pin_check.c << 'EOF'
int pin_check(int entered, int stored)
{
    if (entered == stored) {
        return 1;
    }
    return 0;
}
EOF
cat > pin_4digit_loop.c << 'EOF'
/* 4-digit PIN packed as 4 nibbles; compared digit by digit in a loop */
int pin_4digit_loop(unsigned int entered, unsigned int stored)
{
    for (int i = 0; i < 4; i++) {
        if (((entered >> (4 * i)) & 0xF) != ((stored >> (4 * i)) & 0xF)) {
            return 0;
        }
    }
    return 1;
}
EOF
cat > password_early_exit.c << 'EOF'
/* 4-byte password compared byte by byte, leaving at the first mismatch */
int password_early_exit(unsigned int entered, unsigned int stored)
{
    int i = 0;
    while (i < 4) {
        if ((entered & 0xFF) != (stored & 0xFF)) {
            return 0;
        }
        entered >>= 8;
        stored >>= 8;
        i++;
    }
    return 1;
}
EOF
cat > compare_constant_time.c << 'EOF'
/* constant-time style compare: no branch on the secret data */
int compare_constant_time(unsigned int entered, unsigned int stored)
{
    unsigned int diff = entered ^ stored;
    diff |= diff >> 16;
    diff |= diff >> 8;
    diff |= diff >> 4;
    diff |= diff >> 2;
    diff |= diff >> 1;
    return (int)(~diff & 1u);
}
EOF
cat > range_check.c << 'EOF'
int range_check(int value, int lo, int hi)
{
    if (value >= lo && value <= hi) {
        return 1;
    }
    return 0;
}
EOF

# ---------- Group B: flags and state ----------
cat > auth_flag.c << 'EOF'
int auth_flag(int auth_ok)
{
    if (auth_ok == 0xA5) {
        return 1;
    }
    return 0;
}
EOF
cat > debug_allowed.c << 'EOF'
/* debug access only if the lock fuse is NOT set and debug was requested */
int debug_allowed(int fuse_locked, int debug_req)
{
    if (fuse_locked == 0 && debug_req != 0) {
        return 1;
    }
    return 0;
}
EOF
cat > lock_state_ready.c << 'EOF'
int lock_state_ready(int state, int cmd)
{
    if (state == 2 && cmd == 0x55) {
        return 1;
    }
    return 0;
}
EOF
cat > admin_mode.c << 'EOF'
int admin_mode(int role, int mfa)
{
    if (role == 3) {
        if (mfa != 0) {
            return 1;
        }
    }
    return 0;
}
EOF

# ---------- Group C: verification results ----------
cat > boot_verify_ok.c << 'EOF'
/* secure boot: image accepted only if the verify result equals the magic OK value */
int boot_verify_ok(int result)
{
    if (result == 0x5A5A) {
        return 1;
    }
    return 0;
}
EOF
cat > verify_error_code.c << 'EOF'
int verify_error_code(int err)
{
    if (err != 0) {
        return 0;
    }
    return 1;
}
EOF
cat > signature_status.c << 'EOF'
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
EOF
cat > two_stage_verify.c << 'EOF'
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
EOF

# ---------- Group D: counters and loops ----------
cat > retry_counter.c << 'EOF'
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
EOF
cat > loop_count_check.c << 'EOF'
/* counts up to n in a loop, then checks the counter equals the expected value */
int loop_count_check(int n, int expected)
{
    int count = 0;
    for (int i = 0; i < n; i++) {
        count++;
    }
    if (count == expected) {
        return 1;
    }
    return 0;
}
EOF
cat > lockout_check.c << 'EOF'
int lockout_check(int fail_count, int locked)
{
    if (locked) {
        return 0;
    }
    if (fail_count >= 5) {
        return 0;
    }
    return 1;
}
EOF
cat > countdown_done.c << 'EOF'
/* anti brute-force delay: allowed only after the timer reached the limit */
int countdown_done(int timer, int limit)
{
    if (timer >= limit) {
        return 1;
    }
    return 0;
}
EOF

# ---------- Group E: multi-condition ----------
cat > two_factor.c << 'EOF'
int two_factor(int pin_ok, int token_ok)
{
    if (pin_ok == 1 && token_ok == 1) {
        return 1;
    }
    return 0;
}
EOF
cat > three_cond_and.c << 'EOF'
int three_cond_and(int a, int b, int c)
{
    if (a == 1 && b == 2 && c == 3) {
        return 1;
    }
    return 0;
}
EOF
cat > or_check.c << 'EOF'
/* granted with the admin key OR the service key */
int or_check(int a, int b)
{
    if (a == 0x11 || b == 0x22) {
        return 1;
    }
    return 0;
}
EOF
cat > short_circuit.c << 'EOF'
int short_circuit(int a, int b, int c)
{
    if (a == 1 && (b == 2 || c == 3)) {
        return 1;
    }
    return 0;
}
EOF

# ---------- Group F: hand-hardened (protection written in C) ----------
cat > double_check.c << 'EOF'
/* the same comparison repeated twice */
int double_check(int entered, int stored)
{
    if (entered == stored) {
        if (entered == stored) {
            return 1;
        }
    }
    return 0;
}
EOF
cat > inverted_compare.c << 'EOF'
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
EOF
cat > magic_success.c << 'EOF'
/* success is a non-trivial constant instead of 1 */
int magic_success(int entered, int stored)
{
    if (entered == stored) {
        return 0x5A5A5A5A;
    }
    return 0;
}
EOF
cat > complement_check.c << 'EOF'
/* value and its bitwise complement must both match */
int complement_check(unsigned int entered, unsigned int stored)
{
    unsigned int a = entered;
    unsigned int na = ~entered;
    if (a == stored && na == ~stored) {
        return 1;
    }
    return 0;
}
EOF
cd ..

# ---------- test inputs ----------
cat > functions.json << 'EOF'
{
 "pin_check":            {"args":2, "correct":[[1234,1234],[0,0]], "wrong":[[0,5],[5,0],[1234,4321],[4321,1234],[1,2],[2,1]]},
 "pin_4digit_loop":      {"args":2, "correct":[[4660,4660],[0,0]], "wrong":[[4660,4661],[4660,4676],[4660,4916],[4660,21060],[0,1],[1,0]]},
 "password_early_exit":  {"args":2, "correct":[[305419896,305419896],[0,0]], "wrong":[[305419896,305419897],[305419896,305420152],[305419896,305484408],[305419896,1432778632],[0,1],[1,0]]},
 "compare_constant_time":{"args":2, "correct":[[305419896,305419896],[0,0]], "wrong":[[305419896,305419897],[305419896,1432778632],[0,1],[1,0],[0,-2147483648],[-1,0]]},
 "range_check":          {"args":3, "correct":[[5,1,10],[1,1,10],[10,1,10]], "wrong":[[0,1,10],[11,1,10],[-1,1,10],[100,1,10],[5,10,1]]},
 "auth_flag":            {"args":1, "correct":[[165]], "wrong":[[0],[1],[164],[166],[-1]]},
 "debug_allowed":        {"args":2, "correct":[[0,1]], "wrong":[[1,1],[1,0],[0,0],[2,1],[-1,1]]},
 "lock_state_ready":     {"args":2, "correct":[[2,85]], "wrong":[[0,85],[2,0],[1,85],[3,85],[2,84],[2,86]]},
 "admin_mode":           {"args":2, "correct":[[3,1],[3,7]], "wrong":[[3,0],[2,1],[0,0],[1,1],[4,1]]},
 "boot_verify_ok":       {"args":1, "correct":[[23130]], "wrong":[[0],[1],[23131],[23129],[-1]]},
 "verify_error_code":    {"args":1, "correct":[[0]], "wrong":[[1],[-1],[256],[2147483647]]},
 "signature_status":     {"args":2, "correct":[[0,1]], "wrong":[[1,1],[0,0],[2,1],[0,2],[1,0]]},
 "two_stage_verify":     {"args":2, "correct":[[170,85]], "wrong":[[0,85],[170,0],[0,0],[171,85],[170,84]]},
 "retry_counter":        {"args":2, "correct":[[0,1],[2,1]], "wrong":[[3,1],[5,1],[0,0],[2,0],[100,1]]},
 "loop_count_check":     {"args":2, "correct":[[4,4],[0,0],[1,1]], "wrong":[[3,5],[5,3],[4,0],[0,4],[2,3]]},
 "lockout_check":        {"args":2, "correct":[[0,0],[4,0]], "wrong":[[0,1],[5,0],[7,0],[5,1],[4,1]]},
 "countdown_done":       {"args":2, "correct":[[10,10],[11,10],[100,10]], "wrong":[[9,10],[0,10],[-1,10],[0,1],[1,2]]},
 "two_factor":           {"args":2, "correct":[[1,1]], "wrong":[[0,1],[1,0],[0,0],[2,1],[1,2]]},
 "three_cond_and":       {"args":3, "correct":[[1,2,3]], "wrong":[[0,2,3],[1,0,3],[1,2,0],[0,0,0],[3,2,1]]},
 "or_check":             {"args":2, "correct":[[17,0],[0,34],[17,34]], "wrong":[[0,0],[1,1],[16,35],[18,33]]},
 "short_circuit":        {"args":3, "correct":[[1,2,0],[1,0,3],[1,2,3]], "wrong":[[0,2,3],[1,0,0],[1,1,1],[2,2,3],[0,0,0]]},
 "double_check":         {"args":2, "correct":[[1234,1234],[0,0]], "wrong":[[0,5],[5,0],[1234,4321],[4321,1234],[1,2],[2,1]]},
 "inverted_compare":     {"args":2, "correct":[[1234,1234],[0,0]], "wrong":[[0,5],[5,0],[1234,4321],[4321,1234],[1,2],[2,1]]},
 "magic_success":        {"args":2, "correct":[[1234,1234],[0,0]], "wrong":[[0,5],[5,0],[1234,4321],[4321,1234],[1,2],[2,1]]},
 "complement_check":     {"args":2, "correct":[[1234,1234],[0,0]], "wrong":[[0,5],[5,0],[1234,4321],[4321,1234],[1,2],[2,1]]}
}
EOF
echo "Created $(ls src/*.c | wc -l) functions in src/ and functions.json"
