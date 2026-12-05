// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#ifndef PICO_LOGO_N_NUMBER_IMPL_H
#define PICO_LOGO_N_NUMBER_IMPL_H

#include <stdlib.h>

// The caller has checked Logo's numeral grammar. strtof stops at the N
// after the decimal mantissa. The exponent may be a slice of a source line.
static inline float logo_n_number(const char *text, const char *exponent, const char *end)
{
    // Even FLT_MAX rounds to zero after 84 binary32 divisions by ten.
    // Saturating while reading the digits also bounds work for huge exponents.
    const unsigned limit = 84;
    unsigned places = 0;
    while (exponent != end && places < limit)
    {
        places = places * 10 + (unsigned)(*exponent++ - '0');
    }
    if (places > limit)
        places = limit;

    float value = strtof(text, NULL);
    for (unsigned i = 0; i < places && value != 0.0f; ++i)
        value /= 10.0f;
    return value;
}

#endif
