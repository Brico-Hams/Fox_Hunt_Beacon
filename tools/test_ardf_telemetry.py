import unittest
from math import isclose

from ardf_telemetry import Observation, parse_frame, triangulate


class TelemetryTests(unittest.TestCase):
    def test_sarcnet_protocol_and_corruption(self):
        frame = "VK3YSP,28/06/17,07:47:22,-3754.44899,14505.53473,73.7,56,19*5B4C"
        observation = parse_frame(frame)
        self.assertTrue(isclose(observation.latitude, -37.90748316666667))
        self.assertTrue(isclose(observation.longitude, 145.0922455))
        self.assertEqual(observation.azimuth, 56)
        with self.assertRaises(ValueError):
            parse_frame(frame.replace("73.7", "73.8"))

    def test_three_bearings_and_reverse_bearing(self):
        def reading(lat, lon, az):
            return Observation("TEST", "28/06/17", "07:47:22", lat, lon, 0, az, 0)

        bearings = [reading(-0.01, 0, 0), reading(0, -0.01, 90), reading(0, 0.01, 270)]
        result = triangulate(bearings)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result[0], 0, places=7)
        self.assertAlmostEqual(result[1], 0, places=7)
        bearings[0] = reading(-0.01, 0, 180)
        self.assertIsNone(triangulate(bearings))
        self.assertIsNone(triangulate([bearings[1]] * 3))


if __name__ == "__main__":
    unittest.main()
