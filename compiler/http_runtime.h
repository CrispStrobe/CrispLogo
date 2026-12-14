// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
// Pure raw-markup formatting; no networking or HTML escaping. Match the
// default host interpreter's 255-byte retained word limit, as WORD does.
// Its larger HTTPD_ELEMENT_MAX scratch buffer does not increase that limit
// without auxiliary word storage, which this compiled profile does not use.

typedef struct {
    char bytes[UINT8_MAX];
    size_t used;
} LgElement;

LG_INLINE void lg_element_append(LgRun *run, const char *op, LgElement *element, const char *text)
{
    size_t length = strlen(text);
    if (length > sizeof element->bytes - element->used)
        lg_fail(run, "File %s is too big", op);
    memcpy(element->bytes + element->used, text, length);
    element->used += length;
}

// Like PRINT: omit the outer list brackets, retain nested ones and preserve
// spaces between every pair of elements, including empty words and lists.
LG_INLINE void lg_element_list(LgRun *run, const char *op, LgElement *element, const LgValue *items)
{
    for (const LgValue *item = items; item->kind != LG_NO_OUTPUT; ++item) {
        lg_visit_item(run);
        if (item != items) lg_element_append(run, op, element, " ");
        if (item->kind == LG_WORD) {
            lg_element_append(run, op, element, item->as.word);
        } else {
            lg_element_append(run, op, element, "[");
            lg_element_list(run, op, element, item->as.list);
            lg_element_append(run, op, element, "]");
        }
    }
}

LG_INLINE LgValue lg_http_element(LgRun *run, const char *op, unsigned argc, const LgValue *args)
{
    char text[LG_TEXT_CAPACITY];
    if (argc < 2) lg_fail(run, "Not enough inputs to %s", op);
    if (args[0].kind != LG_WORD)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(args[0], text));
    if (args[1].kind != LG_WORD && args[1].kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(args[1], text));
    if (argc % 2) lg_fail(run, "Not enough inputs to %s", op);
    for (unsigned i = 2; i < argc; ++i)
        if (args[i].kind != LG_WORD)
            lg_fail(run, "%s doesn't like %s as input", op, lg_text(args[i], text));

    LgElement element = { .used = 0 };
    lg_element_append(run, op, &element, "<");
    lg_element_append(run, op, &element, args[0].as.word);
    for (unsigned i = 2; i < argc; i += 2) {
        lg_element_append(run, op, &element, " ");
        lg_element_append(run, op, &element, args[i].as.word);
        lg_element_append(run, op, &element, "=");
        lg_element_append(run, op, &element, args[i + 1].as.word);
    }
    lg_element_append(run, op, &element, ">");
    if (args[1].kind == LG_WORD)
        lg_element_append(run, op, &element, args[1].as.word);
    else
        lg_element_list(run, op, &element, args[1].as.list);
    lg_element_append(run, op, &element, "</");
    lg_element_append(run, op, &element, args[0].as.word);
    lg_element_append(run, op, &element, ">");
    return lg_owned_word(run, element.bytes, element.used);
}
