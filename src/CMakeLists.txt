# Создаем библиотеку
add_library(KeplerConversions STATIC
    library/KeplerToRV.cpp
    library/RVToKepler.cpp
    library/Anomalies.cpp
    library/OrbitalPrediction.cpp
    library/ZonalGravity.cpp
    library/NumericalPropagation.cpp
)

# Стандарт C++20 (PUBLIC: передастся всем, кто использует библиотеку).
# Нужен для std::numbers::pi и для {.r = r, .v = v}
target_compile_features(KeplerConversions PUBLIC cxx_std_20)

# Пути к заголовкам: #include "OrbitalPrediction.hpp"
target_include_directories(KeplerConversions PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/library)

# Eigen
target_link_libraries(KeplerConversions PUBLIC Eigen3::Eigen)

# Статическая библиотека должна быть PIC, чтобы войти в Python-модуль (.so)
set_target_properties(KeplerConversions PROPERTIES POSITION_INDEPENDENT_CODE ON)