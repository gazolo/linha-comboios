import unittest
from datetime import datetime
import atualizar as a


class GuimaraesTest(unittest.TestCase):
    def setUp(self):
        self.nodes = [[s, False, t] for s,t in zip(
            ["Guimarães", "Vizela", "Santo Tirso", "Trofa"],
            ["16:40", "16:48", "17:05", "17:15"])]
        self.nodes += [[s, False, t] for s,t,_ in a.CP["620"]["times"]]

    def read(self, status="Programado"):
        raw = dict(n="620", date="2026-12-26", nodes=self.nodes, status=status)
        return a.parse("620", raw["date"], raw, datetime(2026,12,26,16,55))

    def test_departures(self):
        self.nodes[1][1] = True
        row = self.read("Em circulação com atraso de 7 min")
        self.assertEqual(row["delay"], "7")
        self.assertFalse(row["longer"] or row["reference"])
        self.assertEqual(len(row["stops"]), 17)
        self.assertEqual(row["stops"][:5], [
            ["16:40", "Guimarães", True], ["16:49", "Vizela", True],
            ["17:06", "Santo Tirso", False], ["17:16", "Trofa", False],
            ["17:36", "Porto Campanhã", False]])
        self.assertEqual(row["stops"][-1][:2], ["21:00", "Lisboa Santa Apolónia"])

    def test_changed_schedule(self):
        self.nodes[0][2] = "16:45"
        row = self.read()
        self.assertTrue(row["reference"])
        self.assertEqual(row["stops"][0][:2], ["16:45", "Guimarães"])

    def test_cancelled(self):
        self.nodes = []
        row = self.read("Suprimido")
        self.assertEqual(row["k"], "s")
        self.assertFalse(row["longer"])
        self.assertEqual(row["stops"][0], ["16:40", "Guimarães", False])

    def test_short_route(self):
        self.nodes = self.nodes[4:]
        self.assertEqual(self.read()["stops"][0][1], "Porto Campanhã")
