set(GRC_INSTALL_DIR /usr/share/gnuradio/grc/blocks)
set(GNURADIO_PYTHON_DIR /usr/lib/python3/dist-packages)

cmake_minimum_required(VERSION 3.8)
project(gr-nmea_parser LANGUAGES CXX C)

find_package(Gnuradio REQUIRED COMPONENTS grc)

message(STATUS "GRC install dir: ${Gnuradio_GRC_INSTALL_DIR}")
message(STATUS "Python dir: ${Gnuradio_PYTHON_DIR}")

install(
    FILES gauge_block/gauge_block_gauge.block.yml
    DESTINATION /usr/share/gnuradio/grc/blocks
)

install(
    FILES gauge_block/gauge_block_gauge.block.yml
    DESTINATION /usr/local/share/gnuradio/grc/blocks
)
