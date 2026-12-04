#!/usr/bin/env python3
# Copyright 2026 CrispStrobe contributors. SPDX-License-Identifier: MIT
"""Embed the public CA certificates selected by the firmware builder."""

import argparse
from pathlib import Path
import re
import ssl


def embed_certificates(text):
    block = re.compile(
        r"-----BEGIN CERTIFICATE-----\n[A-Za-z0-9+/=\n]+\n-----END CERTIFICATE-----"
    )
    remaining = text.replace("\r\n", "\n").strip()
    certs = []
    while remaining:
        match = block.match(remaining)
        if not match:
            raise ValueError("expected a PEM bundle containing only public CA certificates")
        # Parse each entry on its own: an unrelated certificate cannot make a
        # malformed entry or a leaf certificate pass this check.
        certificate = match.group()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cadata=certificate)
        der = ssl.PEM_cert_to_DER_cert(certificate)
        if der not in context.get_ca_certs(binary_form=True):
            raise ValueError("certificate is not a certificate authority")
        certs.append(ssl.DER_cert_to_PEM_cert(der))
        remaining = remaining[match.end():].lstrip()
    if not certs:
        raise ValueError("the supplied bundle is empty")
    lines = "".join(certs).splitlines()
    literals = "\n".join(f'    "{line}\\n"' for line in lines)
    return ('// Generated from the builder-supplied public certificates.\n'
            '#include "ca_certs.h"\n\n'
            f'const char ca_certs_pem[] =\n{literals};\n\n'
            'const size_t ca_certs_pem_len = sizeof(ca_certs_pem);\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        source = embed_certificates(args.bundle.read_text(encoding="ascii"))
        args.output.write_text(source, encoding="ascii")
    except (OSError, ValueError) as error:
        parser.exit(1, f"CA bundle: {error}\n")


if __name__ == "__main__":
    main()
