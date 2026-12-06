#pragma once
#include <Eigen/Dense>
#include <vector>

#include "OrbitalCoordinates.hpp"
#include "ZonalGravity.hpp"

// Вектор состояния y = (r, v): y[0:3] = r, y[3:6] = v
using Vector6d = Eigen::Matrix<double, 6, 1>;

// Результат интегрирования: в каждый момент времени сохраняем всё, что нужно для графиков
struct TrajectoryData {
    std::vector<double> time;                  // моменты времени, с
    std::vector<Eigen::Vector3d> positions;    // радиус-векторы r, м
    std::vector<Eigen::Vector3d> velocities;   // скорости v, м/с
    std::vector<KeplerElements> elements;      // оскулирующие кеплеровы элементы
    std::vector<double> energy;                // полная энергия E = v^2/2 - U, м^2/с^2
};

// Правая часть f(t, y) = (v, grad U(r)): Vector6d -> Vector6d
Vector6d RightHandSideJ2(double t, const Vector6d& y, double mu, double J2, double Re);

// Один шаг метода Рунге-Кутты 4-го порядка: (t_i, y_i) -> y_{i+1}, шаг h
Vector6d RK4StepJ2(double t, const Vector6d& y, double h, double mu, double J2, double Re);

// Интегрирует движение от t = 0 на num_orbits витков с шагом dt.
// Число витков считается по периоду начальной орбиты. J2 = 0 даёт чисто кеплерово движение.
TrajectoryData IntegrateJ2(const Cartesian& state0, double dt, double num_orbits, double mu,
                           double J2, double Re);