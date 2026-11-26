add_library(KeplerConversions STATIC
    library/Anomalies.cpp
    library/KeplerToRV.cpp
    library/RVToKepler.cpp
    library/OrbitalPrediction.cpp
)

target_include_directories(KeplerConversions PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/library)
target_link_libraries(KeplerConversions PUBLIC Eigen3::Eigen)