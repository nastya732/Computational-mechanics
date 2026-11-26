#include <gtest/gtest.h>

#include <cmath>

#include "OrbitalCoordinates.hpp"   // Cartesian, KeplerElements
#include "KeplerToRV.hpp"           // KeplerToRV(kep, mu)
#include "RVToKepler.hpp"           // RVToKepler(state, mu)
#include "OrbitalPrediction.hpp"    // OrbitalPrediction(state, t0, t, mu)

namespace {

constexpr double kMu  = 398600.4418;   // км^3/с^2
constexpr double kTol = 1e-13;         // относительный допуск

Cartesian MakeState(const Eigen::Vector3d& r, const Eigen::Vector3d& v) {
    Cartesian s;
    s.r = r;
    s.v = v;
    return s;
}

}  


TEST(KeplerTests, RoundTrip) {
    KeplerElements kep;
    kep.a    = 7000.0;
    kep.e    = 0.01;
    kep.i    = 0.5;
    kep.RAAN = 0.3;
    kep.w    = 0.4;
    kep.nu   = 0.5;

    const Cartesian s1 = KeplerToRV(kep, kMu);
    const KeplerElements kep_out = RVToKepler(s1, kMu);
    const Cartesian s2 = KeplerToRV(kep_out, kMu);

    EXPECT_NEAR((s1.r - s2.r).norm(), 0.0, 1e-9);
    EXPECT_NEAR((s1.v - s2.v).norm(), 0.0, 1e-9);
}


// 2. Сохранение полной механической энергии:
TEST(ConservationTests, EnergyConservation) {
    const Cartesian s0 = MakeState(
        Eigen::Vector3d(7000.0, 0.0, 0.0),
        Eigen::Vector3d(0.0, std::sqrt(kMu / 7000.0), 2.0));

    const double E0 = 0.5 * s0.v.squaredNorm() - kMu / s0.r.norm();

    const double dt = 3600.0;
    for (int i = 1; i <= 10; ++i) {
        SCOPED_TRACE(i);

        const Cartesian s = OrbitalPrediction(s0, 0.0, dt * i, kMu);
        const double E = 0.5 * s.v.squaredNorm() - kMu / s.r.norm();

        // Относительное изменение энергии
        const double dE_rel = std::abs(E - E0) / std::abs(E0);
        EXPECT_LT(dE_rel, kTol)
            << "t = " << dt * i
            << ", E0 = " << E0
            << ", E  = " << E;
    }
}


// 3. Сохранение вектора момента импульса h = r × v:
TEST(ConservationTests, AngularMomentumConservation) {
    const Cartesian s0 = MakeState(
        Eigen::Vector3d(7000.0, 0.0, 0.0),
        Eigen::Vector3d(0.0, std::sqrt(kMu / 7000.0), 2.0));

    const Eigen::Vector3d h0 = s0.r.cross(s0.v);
    const double h0_norm = h0.norm();

    const double dt = 3600.0;
    for (int i = 1; i <= 10; ++i) {
        SCOPED_TRACE(i);

        const Cartesian s = OrbitalPrediction(s0, 0.0, dt * i, kMu);
        const Eigen::Vector3d h = s.r.cross(s.v);

        // Относительное изменение ВЕКТОРА момента
        const double dh_rel = (h - h0).norm() / h0_norm;
        EXPECT_LT(dh_rel, kTol)
            << "t = " << dt * i
            << ", h0 = " << h0.transpose()
            << ", h  = " << h.transpose();
    }
}