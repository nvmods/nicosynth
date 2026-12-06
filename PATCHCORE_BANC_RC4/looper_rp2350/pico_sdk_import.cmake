# Import minimal du Pico SDK. Définir PICO_SDK_PATH dans l'environnement ou
# sur la ligne de commande CMake avant de configurer le projet.
if (NOT DEFINED PICO_SDK_PATH)
  if (DEFINED ENV{PICO_SDK_PATH})
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
  else()
    message(FATAL_ERROR "PICO_SDK_PATH non défini. Installez Pico SDK 2.3+ puis définissez PICO_SDK_PATH.")
  endif()
endif()
file(TO_CMAKE_PATH "${PICO_SDK_PATH}" PICO_SDK_PATH)
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
