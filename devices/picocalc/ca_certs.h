//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Public trust anchors supplied for this firmware build by its builder.
//

#ifndef PICOCALC_CA_CERTS_H
#define PICOCALC_CA_CERTS_H

#include <stddef.h>

// PEM-encoded, NUL-terminated bundle of trusted CA roots.
extern const char ca_certs_pem[];

// Length of ca_certs_pem including the terminating NUL (as mbedTLS's PEM parser
// requires).
extern const size_t ca_certs_pem_len;

#endif // PICOCALC_CA_CERTS_H
