# Compact C89 console applications

CL12.1 adds an optional `logoc --target c89 SOURCE -o PROGRAM.c` route for
small console programs. The normal `logoc SOURCE -o PROGRAM.c` command keeps
its C99 runtime and host interface. Both targets use the same source parser,
procedure resolution and authored line and byte-column positions.

The first compact profile uses exact integer values from −32767 through
32767, inclusive. Arithmetic checks its operands and result on each operation.
Division must be exact. Quoted words retain their spelling for display. A
numeric operation may read an in-range decimal integer from a word such as
`"007`. A program can print a word, call a procedure, read or change a
caller's binding, and execute `IF` and `REPEAT` with literal instruction
blocks. `OUTPUT` and procedure `STOP` return through native C calls.

The compiler checks the complete program for unsupported operations before
publishing its output, including procedures the entry point never calls.
The initial target defers general floating point, list data, interactive
input and turtle graphics. Compiling for this profile must preserve an
existing output file on failure.

## Host acceptance

Compile the retained application source with strict ISO C89 diagnostics.
Compare an original console program byte for byte with the production file
interpreter. Exercise the exact integer limits, dynamic numeric conversion,
left-to-right effects, early returns, positioned errors and binding or call
capacity exhaustion. Re-run the existing C99 console and turtle tests. ACK
EM44, EM22 and CP/M each have separate execution criteria in the
[compiler roadmap](COMPILER-TARGETS.md#compact-c89-and-ack).
