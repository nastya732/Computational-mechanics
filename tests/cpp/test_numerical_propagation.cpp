#include <gtest/gtest.h>

#include <cmath>
#include <cstddef>

#include "KeplerToRV.hpp"
#include "NumericalPropagation.hpp"
#include "OrbitalPrediction.hpp"
#include "ZonalGravity.hpp"

namespace {

constexpr double kMu = 3.986004418e14;   // м^3/с^2
constexpr double kJ2 = 1.08263e-3;
constexpr double kEarthRadius = 6378137.0;   // м
constexpr double kPi = 3.14159265358979323846;
constexpr double kStep = 10.0;           // с
constexpr double kOrbits = 10.0;

// Почти круговая орбита высотой 675 км, i = 98.1 град (пример из статьи)
KeplerElements MakeLeoElements() {
    KeplerElements k;
    k.a    = kEarthRadius + 675000.0;
    k.e    = 0.001;
    k.i    = 98.1 * kPi / 180.0;
    k.RAAN = 30.0 * kPi / 180.0;
    k.w    = 40.0 * kPi / 180.0;
    k.nu   = 0.0;
    return k;
}

double Period(const double a) {
    return 2.0 * kPi * std::sqrt(a * a * a / kMu);
}

}  // namespace

// Ускорение должно совпадать с градиентом потенциала (центральная разность)
TEST(ZonalGravity, AccelerationIsGradientOfPotential) {
    const Eigen::Vector3d r(4.0e6, 3.0e6, 5.5e6);
    const double h = 1.0;   // м

    Eigen::Vector3d gradient;
    for (int k = 0; k < 3; ++k) {
        Eigen::Vector3d shift = Eigen::Vector3d::Zero();
        shift[k] = h;
        gradient[k] = (PotentialJ2(r + shift, kMu, kJ2, kEarthRadius) -
                       PotentialJ2(r - shift, kMu, kJ2, kEarthRadius)) / (2.0 * h);
    }

    const Eigen::Vector3d acceleration = AccelerationJ2(r, kMu, kJ2, kEarthRadius);
    EXPECT_LT((gradient - acceleration).norm() / acceleration.norm(), 1e-7);
}

// Размеры списков, начало и конец по времени, первый элемент совпадает с заданным
TEST(IntegrateJ2, TrajectoryIsConsistent) {
    const KeplerElements kep = MakeLeoElements();
    const TrajectoryData data = IntegrateJ2(KeplerToRV(kep, kMu), kStep, kOrbits, kMu, kJ2, kEarthRadius);

    const int num_steps = static_cast<int>(kOrbits * Period(kep.a) / kStep);
    ASSERT_EQ(data.time.size(), static_cast<std::size_t>(num_steps + 1));
    EXPECT_EQ(data.positions.size(), data.time.size());
    EXPECT_EQ(data.velocities.size(), data.time.size());
    EXPECT_EQ(data.elements.size(), data.time.size());
    EXPECT_EQ(data.energy.size(), data.time.size());

    EXPECT_DOUBLE_EQ(data.time.front(), 0.0);
    EXPECT_NEAR(data.time.back(), num_steps * kStep, 1e-6);
    EXPECT_NEAR(data.elements.front().a / kep.a, 1.0, 1e-9);
    EXPECT_NEAR(data.elements.front().e, kep.e, 1e-9);
}

// При J2 = 0 численное решение совпадает с аналитическим кеплеровым (OrbitalPrediction)
TEST(IntegrateJ2, MatchesKeplerWhenJ2IsZero) {
    const Cartesian s0 = KeplerToRV(MakeLeoElements(), kMu);
    const TrajectoryData data = IntegrateJ2(s0, kStep, kOrbits, kMu, 0.0, kEarthRadius);

    const std::size_t n = data.time.size();
    for (const std::size_t k : {n / 10, n / 2, n - 1}) {
        SCOPED_TRACE(k);
        const Cartesian ref = OrbitalPrediction(s0, 0.0, data.time[k], kMu);
        EXPECT_LT((data.positions[k] - ref.r).norm(), 1.0);       // м
        EXPECT_LT((data.velocities[k] - ref.v).norm(), 1e-3);     // м/с
    }
}

// Поле J2 консервативно: E = v^2/2 - U постоянна (RK4 не симплектичен, допускается медленный дрейф)
TEST(IntegrateJ2, EnergyConserved) {
    const TrajectoryData data =
        IntegrateJ2(KeplerToRV(MakeLeoElements(), kMu), kStep, kOrbits, kMu, kJ2, kEarthRadius);

    const double energy_0 = data.energy.front();
    double max_drift = 0.0;
    for (const double energy : data.energy) {
        const double drift = std::abs((energy - energy_0) / energy_0);
        if (drift > max_drift) {
            max_drift = drift;
        }
    }
    EXPECT_LT(max_drift, 1e-9);
}

// Поле осесимметрично: сохраняется проекция момента на ось z (вектор h прецессирует)
TEST(IntegrateJ2, AngularMomentumZConserved) {
    const TrajectoryData data =
        IntegrateJ2(KeplerToRV(MakeLeoElements(), kMu), kStep, kOrbits, kMu, kJ2, kEarthRadius);

    const double h_z_0 = data.positions.front().cross(data.velocities.front()).z();
    double max_drift = 0.0;
    for (std::size_t k = 0; k < data.time.size(); ++k) {
        const double h_z = data.positions[k].cross(data.velocities[k]).z();
        const double drift = std::abs((h_z - h_z_0) / h_z_0);
        if (drift > max_drift) {
            max_drift = drift;
        }
    }
    EXPECT_LT(max_drift, 1e-9);
}

// Вековой уход долготы узла: dRAAN/dt = -1.5 * J2 * n * (Re/p)^2 * cos(i)
TEST(IntegrateJ2, NodalPrecessionMatchesSecularRate) {
    const KeplerElements kep = MakeLeoElements();
    const TrajectoryData data = IntegrateJ2(KeplerToRV(kep, kMu), kStep, kOrbits, kMu, kJ2, kEarthRadius);

    const double n = std::sqrt(kMu / (kep.a * kep.a * kep.a));
    const double p = kep.a * (1.0 - kep.e * kep.e);
    const double expected = -1.5 * kJ2 * n * std::pow(kEarthRadius / p, 2) *
                            std::cos(kep.i) * data.time.back();

    const double actual = data.elements.back().RAAN - kep.RAAN;
    EXPECT_NEAR(actual / expected, 1.0, 0.01);
}