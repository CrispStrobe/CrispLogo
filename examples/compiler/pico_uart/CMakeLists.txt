# Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
cmake_minimum_required(VERSION 3.18)

set(PICO_BOARD pico CACHE STRING "Pico SDK board")
set(PICO_NO_PICOTOOL ON CACHE BOOL "Use the installed picotool without downloading it")
include(../../../pico_sdk_import.cmake)
project(logo_pico C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

if(PICO_PLATFORM STREQUAL "rp2040")
    set(uf2_platform rp2040)
    set(uf2_family rp2040)
elseif(PICO_PLATFORM STREQUAL "rp2350-arm-s")
    set(uf2_platform rp2350)
    set(uf2_family rp2350-arm-s)
    if(PICO_RP2350_A2_SUPPORTED)
        set(uf2_args --abs-block)
    endif()
else()
    message(FATAL_ERROR "Choose -DPICO_BOARD=pico or -DPICO_BOARD=pico2 for the Arm UART host.")
endif()
if(NOT EXISTS "${LOGOC}" OR NOT EXISTS "${LOGO_SOURCE}")
    message(FATAL_ERROR "Pass absolute -DLOGOC and -DLOGO_SOURCE paths.")
endif()
find_program(LOGO_PICOTOOL picotool REQUIRED)

set(generated "${CMAKE_CURRENT_BINARY_DIR}/logo_program.c")
get_filename_component(source_dir "${LOGO_SOURCE}" DIRECTORY)
get_filename_component(source_name "${LOGO_SOURCE}" NAME)
add_custom_command(
    OUTPUT "${generated}"
    COMMAND "${LOGOC}" --target c99 "${source_name}" -o "${generated}"
    DEPENDS "${LOGOC}" "${LOGO_SOURCE}"
    WORKING_DIRECTORY "${source_dir}"
    VERBATIM
)
set_source_files_properties("${generated}" PROPERTIES HEADER_FILE_ONLY TRUE)
add_executable(logo_pico main.c "${generated}")
target_include_directories(logo_pico PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_definitions(logo_pico PRIVATE PICO_STACK_SIZE=4096)
target_link_libraries(logo_pico PRIVATE pico_stdlib hardware_uart m)
option(LOGO_PICO_LINK_AUDIT "Record the LLVM linker inputs for the generated application" OFF)
if(LOGO_PICO_LINK_AUDIT)
    if(NOT CMAKE_C_COMPILER_ID STREQUAL "Clang")
        message(FATAL_ERROR "LOGO_PICO_LINK_AUDIT requires the Arm Clang/LLD toolchain.")
    endif()
    target_link_options(logo_pico PRIVATE
        "LINKER:--why-extract=${CMAKE_CURRENT_BINARY_DIR}/logo_pico.extract.tsv"
        "LINKER:--reproduce=${CMAKE_CURRENT_BINARY_DIR}/logo_pico.link.tar"
    )
endif()
pico_enable_stdio_uart(logo_pico 0)
pico_enable_stdio_usb(logo_pico 0)
pico_add_extra_outputs(logo_pico)

set(uf2 "${CMAKE_CURRENT_BINARY_DIR}/logo_pico.uf2")
add_custom_command(
    OUTPUT "${uf2}"
    COMMAND "${LOGO_PICOTOOL}" uf2 convert --quiet "$<TARGET_FILE:logo_pico>" "${uf2}"
            --platform "${uf2_platform}" --family "${uf2_family}" ${uf2_args}
    DEPENDS logo_pico
    VERBATIM
)
add_custom_target(logo_pico_uf2 ALL DEPENDS "${uf2}")
