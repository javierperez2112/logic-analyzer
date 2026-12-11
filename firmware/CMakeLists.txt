cmake_minimum_required(VERSION 3.13)

set(PICO_BOARD instrumento)
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)
include(pico_sdk_import.cmake)

project(instrumento C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(instrumento
    src/main.c
    src/usb_desc.c
    src/ctrl.c
    src/capture.c
    src/awg.c
    src/uart_bridge.c
    src/calib.c
)
pico_generate_pio_header(instrumento ${CMAKE_CURRENT_LIST_DIR}/src/pio/instr.pio)
target_include_directories(instrumento PRIVATE ${CMAKE_CURRENT_LIST_DIR}/src)
target_compile_options(instrumento PRIVATE -Wall -Wextra -Wno-unused-parameter)
target_link_libraries(instrumento
    pico_stdlib pico_multicore pico_unique_id pico_flash pico_bootrom
    hardware_pio hardware_dma hardware_i2c hardware_adc hardware_flash
    hardware_vreg hardware_clocks
    tinyusb_device)
target_link_options(instrumento PRIVATE -Wl,--print-memory-usage)
pico_set_program_name(instrumento "instrumento")
pico_add_extra_outputs(instrumento)
