// Pico Logo — Copyright 2026 Blair Leduc. See LICENSE.
// SPDX-License-Identifier: MIT

#include "random.h"

/*
 * PCG Random Number Generation for C.
 * Copyright 2014-2019 Melissa O'Neill <oneill@pcg-random.org>,
 *                     and the PCG Project contributors.
 *
 * Fixed-stream XSH-RR subset of imneme/pcg-c, include/pcg_variants.h,
 * revision 83252d9c23df9c82ecb42210afed61a7b42402d7.
 * This fork uses the MIT option. See third_party/pcg/LICENSE-MIT.txt.
 * Keep the portable rotate and give these helpers translation-unit linkage.
 */
#define PCG_DEFAULT_MULTIPLIER_64  6364136223846793005ULL
#define PCG_DEFAULT_INCREMENT_64   1442695040888963407ULL

struct pcg_state_64 {
    uint64_t state;
};

static inline uint32_t pcg_rotr_32(uint32_t value, unsigned int rot)
{
    return (value >> rot) | (value << ((- rot) & 31));
}

static inline uint32_t pcg_output_xsh_rr_64_32(uint64_t state)
{
    return pcg_rotr_32(((state >> 18u) ^ state) >> 27u, state >> 59u);
}

static inline void pcg_oneseq_64_step_r(struct pcg_state_64* rng)
{
    rng->state = rng->state * PCG_DEFAULT_MULTIPLIER_64
                 + PCG_DEFAULT_INCREMENT_64;
}

static inline void pcg_oneseq_64_srandom_r(struct pcg_state_64* rng,
                                    uint64_t initstate)
{
    rng->state = 0U;
    pcg_oneseq_64_step_r(rng);
    rng->state += initstate;
    pcg_oneseq_64_step_r(rng);
}

static inline uint32_t pcg_oneseq_64_xsh_rr_32_random_r(struct pcg_state_64* rng)
{
    uint64_t oldstate = rng->state;
    pcg_oneseq_64_step_r(rng);
    return pcg_output_xsh_rr_64_32(oldstate);
}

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
