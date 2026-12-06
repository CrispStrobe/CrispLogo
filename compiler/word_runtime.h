// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
// Rich C99 WORD uses the desktop interpreter's 255-byte word limit.

LG_INLINE LgValue lg_build_word(LgRun *run, const char *op, unsigned argc, const LgValue *args)
{
    char text[LG_TEXT_CAPACITY];
    for (unsigned i = 0; i < argc; ++i) {
        if (args[i].kind != LG_WORD && args[i].kind != LG_NUMBER)
            lg_fail(run, "%s doesn't like %s as input", op, lg_text(args[i], text));
    }

    char joined[UINT8_MAX];
    size_t used = 0;
    for (unsigned i = 0; i < argc; ++i) {
        const char *part = lg_text(args[i], text);
        size_t length = strlen(part);
        if (length > sizeof joined - used) lg_fail(run, "Out of space");
        memcpy(joined + used, part, length);
        used += length;
    }
    return lg_owned_word(run, joined, used);
}
