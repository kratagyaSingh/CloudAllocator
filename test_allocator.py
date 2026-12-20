import unittest
from allocator import demo, evaluate, pack, load


class Checks(unittest.TestCase):
    def test_accounting(self):
        data, limits = demo()
        rows = list(evaluate(data, limits))
        self.assertEqual(rows, list(evaluate(*demo())))
        for _, allocated, unmet, waste, misses in rows[:3]:
            self.assertAlmostEqual(allocated+unmet-waste, sum(sum(v[306:]) for v in data)/12)
            self.assertGreaterEqual(misses, 0)

    def test_joint_peaks(self):
        self.assertEqual(pack([[4,0],[0,4]], [4,4], 4, True), [[0,1]])
        self.assertEqual(len(pack([[4,0],[4,0]], [4,4], 4, True)), 2)

    def test_capacity(self):
        with self.assertRaises(ValueError):
            pack([[8]], [8], 4, True)

    def test_missing(self):
        with self.assertRaises(ValueError):
            load("missing-traces", 2)

    def test_idle(self):
        rows = list(evaluate([[0]*100], [4]))
        self.assertEqual(rows[-1][2], 0)
        self.assertAlmostEqual(rows[-2][2], .15)
