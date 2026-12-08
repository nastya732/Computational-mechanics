import sys
import numpy as np
import pyvista as pv
from pyvista import examples
from pyvistaqt import QtInteractor

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QSlider, QLabel, 
                             QDoubleSpinBox, QFormLayout, QGroupBox)
from PyQt6.QtCore import Qt, QTimer

import Kepler 


class OrbitApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Orbit 3D Visualizer (J2)")
        self.resize(1200, 800)
        
        # Параметры по умолчанию
        self.mu = 3.986004418e14
        self.Re = 6378137.0
        self.J2 = 1.08263e-3
        
        # Данные орбиты
        self.traj = None
        self.positions_km = None
        self.T = None
        
        # Текущее время и скорость
        self.current_time = 0.0
        self.time_speed = 10.0 # 1 секунда реального времени = 10 секунд симуляции
        self.is_playing = True

        # Инициализация интерфейса и сцены
        self.init_ui()
        self.init_3d_scene()
        
        # Таймер для анимации
        self.timer = QTimer()
        self.timer.timeout.connect(self.animate)
        self.timer.start(30) # 30 мс ~ 30 FPS

        # Сразу рассчитаем начальную орбиту
        self.recalculate_orbit()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QHBoxLayout(main_widget)

        # --- 3D Сцена ---
        self.plotter = QtInteractor(self)
        layout.addWidget(self.plotter.interactor, stretch=3)

        # --- Панель управления (сбоку) ---
        panel = QWidget()
        panel_layout = QVBoxLayout(panel)
        layout.addWidget(panel, stretch=1)

        # Форма ввода параметров
        form_group = QGroupBox("Параметры орбиты")
        form_layout = QFormLayout()
        
        self.spin_a = QDoubleSpinBox()
        self.spin_a.setRange(6600, 50000) # от 6600 до 50000 км
        self.spin_a.setValue(6778.0)
        self.spin_a.setSuffix(" км")
        form_layout.addRow("Большая полуось (a):", self.spin_a)

        self.spin_e = QDoubleSpinBox()
        self.spin_e.setRange(0.0, 0.9)
        self.spin_e.setSingleStep(0.01)
        self.spin_e.setValue(0.0)
        form_layout.addRow("Эксцентриситет (e):", self.spin_e)

        self.spin_i = QDoubleSpinBox()
        self.spin_i.setRange(0.0, 180.0)
        self.spin_i.setValue(51.6)
        self.spin_i.setSuffix("°")
        form_layout.addRow("Наклонение (i):", self.spin_i)

        form_group.setLayout(form_layout)
        panel_layout.addWidget(form_group)

        # Кнопка обновления
        self.btn_update = QPushButton("Перестроить орбиту")
        self.btn_update.clicked.connect(self.recalculate_orbit)
        panel_layout.addWidget(self.btn_update)

        # Слайдер скорости
        panel_layout.addWidget(QLabel("Скорость времени:"))
        self.slider_speed = QSlider(Qt.Orientation.Horizontal)
        self.slider_speed.setRange(1, 100) # от 1x до 100x
        self.slider_speed.setValue(10)
        self.slider_speed.valueChanged.connect(self.change_speed)
        panel_layout.addWidget(self.slider_speed)
        
        self.lbl_time = QLabel("Время: 0.0 ч")
        panel_layout.addWidget(self.lbl_time)
        
        panel_layout.addStretch()

    def init_3d_scene(self):
        self.plotter.set_background("#07101d")
        # Добавляем свет, чтобы Земля не была плоской
        self.plotter.add_light(pv.Light(position=(50000, 50000, 50000), 
                                        light_type='scene light', intensity=1.5))
        
        # Загружаем текстурированную Землю
        try:
            earth = examples.planets.load_planet(radius=self.Re / 1000.0, 
                                                 lat_resolution=72, lon_resolution=144)
            texture = examples.load_globe_texture()
            self.plotter.add_mesh(earth, texture=texture, smooth_shading=True)
        except Exception:
            # Если нет интернета для текстуры, рисуем просто сферу
            earth = pv.Sphere(radius=self.Re / 1000.0, theta_resolution=72, phi_resolution=72)
            self.plotter.add_mesh(earth, color="#2b5b84", smooth_shading=True)
        
        self.plotter.camera_position = [(30000, 30000, 20000), (0, 0, 0), (0, 0, 1)]
        self.plotter.add_axes()

    def recalculate_orbit(self):
        a = self.spin_a.value() * 1000.0
        e = self.spin_e.value()
        inc = np.radians(self.spin_i.value())
        
        # Переводим Кеплера в (r, v)
        kep = Kepler.KeplerElements()
        kep.a = a
        kep.e = e
        kep.i = inc
        kep.RAAN = 0.0
        kep.w = 0.0
        kep.nu = 0.0 # Стартуем из перигея
        
        state0 = Kepler.KeplerToRV(kep, self.mu)
        r0 = state0.r
        v0 = state0.v
        
        self.T = 2 * np.pi * np.sqrt(a**3 / self.mu)
        # Считаем 1 виток (для анимации)
        num_orbits = 1
        
        self.traj = Kepler.IntegrateJ2(state0, 10.0, num_orbits, self.mu, self.J2, self.Re)
        self.positions_km = np.array([[p[0]/1000.0, p[1]/1000.0, p[2]/1000.0] for p in self.traj.positions])
        
        self.plotter.remove_actor("trajectory")
        self.plotter.remove_actor("satellite")
        
        # Рисуем траекторию
        line = pv.lines_from_points(self.positions_km)
        self.plotter.add_mesh(line, color="#61e5e9", line_width=2, name="trajectory")
        
        # Рисуем спутник (сферу)
        sat = pv.Sphere(radius=100.0, center=self.positions_km[0])
        self.plotter.add_mesh(sat, color="#ffd16b", name="satellite")
        
        self.current_time = 0.0

    def animate(self):
        if not self.is_playing or self.positions_km is None:
            return
        
        # Сдвигаем время
        self.current_time += 0.03 * self.time_speed # 30 мс
        self.current_time = self.current_time % self.T # Зацикливаем
        
        # Находим ближайший индекс
        idx = int((self.current_time / self.T) * (len(self.positions_km) - 1))
        
        # Двигаем спутник
        pos = self.positions_km[idx]
        self.plotter.remove_actor("satellite")
        sat = pv.Sphere(radius=100.0, center=pos)
        self.plotter.add_mesh(sat, color="#ffd16b", name="satellite")
        
        self.lbl_time.setText(f"Время: {self.current_time / 3600:.2f} ч")
        self.plotter.render()

    def change_speed(self, val):
        self.time_speed = val


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = OrbitApp()
    window.show()
    sys.exit(app.exec())