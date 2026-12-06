# Embed the readable support sources in logoc so its output can be moved alone.
file(READ "${ROOT}/LICENSE" license HEX)
if(JS)
    file(READ "${ROOT}/compiler/js_runtime.mjs" runtime HEX)
    set(symbol logo_js_runtime)
elseif(COMPACT)
    file(READ "${ROOT}/compiler/compact_runtime.h" runtime HEX)
    set(symbol lc_compact_runtime)
else()
    file(READ "${ROOT}/core/format_number_impl.h" formatter HEX)
    file(READ "${ROOT}/core/n_number_impl.h" n_number HEX)
    file(READ "${ROOT}/compiler/runtime.h" runtime HEX)
    # Keep the PCG code and its complete MIT grant together, and emit
    # them only in applications which can enter seeded random mode.
    file(READ "${ROOT}/third_party/pcg/pcg32_impl.h" pcg HEX)
    file(READ "${ROOT}/third_party/pcg/LICENSE-MIT.txt" pcg_license HEX)
    set(symbol lc_runtime)
endif()
# A C comment encloses the upstream MIT notice in the generated translation unit.
function(emit_array mode symbol bytes)
    string(REGEX REPLACE "(..)" "0x\\1," bytes "${bytes}")
    string(REPLACE "0x0a," "0x0a,\n" bytes "${bytes}")
    file(${mode} "${OUTPUT}" "static const unsigned char ${symbol}[] = {\n${bytes}\n};\n")
endfunction()

emit_array(WRITE ${symbol} "2f2a0a${license}0a2a2f0a${formatter}0a${n_number}${runtime}0a")

if(NOT COMPACT AND NOT JS)
    emit_array(APPEND lc_pcg_runtime "2f2a0a${pcg_license}0a2a2f0a${pcg}0a")
    file(READ "${ROOT}/compiler/sequence_runtime.h" sequence HEX)
    emit_array(APPEND lc_sequence_runtime "${sequence}0a")
    file(READ "${ROOT}/compiler/word_runtime.h" word HEX)
    emit_array(APPEND lc_word_runtime "${word}0a")
endif()
