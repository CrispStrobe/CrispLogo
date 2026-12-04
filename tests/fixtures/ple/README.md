# PLE Logo compatibility fixtures

These three source files are the complete set of Logo programs in the pinned
upstream directory. The upstream guide identifies FMSLogo as their intended
interpreter. Each file is copied byte for byte, including the absence of a final
newline. The accompanying MIT notice is the upstream license, copyright 2014
Ray Toal. The manifest records the commit and SHA-256 of every copied file.
Both execution routes verify the hashes before running each program. These
fixtures belong to the test suite and are outside the native and browser
package inventories. [Pinned upstream directory](https://github.com/rtoal/ple/tree/eb6af6b549121c3fa39f570624f156548fe2a139/logo) · [Upstream license](https://github.com/rtoal/ple/blob/eb6af6b549121c3fa39f570624f156548fe2a139/LICENSE)

| Program | Expected behavior in the Pico dialect |
| --- | --- |
| `hello.lgo` | Print `Hello, World!` and a newline, then succeed. |
| `triple.lgo` | Print the 16 positive integer triples with `a ≤ b ≤ c ≤ 40` and `a² + b² = c²`, including nonprimitive triples. Order by increasing `c`, then increasing `b`. The oracle derives `a` independently from `b` and `c` and checks the full text. |
| `clockhands.lgo` | Excluded from matching output. The program passes the number 12 as a branch of `IFELSE`. Pico requires instruction lists. The expected first diagnostic names `IFELSE` and its input 12, at line 5 where the enclosing `FOR` begins. Both routes must return a source error before producing output. |

The clock program computes eleven times, one for each integer
`floor((43200 × i + 21600) / 11)` seconds after noon for `i = 0…10`.
The first is 12:32:43 and the last is 11:27:16. These describe its intended
calculation. A passing exclusion test counts as a verified refusal, separate
from the two expected successful programs. [Pico IFELSE](../../../reference/Pico_Logo_Reference.md#ifelse)

Run from the repository root using the built host executable or compiled
browser runtime. The second command executes the real WASM module in Node.
It accepts a relocated runtime directory through `PICO_LOGO_RUNTIME`.

```sh
PICO_LOGO_CLI=./build-host/logo node --test tests/test_ple_native.mjs
node --test --test-name-pattern='pinned PLE' tests/test_wasm_adapter.mjs
```
