# RoboCoffee-Intel Edison, ESP32, Raspberry pi pico
Equipo de laboratorio de desarrollo de soluciones tecnológicas:
  Luz Andrea Salgado Vidal
  Emilio Cardona Estrada
  José Sebastián González Ortega
  Adolfo de Jesús Garay López 


Librería Python para hablar directo con el robot OAK9 por TCP (sin pasar
por `server/`). Pensada para experimentar con control, sensores y
perfiles de movimiento desde una terminal, un script o un notebook.

```python
from oak9 import Robot

robot = Robot("192.168.100.9")
robot.motor.pwm(left=100, right=100)
robot.motor.stop()
robot.battery.read()
robot.plot("battery.read", ["voltage"], duration=3)
robot.close()
```

## Instalación

Requiere Python 3.8+.

```bash
pip install -e .
```

Esto instala la librería en modo editable (los cambios en `oak9/` se
reflejan sin reinstalar) y trae su única dependencia externa,
`matplotlib`.

Si además vas a hacer análisis, notebooks o visión sobre los datos
del robot (contexto del curso LabDST-RoboCoffe), instala el resto del
stack recomendado:

```bash
pip install -r requirements.txt
```

### Configuración Wi-Fi de la Raspberry Pi Pico W

`rasphost.py` y `pico_w_mpu9250.py` importan las credenciales desde
`wifi_config.py`. Crea ese archivo local copiando `wifi_config.py.example`
y reemplaza los valores de ejemplo por los de tu red:

```bash
cp wifi_config.py.example wifi_config.py
```

`wifi_config.py` está excluido de Git; no compartas ni publiques ese archivo.
Si una contraseña real estuvo en una versión pública, cámbiala en el punto
de acceso además de retirarla del código.

### Estimación de rumbo en la Pico W

La Pico usa el filtro lineal de Kalman de dos estados definido en
[`yaw_kalman.py`](yaw_kalman.py) cuando el magnetómetro está disponible.
Al inicio estima el ruido del giroscopio y del rumbo magnético con lecturas
estacionarias; `σb²` se fija provisionalmente en cero (sesgo constante).
Deja el robot quieto durante ese muestreo. Estos parámetros son provisionales
y no deben presentarse como la calibración de los ensayos del artículo; en
particular, `R` debe volver a medirse con los motores encendidos y `σb²`
requiere una medición de Allan o ajuste documentado. Copia tanto
`pico_w_mpu9250.py` como `yaw_kalman.py` al sistema de archivos de la Pico W.

### Requisitos adicionales para graficar

`pip install -e .` trae matplotlib, pero matplotlib necesita un
**backend gráfico** para que `robot.plot()` y `robot.live_plot()`
abran una ventana. Si no hay uno disponible, `plt.show()` no hace
nada (o truena) aunque la instalación haya sido "exitosa".

- **Windows/macOS**: normalmente funciona sin pasos extra si Python
  se instaló desde [python.org](https://python.org) (trae Tk incluido).
- **Linux (Debian/Ubuntu)**: instala Tk aparte:
  ```bash
  sudo apt install python3-tk
  ```
- **Jupyter/Colab**: `plot()` (estático) funciona con el backend
  inline por defecto, pero `live_plot()` (`plt.ion()` + `plt.pause()`)
  no se actualiza bien dentro de una celda — mejor correrlo como
  script (`python examples/...`), o instalar `ipympl` y activar
  `%matplotlib widget` antes de llamarlo.
- **WSL / servidores sin entorno gráfico**: no hay display, así que
  ninguna ventana va a abrir. Necesitas un X server (p. ej. VcXsrv en
  Windows) o usar `robot.sample(...)` para obtener los datos crudos
  en vez de graficarlos.

## Uso básico

### Host web para Intel Edison

La carpeta [`edison-host/`](edison-host/) contiene una interfaz web Node.js
para ejecutar el host en un Intel Edison, mostrar telemetría y administrar
entregas con el ESP32. Incluye las instrucciones de instalación y la API
HTTP para conectar la Raspberry Pi Pico W.

`Robot(host, port=8080, timeout=5.0)` abre una conexión TCP al robot y
expone un subsistema por sensor/actuador:

| Atributo | Módulo | Atributo | Módulo |
|---|---|---|---|
| `motor` | `motor.py` | `line` | `line.py` |
| `battery` | `battery.py` | `imu` | `imu.py` |
| `encoder` | `encoder.py` | `wheel_velocity` | `wheel_velocity.py` |
| `indicators` | `indicators.py` | `geometry` | `geometry.py` |
| `identity` | `identity.py` | `pose` | `pose.py` |
| `wifi` | `network.py` | `servo` | `servo.py` |
| `wheel_position` | `wheel_position.py` | `orientation` | `orientation.py` |
| `ultrasonic` | `ultrasonic.py` | `position` | `position.py` |
| `go2point` | `go2point.py` | | |

También puede usarse como context manager (`with Robot(...) as robot:`),
que cierra la conexión al salir.

Para cualquier comando del router que no tenga método dedicado, existe
el escape hatch genérico:

```python
robot.send("motor.pwm", left=100, right=-100)
```

### Graficar lecturas

```python
robot.sample("battery.read", duration=2.0, interval=0.05)   # lista de dicts
robot.plot("battery.read", ["voltage"], duration=3)         # gráfica al final
robot.live_plot("encoder.read", ["ticks"], window=10.0)     # gráfica en vivo
```

`command` puede ser un string ("battery.read") o un callable, p. ej.
`lambda: robot.encoder.read()`.

## Ejemplos

La carpeta [`examples/`](examples/) tiene un archivo por subsistema
(`motor_example.py`, `battery_example.py`, etc.), cada uno ejecutable
directo:

```bash
python examples/motor_example.py
```

[`new-examples/`](new-examples/) tiene ejemplos mas elaborados que
combinan varios subsistemas para tareas concretas (perfil de
velocidad, rutas, reaccionar a un sensor, guardar datos a CSV):

```bash
python new-examples/velocity_profile_example.py
```

## Estructura

```
oak9lib/
├── oak9/            # la librería
├── examples/        # un ejemplo por subsistema
├── new-examples/    # ejemplos combinados, mas cercanos a un caso de uso real
├── pyproject.toml
└── requirements.txt
```

## Licencia

[MIT](LICENSE)
