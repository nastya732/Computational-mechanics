"""Эволюция элементов орбиты под действием J2.

Все расчёты (RK4, перевод (r, v) -> элементы, энергия) выполняет C++ (модуль Kepler).
Здесь только задаётся орбита и рисуются графики.

Запуск:  python examples/j2_evolution.py
"""
import numpy as np
import matplotlib.pyplot as plt
import Kepler


mu = 3.986004418e14      # м^3/с^2
Re = 6378137.0           # м
J2 = 1.08263e-3          # вторая зональная гармоника (J2 = 0 даст чисто кеплерово движение)

a0 = 15.0e6
e0 = 0.5                 # при e = 0.9 радиус перигея 1500 км < Re: орбита пересекала бы Землю

kep0 = Kepler.KeplerElements()
kep0.a = a0
kep0.e = e0
kep0.i = np.radians(51.6)
kep0.RAAN = np.radians(45.0)
kep0.w = np.radians(270.0)
kep0.nu = np.radians(0.0)         # стартуем ровно из перигея

print(f"Задана орбита: a = {a0 / 1000:.0f} км, e = {e0:.4f}, "
      f"высота перигея = {(a0 * (1 - e0) - Re) / 1000:.1f} км")

state0 = Kepler.KeplerToRV(kep0, mu)

dt = 10.0
num_orbits = 3

print(f"Запуск интегрирования на {num_orbits} витков...")
traj = Kepler.IntegrateJ2(state0, dt, num_orbits, mu, J2, Re)
print(f"Готово: {len(traj.time)} точек")

time_hours = np.array(traj.time) / 3600.0

elements = traj.elements        
a = np.array([kep.a for kep in elements]) / 1000.0     # в км
e = np.array([kep.e for kep in elements])
i = np.degrees([kep.i for kep in elements])
RAAN = np.degrees([kep.RAAN for kep in elements])
w = np.degrees([kep.w for kep in elements])


# ------------------------------------------------------------ элементы орбиты
fig, axs = plt.subplots(3, 2, figsize=(15, 12))
fig.suptitle(f'Эволюция элементов орбиты под действием J2 ({num_orbits} витков)', fontsize=16)

axs[0, 0].plot(time_hours, a, 'b-')
axs[0, 0].set_ylabel('a, км')
axs[0, 0].grid(True)

axs[0, 1].plot(time_hours, e, 'r-')
axs[0, 1].set_ylabel('e')
axs[0, 1].grid(True)

axs[1, 0].plot(time_hours, i, 'g-')
axs[1, 0].set_ylabel('i, град')
axs[1, 0].grid(True)

axs[1, 1].plot(time_hours, RAAN, 'm-')
axs[1, 1].set_ylabel('RAAN, град')
axs[1, 1].grid(True)

axs[2, 0].plot(time_hours, w, 'c-')
axs[2, 0].set_ylabel('w, град')
axs[2, 0].set_xlabel('Время, часы')
axs[2, 0].grid(True)

axs[2, 1].axis('off')

plt.tight_layout()
plt.savefig('orbit_plots.png', dpi=300, bbox_inches='tight')
print("Графики элементов сохранены в файл orbit_plots.png")

# ------------------------------------------------------------ энергия
energy = np.array(traj.energy)
plt.figure(figsize=(10, 4))
plt.plot(time_hours, (energy - energy[0]) / abs(energy[0]), 'b-')
plt.xlabel('Время, часы')
plt.ylabel('(E - E0) / |E0|')
plt.title('Сохранение полной энергии E = v²/2 - U')
plt.grid(True)
plt.tight_layout()
plt.savefig('energy_plot.png', dpi=300)
print("График энергии сохранён в файл energy_plot.png")
