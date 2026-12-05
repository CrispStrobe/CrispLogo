// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
#include "hardware/uart.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"

#define LOGO_NO_MAIN
#include "logo_program.c"

enum { LOGO_UART_EOF = 4 };

typedef struct {
    bool eof;
    bool after_cr;
} UartInput;

static bool write_bytes(void *context, const char *data, size_t size)
{
    (void)context;
    uart_write_blocking(uart0, (const uint8_t *)data, size);
    return true;
}

static int read_byte(void *context)
{
    UartInput *input = context;
    if (input->eof) return LOGO_INPUT_EOF;
    uint8_t byte = (uint8_t)uart_getc(uart0);
    // The Controller sends CR on Enter. Also accept LF and serial CRLF.
    if (input->after_cr && byte == '\n') byte = (uint8_t)uart_getc(uart0);
    input->after_cr = byte == '\r';
    if (byte == LOGO_UART_EOF) {
        input->eof = true;
        return LOGO_INPUT_EOF;
    }
    return input->after_cr ? '\n' : byte;
}

static void write_text(const char *text)
{
    write_bytes(NULL, text, strlen(text));
}

static void write_unsigned(unsigned value)
{
    // At most ten decimal digits for a Pico unsigned int.
    char digits[10];
    char *start = digits + sizeof digits;
    do {
        *--start = (char)('0' + value % 10u);
        value /= 10u;
    } while (value);
    write_bytes(NULL, start, (size_t)(digits + sizeof digits - start));
}

static void diagnostic(void *context, const char *filename, unsigned line, unsigned column,
                       const char *message)
{
    (void)context;
    write_text("\x1elogo-error ");
    write_text(filename);
    write_text(":");
    write_unsigned(line);
    write_text(":");
    write_unsigned(column);
    write_text(": ");
    write_text(message);
    write_text("\n");
}

int main(void)
{
    uart_init(uart0, 115200);
    gpio_set_function(0, GPIO_FUNC_UART);
    gpio_set_function(1, GPIO_FUNC_UART);

    UartInput input = {0};
    LogoHost host = {.context = &input, .write = write_bytes, .read_byte = read_byte, .diagnostic = diagnostic};
    int status = logo_run(&host);
    write_text("\x1elogo-exit ");
    write_unsigned((unsigned)status);
    write_text("\n");
    uart_tx_wait_blocking(uart0);
    for (;;) __wfi();
}
