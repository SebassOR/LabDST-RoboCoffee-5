import math
import unittest

from yaw_kalman import (
    YawKalmanFilter,
    circular_mean_and_variance,
    estimate_calibration,
    wrap_angle,
)


class YawKalmanTests(unittest.TestCase):
    def make_filter(self, **overrides):
        parameters = {
            "gyro_noise_variance": 0.001,
            "bias_random_walk_variance": 0.0,
            "magnetometer_variance": 0.001,
            "initial_yaw_variance": 0.01,
            "initial_bias_variance": 0.01,
            "initial_yaw_rad": 0.0,
            "initial_bias_rad_per_sec": 0.0,
        }
        parameters.update(overrides)
        return YawKalmanFilter(**parameters)

    def test_wraps_angle_and_innovation_across_pi(self):
        near_pi = math.pi - 0.01
        filter_state = self.make_filter(initial_yaw_rad=near_pi)

        estimate = filter_state.update(0.0, -math.pi + 0.01, 0.1)

        self.assertTrue(estimate["measurement_accepted"])
        self.assertGreater(estimate["innovation_rad"], 0.0)
        self.assertLess(abs(abs(estimate["yaw_rad"]) - math.pi), 0.05)
        self.assertEqual(wrap_angle(-math.pi), math.pi)

    def test_rejects_magnetic_outlier(self):
        filter_state = self.make_filter(
            magnetometer_variance=0.0001,
            initial_yaw_variance=0.0001,
        )

        estimate = filter_state.update(0.0, math.pi, 0.1)

        self.assertFalse(estimate["measurement_accepted"])
        self.assertLess(abs(estimate["yaw_rad"]), 0.01)

    def test_predicts_heading_and_updates_bias(self):
        filter_state = self.make_filter(
            initial_bias_rad_per_sec=0.1,
            initial_bias_variance=0.1,
            magnetometer_variance=0.0001,
        )
        predicted = filter_state.update(0.5, None, 0.2)
        self.assertAlmostEqual(predicted["yaw_rad"], 0.08)

        corrected = filter_state.update(0.5, 0.0, 0.2)
        self.assertTrue(corrected["measurement_accepted"])
        self.assertGreater(corrected["bias_rad_per_sec"], 0.1)

    def test_circular_calibration_handles_heading_wrap(self):
        mean, variance = circular_mean_and_variance(
            [math.pi - 0.02, -math.pi + 0.02]
        )

        self.assertAlmostEqual(abs(mean), math.pi)
        self.assertGreater(variance, 0.0)

    def test_estimates_provisional_noise_from_stationary_samples(self):
        calibration = estimate_calibration(
            [0.09, 0.10, 0.11],
            [math.pi - 0.02, -math.pi + 0.02],
            [0.1, 0.1],
        )

        self.assertAlmostEqual(calibration["gyro_bias_rad_per_sec"], 0.1)
        self.assertGreater(calibration["gyro_noise_variance"], 0.0)
        self.assertAlmostEqual(calibration["magnetometer_yaw_rad"], math.pi - 0.02)
        self.assertGreater(calibration["magnetometer_variance"], 0.0)

    def test_rejects_missing_noise_parameters(self):
        with self.assertRaises(TypeError):
            YawKalmanFilter()


if __name__ == "__main__":
    unittest.main()
