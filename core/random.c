// Pico Logo — Copyright 2026 Blair Leduc. See LICENSE.
// SPDX-License-Identifier: MIT

#include "random.h"

#include "third_party/pcg/pcg32_impl.h"

static bool seeded_mode = false;
static struct pcg_state_64 pcg_state;

void logo_random_reset(void)
{
    seeded_mode = false;
}

void logo_random_seed(uint32_t seed)
{
    pcg_oneseq_64_srandom_r(&pcg_state, seed);
    seeded_mode = true;
}

uint32_t logo_random_next(LogoIO *io)
{
    if (seeded_mode)
    {
        return pcg_oneseq_64_xsh_rr_32_random_r(&pcg_state);
    }
    return logo_io_random(io);
}
