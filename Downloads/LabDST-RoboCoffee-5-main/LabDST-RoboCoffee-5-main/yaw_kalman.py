import math


PI = math.pi
TWO_PI = 2.0 * PI


def _is_finite(value):
    return (
        isinstance(value, (int, float)) and
        not math.isnan(value) and
        not math.isinf(value)
    )


def wrap_angle(angle):
    wrapped = (angle + PI) % TWO_PI - PI
    return PI if wrapped <= -PI else wrapped


def sample_variance(values):
    if len(values) < 2:
        raise ValueError("Se requieren al menos dos muestras para la varianza.")
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values) / (len(values) - 1)


def circular_mean_and_variance(angles):
    if len(angles) < 2:
        raise ValueError("Se requieren al menos dos rumbos magnéticos.")

    sine_sum = sum(math.sin(angle) for angle in angles)
    cosine_sum = sum(math.cos(angle) for angle in angles)
    if abs(sine_sum) + abs(cosine_sum) < 1e-12:
        raise ValueError("Los rumbos no definen una media circular estable.")

    mean = math.atan2(sine_sum, cosine_sum)
    residuals = [wrap_angle(angle - mean) for angle in angles]
    return mean, sample_variance(residuals)


def estimate_calibration(gyro_rates_rad_per_sec, magnetic_headings_rad,
                         sample_intervals_seconds):
    if len(gyro_rates_rad_per_sec) < 2:
        raise ValueError("Se requieren al menos dos muestras del giroscopio.")
    if len(sample_intervals_seconds) != len(gyro_rates_rad_per_sec) - 1:
        raise ValueError("Los intervalos no corresponden a las muestras.")
    if not all(
        _is_finite(interval) and interval > 0
        for interval in sample_intervals_seconds
    ):
        raise ValueError("Los intervalos de calibracion deben ser positivos.")

    bias = sum(gyro_rates_rad_per_sec) / len(gyro_rates_rad_per_sec)
    gyro_variance = sample_variance(gyro_rates_rad_per_sec)
    mean_interval = (
        sum(sample_intervals_seconds) / len(sample_intervals_seconds)
    )
    calibration = {
        "gyro_bias_rad_per_sec": bias,
        "gyro_bias_dps": math.degrees(bias),
        "gyro_noise_variance": gyro_variance * mean_interval,
        "initial_bias_variance": gyro_variance / len(gyro_rates_rad_per_sec),
        "magnetometer_yaw_rad": None,
        "magnetometer_variance": None,
    }

    if magnetic_headings_rad is not None:
        if len(magnetic_headings_rad) < 2:
            raise ValueError("Se requieren dos rumbos magnéticos nuevos.")
        _, magnetic_variance = circular_mean_and_variance(
            magnetic_headings_rad
        )
        if gyro_variance <= 0 or magnetic_variance <= 0:
            raise ValueError(
                "La calibración produjo una varianza nula."
            )
        calibration["magnetometer_yaw_rad"] = magnetic_headings_rad[0]
        calibration["magnetometer_variance"] = magnetic_variance

    return calibration


class YawKalmanFilter:
    def __init__(
        self,
        gyro_noise_variance,
        bias_random_walk_variance,
        magnetometer_variance,
        initial_yaw_variance,
        initial_bias_variance,
        initial_yaw_rad,
        initial_bias_rad_per_sec,
        innovation_gate=9.0,
    ):
        values = (
            gyro_noise_variance,
            bias_random_walk_variance,
            magnetometer_variance,
            initial_yaw_variance,
            initial_bias_variance,
            initial_yaw_rad,
            initial_bias_rad_per_sec,
            innovation_gate,
        )
        if not all(_is_finite(value) for value in values):
            raise ValueError("Los parámetros del filtro deben ser finitos.")
        if (
            gyro_noise_variance < 0 or
            bias_random_walk_variance < 0 or
            magnetometer_variance <= 0 or
            initial_yaw_variance <= 0 or
            initial_bias_variance <= 0 or
            innovation_gate <= 0
        ):
            raise ValueError("Las varianzas y la compuerta deben ser válidas.")

        self.gyro_noise_variance = gyro_noise_variance
        self.bias_random_walk_variance = bias_random_walk_variance
        self.magnetometer_variance = magnetometer_variance
        self.innovation_gate = innovation_gate
        self.yaw_rad = wrap_angle(initial_yaw_rad)
        self.bias_rad_per_sec = initial_bias_rad_per_sec
        self.p00 = initial_yaw_variance
        self.p01 = 0.0
        self.p10 = 0.0
        self.p11 = initial_bias_variance

    def update(self, gyro_rate_rad_per_sec, magnetometer_yaw_rad, delta_seconds):
        if not _is_finite(gyro_rate_rad_per_sec):
            raise ValueError("La velocidad del giroscopio debe ser finita.")
        if not _is_finite(delta_seconds) or delta_seconds <= 0:
            raise ValueError("El intervalo debe ser finito y mayor que cero.")
        if (
            magnetometer_yaw_rad is not None and
            not _is_finite(magnetometer_yaw_rad)
        ):
            raise ValueError("El rumbo magnético debe ser finito o None.")

        self.yaw_rad = wrap_angle(
            self.yaw_rad +
            (gyro_rate_rad_per_sec - self.bias_rad_per_sec) * delta_seconds
        )

        dt = delta_seconds
        q00 = (
            self.gyro_noise_variance * dt +
            self.bias_random_walk_variance * dt ** 3 / 3.0
        )
        q01 = -self.bias_random_walk_variance * dt ** 2 / 2.0
        q11 = self.bias_random_walk_variance * dt
        prior_p00 = self.p00 - dt * (self.p01 + self.p10) + dt ** 2 * self.p11 + q00
        prior_p01 = self.p01 - dt * self.p11 + q01
        prior_p10 = self.p10 - dt * self.p11 + q01
        prior_p11 = self.p11 + q11
        self.p00 = prior_p00
        self.p01 = prior_p01
        self.p10 = prior_p10
        self.p11 = prior_p11

        innovation = None
        innovation_variance = None
        accepted = False
        if magnetometer_yaw_rad is not None:
            innovation = wrap_angle(magnetometer_yaw_rad - self.yaw_rad)
            innovation_variance = self.p00 + self.magnetometer_variance
            if innovation ** 2 / innovation_variance < self.innovation_gate:
                gain_yaw = self.p00 / innovation_variance
                gain_bias = self.p10 / innovation_variance
                previous_p00 = self.p00
                previous_p01 = self.p01
                self.yaw_rad = wrap_angle(self.yaw_rad + gain_yaw * innovation)
                self.bias_rad_per_sec += gain_bias * innovation
                self.p00 = (1.0 - gain_yaw) * previous_p00
                self.p01 = (1.0 - gain_yaw) * previous_p01
                self.p10 -= gain_bias * previous_p00
                self.p11 -= gain_bias * previous_p01
                accepted = True

        return {
            "yaw_rad": self.yaw_rad,
            "bias_rad_per_sec": self.bias_rad_per_sec,
            "innovation_rad": innovation,
            "innovation_variance": innovation_variance,
            "measurement_accepted": accepted,
        }
