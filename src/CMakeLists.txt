cmake_minimum_required(VERSION 3.22)
project(plesetsk-topol-m VERSION 0.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

# The swap-chain report and the raw texture upload use QRhi, which Qt ships as
# a private (version-locked) API.
set(QT_NO_PRIVATE_MODULE_WARNING ON)
find_package(Qt6 6.7 REQUIRED COMPONENTS Core Gui GuiPrivate Qml Quick ShaderTools)
find_package(LayerShellQt REQUIRED)
find_package(yaml-cpp REQUIRED)
find_package(OpenEXR REQUIRED)
find_package(PkgConfig REQUIRED)
pkg_check_modules(PIPEWIRE REQUIRED IMPORTED_TARGET libpipewire-0.3)
qt_standard_project_setup(REQUIRES 6.7)

# The canonical cue and anchor blocks live in docs/ and are parsed from there
# at run time (CONTRACT 0.2.4). This is only the default location.
get_filename_component(PTM_REPO_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)

add_library(ptmcore STATIC
    app/cues.cpp app/cues.h
    app/audio.cpp app/audio.h
    app/scene.cpp app/scene.h app/gasmotion.h
    app/assets.cpp app/assets.h
    app/noise.cpp app/noise.h)
target_link_libraries(ptmcore PUBLIC Qt6::Core Qt6::Gui yaml-cpp::yaml-cpp)
target_compile_definitions(ptmcore PUBLIC PTM_REPO_ROOT="${PTM_REPO_ROOT}")
target_include_directories(ptmcore PUBLIC app)

qt_add_executable(plesetsk-topol-m
    app/main.cpp
    app/sequence.cpp app/sequence.h
    app/scenebridge.cpp app/scenebridge.h
    app/selfcheck.cpp app/selfcheck.h
    app/audioengine.cpp app/audioengine.h
    app/surfaces.cpp app/surfaces.h
    app/offline.cpp app/offline.h
    app/premultexture.cpp app/premultexture.h)
target_link_libraries(plesetsk-topol-m PRIVATE ptmcore Qt6::Qml Qt6::Quick Qt6::GuiPrivate
    LayerShellQt::Interface OpenEXR::OpenEXR PkgConfig::PIPEWIRE)

# The QML files are plain resources: they find each other by directory.
qt_add_resources(plesetsk-topol-m "ptm_qml"
    PREFIX "/"
    FILES
        qml/Pipeline.qml
        qml/Bloom.qml
        qml/TestScene.qml
        qml/AlignMarks.qml
        qml/WidgetSurface.qml
        qml/OverlaySurface.qml
        qml/SideSurface.qml
        qml/OfflineFrame.qml
        qml/BaseScene.qml
        qml/FxScene.qml
        qml/PlateSprite.qml
        qml/RoundTrip.qml)

# GLSL 440 sources are compiled to .qsb at build time and embedded, so nothing
# is compiled at first launch (CONTRACT 5.1). A line `//#include "name.glsl"`
# is replaced by shaders/lib/name.glsl before compilation.
set(PTM_SHADERS test_scene bloom_down bloom_up output side_flash passthrough
    pad shadow apron sprite fireball smoke spill)
set(PTM_SHADER_FILES)
set(PTM_SHADER_OUTPUTS)
file(GLOB PTM_SHADER_LIBS CONFIGURE_DEPENDS shaders/lib/*.glsl)
foreach(name IN LISTS PTM_SHADERS)
    set(src "${CMAKE_CURRENT_SOURCE_DIR}/shaders/${name}.frag")
    set(dst "${CMAKE_CURRENT_BINARY_DIR}/shaders_expanded/${name}.frag")
    file(READ "${src}" text)
    foreach(lib IN LISTS PTM_SHADER_LIBS)
        get_filename_component(libname "${lib}" NAME)
        string(FIND "${text}" "//#include \"${libname}\"" at)
        if(NOT at EQUAL -1)
            file(READ "${lib}" libtext)
            string(REPLACE "//#include \"${libname}\"" "${libtext}" text "${text}")
        endif()
    endforeach()
    file(CONFIGURE OUTPUT "${dst}" CONTENT "${text}" @ONLY)
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${src}")
    list(APPEND PTM_SHADER_FILES "${dst}")
    list(APPEND PTM_SHADER_OUTPUTS "shaders/${name}.frag.qsb")
endforeach()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${PTM_SHADER_LIBS})
qt_add_shaders(plesetsk-topol-m "ptm_shaders"
    PREFIX "/"
    GLSL "150"
    NOHLSL NOMSL
    FILES ${PTM_SHADER_FILES}
    OUTPUTS ${PTM_SHADER_OUTPUTS})

enable_testing()
add_executable(test_cues tests/test_cues.cpp)
target_link_libraries(test_cues PRIVATE ptmcore)
add_test(NAME cues COMMAND test_cues)
add_executable(test_audio tests/test_audio.cpp)
target_link_libraries(test_audio PRIVATE ptmcore)
add_test(NAME audio COMMAND test_audio)
add_executable(test_scene tests/test_scene.cpp)
target_link_libraries(test_scene PRIVATE ptmcore)
add_test(NAME scene COMMAND test_scene)
add_test(NAME pipeline
    COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_pipeline.sh $<TARGET_FILE:plesetsk-topol-m>)
