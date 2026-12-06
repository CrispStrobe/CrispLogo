// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
// Exercise live WASI reads independently of the Logo console's stdio buffering.
#include <stdint.h>
#include <stdio.h>

typedef struct { void *base; uint32_t size; } Vec;
__attribute__((import_module("wasi_snapshot_preview1"), import_name("fd_read")))
extern int read_vec(int fd, Vec *vectors, uint32_t count, uint32_t *nread);

int main(void) {
    uint8_t data[67];
    uint32_t n = 42, seen = 0;
    Vec v[2] = {{data, 0}, {data + 13, 0}};
    if (read_vec(0, v, 2, &n) || n != 0) return 1;
    v[0].size = 13;
    v[1] = (Vec){(void *)(uintptr_t)UINT32_MAX, 8};
    if (read_vec(0, v, 2, &n) != 21) return 2;
    // Neither previous read may have requested terminal input.
    puts("ready");
    fflush(stdout);
    v[1] = (Vec){data + 13, sizeof(data) - 13};
    while (seen < 4099) {
        if (read_vec(0, v, 2, &n) || n == 0 || n > sizeof(data)) return 3;
        for (uint32_t i = 0; i < n; ++i, ++seen)
            if (data[i] != (uint8_t)(seen % 251)) return 4;
    }
    if (seen != 4099) return 5;
    if (read_vec(0, v, 2, &n) || n != 0) return 6;
    if (read_vec(0, v, 2, &n) || n != 0) return 7;
    return 0;
}
