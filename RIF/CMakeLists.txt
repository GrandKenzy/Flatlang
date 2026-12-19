cmake_minimum_required(VERSION 3.16)
project(RIF VERSION 0.1.0 LANGUAGES C)
include(CTest)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# Reuse the C engine and its FMEM writer; RIF alone parses @block.
set(FL_PROJECT_LINKER "${CMAKE_CURRENT_SOURCE_DIR}/example/linker"
    CACHE FILEPATH "Linker for directives compiled with the FlatLang engine")
add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/../Flatlang" "${CMAKE_CURRENT_BINARY_DIR}/flatlang")

add_executable(rif main.c blocks.c buffer.c file_io.c build_files.c paths.c memory_build.c)
target_link_libraries(rif PRIVATE flatlang_core)
# Build-tree binaries use the original header compiled into flatlang_core.
target_compile_definitions(rif PRIVATE
    "RIF_DIRECTIVES_HEADER=\"${CMAKE_CURRENT_SOURCE_DIR}/directives/rifdir.h\"")
if(MSVC)
    target_compile_options(rif PRIVATE /W4 /utf-8)
else()
    target_compile_options(rif PRIVATE -Wall -Wextra -Wpedantic)
endif()
if(WIN32)
    target_link_libraries(rif PRIVATE shell32)
endif()

if(BUILD_TESTING)
    add_executable(rif_stack_test tests/stack.c)
    target_link_libraries(rif_stack_test PRIVATE flatlang_core)
    add_test(NAME rif_stack COMMAND rif_stack_test ${CMAKE_CURRENT_SOURCE_DIR}/example/linker)
    find_package(Python3 COMPONENTS Interpreter)
    if(Python3_Interpreter_FOUND)
        add_test(NAME rif_blocks
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/blocks.py
                --rif $<TARGET_FILE:rif> --flatlang $<TARGET_FILE:flatlang>)
    endif()
endif()
