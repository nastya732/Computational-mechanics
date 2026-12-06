#pragma once
#include <Eigen/Dense>

// J2 - вторая зональная гармоника (сплюснутость Земли), Re - экваториальный радиус Земли.
// Значения задаются снаружи (из Python или теста); mu, Re и r должны быть в одних единицах.

// Потенциал притяжения Земли с учётом второй зональной гармоники J2:
//   U = mu/r * (1 - J2 * (Re/r)^2 * (3 z^2/r^2 - 1) / 2)
// (U > 0, ускорение a = grad U, полная энергия E = v^2/2 - U)
double PotentialJ2(const Eigen::Vector3d& r, double mu, double J2, double Re);

// Ускорение a = grad U (mu, Re и r в согласованных единицах)
Eigen::Vector3d AccelerationJ2(const Eigen::Vector3d& r, double mu, double J2, double Re);