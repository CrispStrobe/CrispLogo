// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Included in generated C99 applications that use these sequence reporters.

LG_INLINE LgValue lg_before(LgRun *run, const char *op, LgValue left, LgValue right)
{
    char left_buf[LG_TEXT_CAPACITY], right_buf[LG_TEXT_CAPACITY];
    if (left.kind != LG_WORD && left.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(left, left_buf));
    if (right.kind != LG_WORD && right.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(right, right_buf));
    return lg_bool(strcmp(lg_text(left, left_buf), lg_text(right, right_buf)) < 0);
}

#ifdef LOGO_COMPUTED_LISTS
// Word MEMBER returns the first matching suffix, retaining its spelling and
// owning its bytes even when the container was a formatted numeric temporary.
LG_INLINE LgValue lg_member_word(LgRun *run, const char *op, LgValue needle, LgValue group)
{
    char outer_buf[LG_TEXT_CAPACITY], inner_buf[LG_TEXT_CAPACITY];
    if (group.kind == LG_LIST)
        lg_fail(run, "%s on lists is outside the compiled word profile", op);
    if (group.kind != LG_WORD && group.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(group, outer_buf));
    // A list or an uninitialized local cannot be found inside a word.
    if (needle.kind != LG_WORD && needle.kind != LG_NUMBER) return lg_word("");
    const char *word = lg_text(group, outer_buf), *part = lg_text(needle, inner_buf);
    size_t length = strlen(word), n = strlen(part);
    if (!n || n > length) return lg_word("");
    for (size_t i = 0; i <= length - n; ++i) {
        size_t j = 0;
        while (j < n && lg_fold((unsigned char)word[i + j]) == lg_fold((unsigned char)part[j])) ++j;
        if (j == n) return lg_owned_word(run, word + i, length - i);
    }
    return lg_word("");
}

// This slice admits words, including numeric word spellings. Lists retain a
// distinct, located profile refusal rather than being formatted as words.
LG_INLINE LgValue lg_word_end(LgRun *run, const char *op, LgValue object, bool butlast)
{
    char buf[LG_TEXT_CAPACITY];
    if (object.kind == LG_LIST)
        lg_fail(run, "%s on lists is outside the compiled word profile", op);
    if (object.kind != LG_WORD && object.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    const char *word = lg_text(object, buf);
    size_t length = strlen(word);
    if (!length) {
        if (!butlast) lg_fail(run, "Too few items in %s", word);
        lg_fail(run, "%s doesn't like %s as input", op, word);
    }
    return butlast ? lg_owned_word(run, word, length - 1) :
                     lg_owned_word(run, word + length - 1, 1);
}

LG_INLINE LgValue lg_butfirst(LgRun *run, const char *op, LgValue object)
{
    char buf[LG_TEXT_CAPACITY];
    if (lg_empty_p(run, op, object))
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    if (object.kind == LG_LIST) {
        LgValue tail = lg_list(object.as.list + 1);
        // A view into a literal has static lifetime. Copy a heap tail so the
        // collector can release the old head and measure the new list's depth.
        return object.owner ? lg_build_list(run, true, 1, &tail) : tail;
    }
    const char *rest = lg_text(object, buf) + 1;
    return lg_owned_word(run, rest, strlen(rest));
}

LG_INLINE LgValue lg_fput(LgRun *run, const char *op, LgValue first, LgValue list)
{
    char buf[LG_TEXT_CAPACITY];
    if (list.kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(list, buf));
    if (first.kind == LG_NUMBER) first = lg_number_word(run, first.as.number);
    if (first.kind != LG_LIST && first.kind != LG_WORD)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(first, buf));
    // Splice a singleton prefix. A nested list in its first slot stays intact.
    LgValue prefix[] = { first, lg_none() };
    LgValue parts[] = { lg_list(prefix), list };
    return lg_build_list(run, true, 2, parts);
}

LG_INLINE LgValue lg_lput(LgRun *run, const char *op, LgValue last, LgValue list)
{
    char buf[LG_TEXT_CAPACITY];
    if (list.kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(list, buf));
    if (last.kind == LG_NUMBER) last = lg_number_word(run, last.as.number);
    if (last.kind != LG_LIST && last.kind != LG_WORD)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(last, buf));
    // Splice a singleton suffix. Its element stays nested and both inputs
    // retain their storage; the result owns a fresh outer list.
    LgValue suffix[] = { last, lg_none() };
    LgValue parts[] = { list, lg_list(suffix) };
    return lg_build_list(run, true, 2, parts);
}

LG_INLINE LgValue lg_reverse(LgRun *run, const char *op, LgValue object)
{
    size_t length = lg_length(run, op, object);
    if (object.kind == LG_LIST) {
        if (length < 2) return object;
        LgHeapBlock *result = lg_heap_block(run, (length + 1) * sizeof(LgValue), lg_list_depth(object));
        for (size_t i = 0; i < length; ++i)
            result->items[i] = object.as.list[length - 1 - i];
        result->items[length] = lg_none();
        return (LgValue){ .kind = LG_LIST, .as.list = result->items, .owner = result };
    }
    char buf[LG_TEXT_CAPACITY];
    const char *word = lg_text(object, buf);
    LgValue result = lg_owned_word(run, word, length);
    if (length > 1) {
        char *reversed = (char *)(result.owner + 1);
        for (size_t i = 0; i < length; ++i) reversed[i] = word[length - 1 - i];
    }
    return result;
}
#endif
