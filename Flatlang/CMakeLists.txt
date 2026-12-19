cmake_minimum_required(VERSION 3.16)
project(FlatLang VERSION 1.0.0 LANGUAGES C)
include(CTest)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

include(cmake/NativeDirectives.cmake)
set(FL_PROJECT_LINKER "" CACHE FILEPATH "Project linker whose C directives are compiled with the engine")
file(GLOB FL_NATIVE_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/natdirs/*.c")
file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/generated")
fl_native_registry("${CMAKE_CURRENT_SOURCE_DIR}/natdirs/main.h"
                   "${CMAKE_CURRENT_BINARY_DIR}/generated/native_registry.h")

set(FL_SOURCES
    src/api.c src/memory.c src/index.c src/source.c src/bits.c src/numbers.c
    src/values.c src/core_parser.c src/data_parser.c src/tables.c src/table_write.c
    src/orchestrator.c src/program.c src/execution.c src/compiler.c
    src/platform.c src/project.c src/project_directives.c src/fmem_format.c src/fmem_reader.c
    src/fmem_writer.c src/memory_loader.c src/directives.c src/directive_args.c
    src/directive_state.c ${FL_NATIVE_SOURCES} ${FL_EXTERNAL_SOURCES})

add_library(flatlang_core STATIC ${FL_SOURCES})
target_include_directories(flatlang_core PUBLIC include PRIVATE src "${CMAKE_CURRENT_BINARY_DIR}/generated")
add_library(flatlang_api SHARED ${FL_SOURCES})
target_compile_definitions(flatlang_api PRIVATE FL_SHARED)
target_include_directories(flatlang_api PUBLIC include PRIVATE src "${CMAKE_CURRENT_BINARY_DIR}/generated")
add_executable(flatlang src/main.c)
target_include_directories(flatlang PRIVATE src)
target_link_libraries(flatlang PRIVATE flatlang_core)

set(FL_TARGETS flatlang_core flatlang_api flatlang)
option(FL_BUILD_BENCHMARKS "Build the isolated compilation benchmark worker" OFF)
if(FL_BUILD_BENCHMARKS)
    add_executable(flatlang_bench benchmarks/native_worker.c)
    target_include_directories(flatlang_bench PRIVATE src)
    target_link_libraries(flatlang_bench PRIVATE flatlang_core)
    if(WIN32)
        target_link_libraries(flatlang_bench PRIVATE psapi)
    endif()
    list(APPEND FL_TARGETS flatlang_bench)
endif()
if(BUILD_TESTING)
    add_executable(flatlang_native_tests tests/native.c)
    target_include_directories(flatlang_native_tests PRIVATE src)
    target_link_libraries(flatlang_native_tests PRIVATE flatlang_core)
    list(APPEND FL_TARGETS flatlang_native_tests)
    add_test(NAME native COMMAND flatlang_native_tests)
    find_package(Python3 COMPONENTS Interpreter)
    if(Python3_Interpreter_FOUND)
        add_test(NAME parity
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/parity.py
                --library $<TARGET_FILE:flatlang_api>
                --executable $<TARGET_FILE:flatlang>)
        add_test(NAME fmem_parity
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/fmem_parity.py
                --library $<TARGET_FILE:flatlang_api>
                --executable $<TARGET_FILE:flatlang>)
        add_test(NAME mutable_tables
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/mutable_tables.py
                $<TARGET_FILE:flatlang>)
        add_test(NAME directives
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/directives.py
                --executable $<TARGET_FILE:flatlang>
                --library $<TARGET_FILE:flatlang_api>)
        add_test(NAME native_discovery
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/native_discovery.py
                --source ${CMAKE_CURRENT_SOURCE_DIR} --build ${CMAKE_BINARY_DIR}
                --cmake ${CMAKE_COMMAND})
        add_test(NAME external_directives
            COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/tests/external_directives.py
                --source ${CMAKE_CURRENT_SOURCE_DIR} --build ${CMAKE_BINARY_DIR}
                --cmake ${CMAKE_COMMAND})
    endif()
endif()

foreach(target ${FL_TARGETS})
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4 /utf-8)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic)
        if(NOT WIN32)
            target_compile_definitions(${target} PRIVATE _XOPEN_SOURCE=700)
        endif()
    endif()
    if(WIN32)
        target_link_libraries(${target} PRIVATE shell32)
    endif()
endforeach()
