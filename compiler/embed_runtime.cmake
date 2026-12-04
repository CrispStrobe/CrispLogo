# Embed the readable support sources in logoc so its output can be moved alone.
file(READ "${ROOT}/LICENSE" license HEX)
file(READ "${ROOT}/core/format_number_impl.h" formatter HEX)
file(READ "${ROOT}/compiler/runtime.h" runtime HEX)
# A C comment encloses the upstream MIT notice in the generated translation unit.
set(bytes "2f2a0a${license}0a2a2f0a${formatter}0a${runtime}0a")
string(REGEX REPLACE "(..)" "0x\\1," bytes "${bytes}")
string(REPLACE "0x0a," "0x0a,\n" bytes "${bytes}")
file(WRITE "${OUTPUT}" "static const unsigned char lc_runtime[] = {\n${bytes}\n};\n")
