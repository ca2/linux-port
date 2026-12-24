cmake_minimum_required(VERSION 3.16)
project(port)


if(INCLUDE_AUDIO)

    add_subdirectory(multimedia/id3lib)

endif()


if(INCLUDE_GPU)

    add_subdirectory(graphics3d/glad)
    if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND LINUX_BASELINE_BUILD)
        get_filename_component(ca2_default_external_build_root
            "${CMAKE_CURRENT_SOURCE_DIR}/../../operating_system/external_build" ABSOLUTE)
        set(EXTERNAL_BUILD_ROOT "${ca2_default_external_build_root}" CACHE PATH
            "Shared external build storage")
        add_subdirectory(graphics3d/ktx)
    endif()

endif()


if(NOT ${HAS_SYSTEM_UNAC} OR ${LINUX_BASELINE_BUILD})

    if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND LINUX_BASELINE_BUILD)
        set(UNAC_USE_SYSTEM OFF)
    endif()
    add_subdirectory(base/unac)

endif()


#if(${LINUX_BASELINE_BUILD})
#
#    add_subdirectory(base/zlib)
#
#endif()
#



if(${USE_PORT_FREEIMAGE})

    add_subdirectory(imaging)

endif()



if(${USE_REDSHIFT})

    add_subdirectory(user-generation1/redshift)

endif()







