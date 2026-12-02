cmake_minimum_required(VERSION 3.20)
project(sf_composition LANGUAGES C CXX)
option(COMPOSITION_CPP "Compile the same host sources as C++17" OFF)
set(COMPOSITION_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../.." CACHE PATH "Source repository")
set(COMPOSITION_SF_SOURCE "${COMPOSITION_ROOT}/experiments/tsl9-v4160-system-clock-query/src/system_clock_query.c" CACHE FILEPATH "SF implementation or isolated mutant")
set(COMPOSITION_TEST_SOURCE "${CMAKE_CURRENT_SOURCE_DIR}/test-composition.c" CACHE FILEPATH "Independent harness or isolated mutant")
set(srcs
 "${COMPOSITION_ROOT}/experiments/tsl9-v4160-reset-contract/src/reset_contract.c"
 "${COMPOSITION_ROOT}/experiments/tsl9-resident-entry-reference/src/resident_entry.c"
 "${COMPOSITION_ROOT}/experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.c"
 "${COMPOSITION_ROOT}/experiments/tsl9-v4160-runtime-loop/src/runtime_loop.c"
 "${COMPOSITION_SF_SOURCE}" "${COMPOSITION_TEST_SOURCE}")
if(COMPOSITION_CPP)
 set_source_files_properties(${srcs} PROPERTIES LANGUAGE CXX)
endif()
add_executable(host-composition ${srcs})
set_target_properties(host-composition PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES CXX_STANDARD 17 CXX_STANDARD_REQUIRED YES)
foreach(part tsl9-v4160-reset-contract tsl9-resident-entry-reference tsl9-v4160-runtime-loop tsl9-v4160-system-clock-query)
 target_include_directories(host-composition PRIVATE "${COMPOSITION_ROOT}/experiments/${part}/src")
endforeach()
if(MSVC)
 target_compile_options(host-composition PRIVATE /W4 /WX /Od)
 target_compile_definitions(host-composition PRIVATE _CRT_SECURE_NO_WARNINGS)
else()
 target_compile_options(host-composition PRIVATE -Wall -Wextra -Werror -Wno-misleading-indentation -O0)
endif()
