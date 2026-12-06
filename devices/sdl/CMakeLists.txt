find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL2 REQUIRED IMPORTED_TARGET sdl2>=2.0.5)

add_library(logo_sdl_app STATIC
    sdl_app.c sdl_turtle.c
    ../host/host_hardware.c ../host/host_storage.c)
target_link_libraries(logo_sdl_app PUBLIC logo_session PkgConfig::SDL2)
# Supply the SDL registration unit directly to each SDL executable so that the
# linker's normal archive search leaves logo_core's default turtle unit unused.
target_sources(logo_sdl_app INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/sdl_primitives.c")

add_executable(logo-sdl sdl_main.c)
target_link_libraries(logo-sdl PRIVATE logo_sdl_app)

include(GNUInstallDirs)
install(TARGETS logo-sdl RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}")
set(sdl_data "${CMAKE_INSTALL_DATADIR}/crisplogo-sdl")
install(FILES "${PROJECT_SOURCE_DIR}/web/examples/square.lgo" DESTINATION "${sdl_data}/examples")
install(FILES "${PROJECT_SOURCE_DIR}/LICENSE" DESTINATION "${sdl_data}/licenses" RENAME pico-logo-MIT.txt)
install(FILES "${PROJECT_SOURCE_DIR}/third_party/tailwindcss/LICENSE" DESTINATION "${sdl_data}/licenses" RENAME tailwindcss-MIT.txt)
install(FILES "${PROJECT_SOURCE_DIR}/third_party/pcg/LICENSE-MIT.txt" DESTINATION "${sdl_data}/licenses" RENAME pcg-MIT.txt)
install(FILES "${PROJECT_SOURCE_DIR}/third_party/littlefs/LICENSE.md" DESTINATION "${sdl_data}/licenses" RENAME littlefs-BSD-3-Clause.txt)
install(FILES "${PROJECT_SOURCE_DIR}/third_party/sdl2/LICENSE.txt" DESTINATION "${sdl_data}/licenses" RENAME SDL2-zlib.txt)

if(BUILD_TESTING)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    add_executable(test_sdl_host "${PROJECT_SOURCE_DIR}/tests/test_sdl_host.c")
    target_link_libraries(test_sdl_host PRIVATE logo_sdl_app)
    add_test(NAME test_sdl_host COMMAND "${Python3_EXECUTABLE}"
        "${PROJECT_SOURCE_DIR}/tests/test_sdl_host.py" "$<TARGET_FILE:test_sdl_host>")
    set_tests_properties(test_sdl_host PROPERTIES TIMEOUT 90)
endif()
