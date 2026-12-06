#include "ZonalGravity.hpp"

#include <cmath>

// экваториальный радиус Земли», Re ≈ 6378 км
double PotentialJ2(const Eigen::Vector3d& r, const double mu, 
                const double J2, const double Re) { // потенциал притяжения
    const double r_mod   = r.norm();
    const double sin_lat = r.z() / r_mod;                         // sin(широты) = z / r
    const double k       = J2 * (Re / r_mod) * (Re / r_mod);

    return mu / r_mod * (1.0 - 0.5 * k * (3.0 * sin_lat * sin_lat - 1.0));
}

Eigen::Vector3d AccelerationJ2(const Eigen::Vector3d& r, const double mu,
                const double J2, const double Re) { // ускорение 
    const double r_sq  = r.squaredNorm();
    const double r_mod = std::sqrt(r_sq);
    const double z_sq_over_r_sq = r.z() * r.z() / r_sq;
    const double k = 1.5 * J2 * Re * Re / r_sq;  // общая поправка на сплюснутость

    // проекции ускорения (a = grad(U))
    const double factor_xy = 1.0 + k * (1.0 - 5.0 * z_sq_over_r_sq);
    const double factor_z  = 1.0 + k * (3.0 - 5.0 * z_sq_over_r_sq);
    const double c = -mu / (r_sq * r_mod);

    return Eigen::Vector3d(c * factor_xy * r.x(),
                           c * factor_xy * r.y(),
                           c * factor_z  * r.z());
    // возвращает a = (a_x, a_y, a_z)
    // если J2 = 0, то это случай обычного кеплерова притяжения, т.е. a = -mu*r/r^3
}