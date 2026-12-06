#include "NumericalPropagation.hpp"

#include <cmath>
#include <numbers>

#include "RVToKepler.hpp"


// Записывает состояние y = (r, v) в момент времени t в конец всех списков траектории.
void SaveState(TrajectoryData& data, const double t, const Vector6d& y,
               const double mu, const double J2, const double Re) {

    Cartesian state;
    state.r = y.head<3>();
    state.v = y.tail<3>();

    data.time.push_back(t);
    data.positions.push_back(state.r);
    data.velocities.push_back(state.v);

    // Перевод (r, v) -> кеплеровы элементы в текущий момент
    data.elements.push_back(RVToKepler(state, mu));

    data.energy.push_back(state.v.squaredNorm() / 2.0 - PotentialJ2(state.r, mu, J2, Re));
}



Vector6d RightHandSideJ2(const double /*t*/, const Vector6d& y,
                         const double mu, const double J2, const double Re) {
    const Eigen::Vector3d r = y.head<3>();
    const Eigen::Vector3d v = y.tail<3>();

    Vector6d dy_dt;
    dy_dt.head<3>() = v;                                
    dy_dt.tail<3>() = AccelerationJ2(r, mu, J2, Re);    
    return dy_dt;
}


Vector6d RK4StepJ2(const double t, const Vector6d& y, const double h,
                   const double mu, const double J2, const double Re) {
    const Vector6d k1 = RightHandSideJ2(t,           y,                mu, J2, Re);
    const Vector6d k2 = RightHandSideJ2(t + 0.5 * h, y + 0.5 * h * k1, mu, J2, Re);
    const Vector6d k3 = RightHandSideJ2(t + 0.5 * h, y + 0.5 * h * k2, mu, J2, Re);
    const Vector6d k4 = RightHandSideJ2(t + h,       y + h * k3,       mu, J2, Re);

    return y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4);
}

TrajectoryData IntegrateJ2(const Cartesian& state0, const double dt, const double num_orbits,
                           const double mu, const double J2, const double Re) {
    // Период начальной орбиты T = 2*pi*sqrt(a^3/mu); большую полуось a берём из (r0, v0)
    const KeplerElements kep0 = RVToKepler(state0, mu);
    const double T = 2.0 * std::numbers::pi * std::sqrt(kep0.a * kep0.a * kep0.a / mu);

    // Число шагов на заданное число витков (int отбрасывает дробную часть, как int(...) в Python)
    const int num_steps = static_cast<int>(num_orbits * T / dt);

    TrajectoryData data;
    data.time.reserve(num_steps + 1);
    data.positions.reserve(num_steps + 1);
    data.velocities.reserve(num_steps + 1);
    data.elements.reserve(num_steps + 1);
    data.energy.reserve(num_steps + 1);

    // Начальное состояние: y0 = (r0, v0), время отсчитываем от нуля
    Vector6d y;
    y << state0.r, state0.v;
    double t = 0.0;

    SaveState(data, t, y, mu, J2, Re);                  // сохраняем начальное состояние

    // Цикл по шагам: на каждом шаге переходим от момента t_i к моменту t_i + dt
    for (int i = 0; i < num_steps; ++i) {
        y = RK4StepJ2(t, y, dt, mu, J2, Re);
        t += dt;
        SaveState(data, t, y, mu, J2, Re);
    }

    return data;
}