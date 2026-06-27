cmake_minimum_required(VERSION 3.8)
project(ugv_gz)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)

# Install directories
install(DIRECTORY
  launch
  config
  resources
  # meshes
  DESTINATION share/${PROJECT_NAME}/
)

file(GLOB PY_SCRIPTS scripts/*.py)
install(PROGRAMS
    ${PY_SCRIPTS}
    DESTINATION lib/${PROJECT_NAME}
)

ament_package()
