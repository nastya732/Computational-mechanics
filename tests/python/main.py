import math
import numpy as np
import Kepler  # Твой скомпилированный Python-модуль

# Гравитационный параметр (км^3/с^2)
kMu = 398600.4418
kTol = 1e-13  # Точность, которую проверяли в C++

def make_state(r, v):
    """Вспомогательная функция для создания состояния (аналог MakeState в C++)"""
    # В зависимости от того, как работает твоя привязка, 
    # можно передавать списки/массивы напрямую:
    return Kepler.Cartesian(r=np.array(r, dtype=float), v=np.array(v, dtype=float))

def test_round_trip():
    """1. Тест на прямую и обратную конвертацию (аналог KeplerTests.RoundTrip)"""
    kep = Kepler.KeplerElements(
        a=7000.0, 
        e=0.01, 
        i=0.5, 
        RAAN=0.3, 
        w=0.4, 
        nu=0.5
    )
    
    s1 = Kepler.KeplerToRV(kep, kMu)
    kep_out = Kepler.RVToKepler(s1, kMu)
    s2 = Kepler.KeplerToRV(kep_out, kMu)
    
    # Считаем норму разности векторов (евклидово расстояние)
    dr = np.linalg.norm(np.array(s1.r) - np.array(s2.r))
    dv = np.linalg.norm(np.array(s1.v) - np.array(s2.v))
    
    # Используем абсолютный допуск 1e-9, как в твоем C++ тесте
    assert abs(dr) < 1e-9, f"r mismatch: {dr}"
    assert abs(dv) < 1e-9, f"v mismatch: {dv}"
    print("RoundTrip test passed.")

def test_energy_conservation():
    """2. Сохранение полной механической энергии (относительная проверка)"""
    # Начальное состояние как в C++ тесте
    s0 = make_state(
        r=[7000.0, 0.0, 0.0],
        v=[0.0, math.sqrt(kMu / 7000.0), 2.0]
    )
    
    # Считаем начальную энергию: E = v^2/2 - mu/r
    E0 = 0.5 * np.dot(s0.v, s0.v) - kMu / np.linalg.norm(s0.r)
    
    dt = 3600.0  # 1 час в секундах
    for i in range(1, 11): # От 1 до 10
        t = dt * i
        s = Kepler.OrbitalPrediction(s0, 0.0, t, kMu)
        
        # Текущая энергия
        E = 0.5 * np.dot(s.v, s.v) - kMu / np.linalg.norm(s.r)
        
        # Относительное изменение энергии
        dE_rel = abs(E - E0) / abs(E0)
        
        assert dE_rel < kTol, f"Energy drift {dE_rel:.2e} > {kTol} at t={t}"
    print("Energy Conservation test passed.")

def test_angular_momentum_conservation():
    """3. Сохранение вектора момента импульса (относительная проверка)"""
    s0 = make_state(
        r=[7000.0, 0.0, 0.0],
        v=[0.0, math.sqrt(kMu / 7000.0), 2.0]
    )
    
    # h = r x v
    h0 = np.cross(s0.r, s0.v)
    h0_norm = np.linalg.norm(h0)
    
    dt = 3600.0
    for i in range(1, 11):
        t = dt * i
        s = Kepler.OrbitalPrediction(s0, 0.0, t, kMu)
        
        h = np.cross(s.r, s.v)
        
        # Относительное изменение вектора момента
        dh_rel = np.linalg.norm(h - h0) / h0_norm
        
        assert dh_rel < kTol, f"Angular momentum drift {dh_rel:.2e} > {kTol} at t={t}"
    print("Angular Momentum Conservation test passed.")

if __name__ == "__main__":
    # Запускаем все тесты по очереди
    test_round_trip()
    test_energy_conservation()
    test_angular_momentum_conservation()
    
    print("\nВсе Python-тесты успешно пройдены! ✅")
