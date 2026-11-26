add_executable(kepler_test cpp/main.cpp)
target_link_libraries(kepler_test PRIVATE KeplerConversions GTest::gtest_main)


add_executable(simple_test cpp/prediction_simple.cpp)
target_link_libraries(simple_test PRIVATE KeplerConversions)


add_executable(test_three_functions cpp/test_three_functions.cpp)
target_link_libraries(test_three_functions PRIVATE KeplerConversions GTest::gtest_main)