# Use the same closure staging for standalone Linux formulas.
function(port_install_elf_closure)
   option(PORT_INSTALL_GLIBC_ONLY "Stage the non-glibc ELF dependency closure" OFF)
   if(NOT PORT_INSTALL_GLIBC_ONLY)
      return()
   endif()
   if(NOT CMAKE_SYSROOT OR NOT EXISTS "${CMAKE_SYSROOT}/lib64/ld-linux-x86-64.so.2")
      message(FATAL_ERROR "PORT_INSTALL_GLIBC_ONLY needs the x86-64 Linux SDK")
   endif()
   find_package(Python3 REQUIRED COMPONENTS Interpreter)
   find_program(PORT_PATCHELF patchelf REQUIRED)
   set(entries "")
   foreach(entry IN LISTS ARGN)
      string(APPEND entries " \"${entry}\"")
   endforeach()
   install(CODE "
      execute_process(COMMAND \"${Python3_EXECUTABLE}\"
         \"${CMAKE_CURRENT_FUNCTION_LIST_DIR}/stage_elf_closure.py\"
         \"${CMAKE_SYSROOT}\" \"${PORT_RUNTIME_OUTPUT}\"
         \"\$ENV{DESTDIR}\${CMAKE_INSTALL_PREFIX}/binary\" ${entries}
         --patchelf \"${PORT_PATCHELF}\" RESULT_VARIABLE status)
      if(NOT status EQUAL 0)
         message(FATAL_ERROR \"Could not stage the formula ELF closure\")
      endif()")
endfunction()
