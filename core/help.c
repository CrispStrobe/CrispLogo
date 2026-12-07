//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Help system: binary search over sorted help entries.
//

#include "help.h"
#ifdef CRISPLIB_LOGO_CALENDAR
#include <crisp/calendar.h>
#endif
#include <stddef.h>
#include <strings.h>

bool help_check_sorted(void)
{
    for (int i = 1; i < help_entry_count; i++)
    {
        if (strcasecmp(help_entries[i - 1].name, help_entries[i].name) >= 0)
        {
            return false;
        }
    }
    return true;
}

bool help_contains_nocase(const char *haystack, const char *needle)
{
    if (!haystack || !needle || !needle[0])
    {
        return false;
    }

    size_t nlen = 0;
    while (needle[nlen]) nlen++;

    for (const char *h = haystack; *h; h++)
    {
        if (strncasecmp(h, needle, nlen) == 0)
        {
            return true;
        }
    }
    return false;
}

const char *help_lookup(const char *name)
{
#ifdef CRISPLIB_LOGO_ISQRT
    if (strcasecmp(name, "clisqrt") == 0)
        return "clisqrt :value\n"
               "  Reports the floor of the square root of an integer from 0 through 32767.\n"
               "  Other numbers report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_CEILDIV
    if (strcasecmp(name, "clceildiv") == 0)
        return "clceildiv :numerator :denominator\n"
               "  Rounds an integer quotient up. Inputs range from 0 to 32767 and the denominator must be positive.\n"
               "  Other numbers report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_BCD_DECODE
    if (strcasecmp(name, "clbcddecode") == 0)
        return "clbcddecode :value\n"
               "  Decodes a packed BCD byte with two decimal digits (0 through 99).\n"
               "  Numbers outside 0..255 and invalid digits report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_GCD
    if (strcasecmp(name, "crispgcd") == 0)
        return "crispgcd :a :b\n"
               "Greatest common divisor of two integers from 0 to 32767.\n"
               "Two zeros report 0. Invalid numeric inputs report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_HEX_ENCODE
    if (strcasecmp(name, "clhexeput") == 0)
        return "clhexeput :index :byte\n"
               "Stage up to 63 bytes at consecutive indices. Zero starts a request.\n"
               "Use index -1 and byte 0 for empty input. Success reports zero.\n";
    if (strcasecmp(name, "clhexeread") == 0)
        return "clhexeread :capacity :field\n"
               "Read lowercase hex as ASCII. Field -1 gives the length.\n"
               "If capacity is too small, retry after the -2 result.\n";
#endif
#ifdef CRISPLIB_LOGO_POPCOUNT16
    if (strcasecmp(name, "clpopcount16") == 0)
        return "clpopcount16 :high :low\n"
               "Count the set bits in two integer bytes (0 through 255).\n"
               "Invalid numeric inputs report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_CRC8
    if (strcasecmp(name, "crispcrc8") == 0)
        return "crispcrc8 :state :octet\n"
               "Update CRC-8/SMBUS with one byte. Start at zero.\n"
               "Both inputs must be integers from 0 to 255.\n"
               "Invalid numeric inputs report -1.\n";
#endif
#ifdef CRISPLIB_LOGO_CALENDAR
#ifdef CL_CALENDAR_HAS_DATE_VALID
    if (strcasecmp(name, "crispdatevalid") == 0)
        return "crispdatevalid :year :month :day\n"
               "Reports 1 for a valid Gregorian date in years 1..9999, otherwise 0.\n";
#endif
    if (strcasecmp(name, "crispdaysinmonth") == 0)
        return "crispdaysinmonth :year :month\n"
               "Days in a Gregorian month. Use integer years 1..9999 and months 1..12.\n"
               "An invalid numeric date reports 0.\n";
#endif
    int lo = 0;
    int hi = help_entry_count - 1;

    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        int cmp = strcasecmp(name, help_entries[mid].name);
        if (cmp == 0) {
            return help_entries[mid].text;
        } else if (cmp < 0) {
            hi = mid - 1;
        } else {
            lo = mid + 1;
        }
    }

    return NULL;
}
