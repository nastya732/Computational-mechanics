import sys
import numpy as np
import pyvista as pv
from pyvista import examples
from pyvistaqt import QtInteractor

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, 
                             QDoubleSpinBox, QSpinBox, QFormLayout, QGroupBox)
from PyQt6.QtCore import Qt

import Kepler


class OrbitViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Эволюция плоскости орбиты (J2)")
        self.resize(1400, 900)

        # Константы
        self.mu = 3.986004418e14
        self.Re = 6378137.0
        self.J2 = 1.08263e-3

        self.init_ui()
        self.init_3d_scene()
        
        # Сразу строим начальную орбиту
        self.recalculate()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        # --- 3D Сцена ---
        self.plotter = QtInteractor(self)
        layout.addWidget(self.plotter.interactor, stretch=4)

        # --- Панель управления (сбоку) ---
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        layout.addWidget(panel, stretch=1)

        # Группа 1: Параметры орбиты
        orbit_group = QGroupBox("Параметры орбиты")
        orbit_layout = QFormLayout()

        self.spin_hp = QDoubleSpinBox()
        self.spin_hp.setRange(100.0, 40000.0)
        self.spin_hp.setValue(400.0) # 400 км
        self.spin_hp.setSuffix(" км")
        orbit_layout.addRow("Высота перигея:", self.spin_hp)

        self.spin_ha = QDoubleSpinBox()
        self.spin_ha.setRange(100.0, 40000.0)
        self.spin_ha.setValue(400.0) # 400 км
        self.spin_ha.setSuffix(" км")
        orbit_layout.addRow("Высота апогея:", self.spin_ha)

        self.spin_i = QDoubleSpinBox()
        self.spin_i.setRange(0.0, 180.0)
        self.spin_i.setValue(51.6)
        self.spin_i.setSuffix("°")
        orbit_layout.addRow("Наклонение:", self.spin_i)

        orbit_group.setLayout(orbit_layout)
        panel_layout.addWidget(orbit_group)

        # Группа 2: Параметры интегрирования
        calc_group = QGroupBox("Интегрирование")
        calc_layout = QFormLayout()

        self.spin_orbits = QSpinBox()
        self.spin_orbits.setRange(1, 500)
        self.spin_orbits.setValue(20) # 20 витков по умолчанию
        calc_layout.addRow("Количество витков:", self.spin_orbits)

        self.spin_dt = QDoubleSpinBox()
        self.spin_dt.setRange(1.0, 60.0)
        self.spin_dt.setValue(10.0)
        self.spin_dt.setSuffix(" с")
        calc_layout.addRow("Шаг интегрирования:", self.spin_dt)

        calc_group.setLayout(calc_layout)
        panel_layout.addWidget(calc_group)

        # Кнопка запуска
        self.btn_build = QPushButton("Построить 3D-модель")
        self.btn_build.clicked.connect(self.recalculate)
        panel_layout.addWidget(self.btn_build)

        # Информационная метка
        self.lbl_info = QLabel("Готов к расчету")
        self.lbl_info.setWordWrap(True)
        panel_layout.addWidget(self.lbl_info)
        
        panel_layout.addStretch()

    def init_3d_scene(self):
        self.plotter.set_background("#07101d")
        self.plotter.add_light(pv.Light(position=(50000, 50000, 50000), 
                                        light_type='scene light', intensity=1.5))
        
        # Земля
        try:
            earth = examples.planets.load_planet(radius=self.Re / 1000.0, 
                                                 lat_resolution=72, lon_resolution=144)
            texture = examples.load_globe_texture()
            self.plotter.add_mesh(earth, texture=texture, smooth_shading=True)
        except Exception:
            earth = pv.Sphere(radius=self.Re / 1000.0, theta_resolution=72, phi_resolution=72)
            self.plotter.add_mesh(earth, color="#2b5b84", smooth_shading=True)
        
        self.plotter.camera_position = [(40000, 40000, 25000), (0, 0, 0), (0, 0, 1)]
        self.plotter.add_axes()

    def recalculate(self):
        # Очищаем сцену от старых орбит (оставляя Землю и свет)
        self.plotter.remove_actor("trajectory")
        for i in range(10): # Удаляем старые плоскости и витки (по именам)
            self.plotter.remove_actor(f"segment_{i}")
            self.plotter.remove_actor(f"plane_{i}")

        self.lbl_info.setText("Идет расчет...")
        QApplication.processEvents() # Обновляем интерфейс, чтобы не казалось, что завис

        # Считываем параметры
        hp = self.spin_hp.value() * 1000.0 # в метры
        ha = self.spin_ha.value() * 1000.0
        inc = np.radians(self.spin_i.value())
        
        num_orbits = self.spin_orbits.value()
        dt = self.spin_dt.value()

        # Вычисляем a и e из высот
        rp = self.Re + hp
        ra = self.Re + ha
        a = self.Re + (hp + ha) / 2.0
        e = (ra - rp) / (ra + rp)
        
        # Начальное состояние
        kep = Kepler.KeplerElements()
        kep.a = a
        kep.e = e
        kep.i = inc
        kep.RAAN = 0.0
        kep.w = 0.0
        kep.nu = 0.0
        
        state0 = Kepler.KeplerToRV(kep, self.mu)
        r0 = state0.r
        v0 = state0.v

        T = 2 * np.pi * np.sqrt(a**3 / self.mu)
        num_steps = int((num_orbits * T) / dt)

        # Интегрируем
        traj = Kepler.IntegrateJ2(state0, dt, num_orbits, self.mu, self.J2, self.Re)
        positions_km = np.array([[p[0]/1000.0, p[1]/1000.0, p[2]/1000.0] for p in traj.positions])

        # 1. Рисуем полную траекторию (полупрозрачную)
        full_traj = pv.lines_from_points(positions_km)
        self.plotter.add_mesh(full_traj, color="#61e5e9", line_width=2, opacity=0.3, name="trajectory")

        # 2. Рисуем выделенные витки и плоскости
        # Берем 4 витка: 1-й, и еще три равномерно распределенных
        step = max(1, num_orbits // 4)
        checkpoints = [0, step, 2*step, min(num_orbits-1, 3*step)]
        
        colors = ["#ffd16b", "#ff6b6b", "#c8e56b", "#a562ff"]
        steps_per_orbit = int(T / dt)

        for i, orbit_num in enumerate(checkpoints):
            idx = orbit_num * steps_per_orbit
            if idx >= len(positions_km): continue
            end_idx = min(idx + steps_per_orbit, len(positions_km))
            segment = positions_km[idx:end_idx]
            
            # Рисуем линию витка
            line = pv.lines_from_points(segment)
            self.plotter.add_mesh(line, color=colors[i], line_width=5, name=f"segment_{i}")
            
            # Нормаль к плоскости
            pos = positions_km[idx]
            vel = np.array(traj.velocities[idx]) / 1000.0
            normal = np.cross(pos, vel)
            normal /= np.linalg.norm(normal)
            
            # Рисуем диск
            disk = pv.Disc(center=np.array([0.0, 0.0, 0.0]), normal=normal, 
                           inner=0, outer=a/1000.0 * 1.5)
            self.plotter.add_mesh(disk, color=colors[i], opacity=0.1, name=f"plane_{i}")

        self.plotter.render()
        
        self.lbl_info.setText(
            f"Готово!\n"
            f"a = {a/1000:.1f} км, e = {e:.3f}\n"
            f"Период = {T/60:.1f} мин\n"
            f"Всего шагов: {num_steps}"
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = OrbitViewer()
    viewer.show()
    sys.exit(app.exec())