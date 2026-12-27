import unittest
from datetime import datetime
import atualizar as a


class TestInterRegional(unittest.TestCase):
    def read(self, n, status="Programado", nodes=None):
        day = "2026-12-23"
        if nodes is None:
            nodes = [[s, False, t] for s,t,_ in a.IR[n]]
        return a.parse(n, day, dict(n=n, date=day, nodes=nodes, status=status),
                       datetime.fromisoformat(day+"T14:00:00"))

    def test_calendar_candidates(self):
        self.assertEqual(set(a.IR),set("820 821 830 831 850 852 854 856 930 931 932 933".split()))
        self.assertTrue(set(a.IR).issubset(a.NUMBERS))
        for n, times in a.IR.items():
            row = self.read(n)
            self.assertEqual(row["k"], "p")
            self.assertFalse(row["reference"])
            self.assertEqual(row["stops"][0][0],times[0][2])
            self.assertEqual(row["stops"][-1][0],times[-1][1])
            suppressed = self.read(n, "Suprimido", [])
            self.assertEqual(suppressed["k"], "s")
            self.assertEqual(suppressed["stops"], row["stops"])

    def test_transfer_is_not_a_direct_stop(self):
        for n in ("830","831"):
            core = [[s, False, t] for s,t,_ in a.IR[n]]
            core[0][1] = True
            nodes = [["Outra",True,"06:00"]] + core + [["Outra",False,"23:00"]]
            r = self.read(n,"Circula com atraso de 7 min.",nodes)
            self.assertTrue(r["longer"])
            self.assertEqual(r["delay"], "7")
            self.assertTrue(r["stops"][0][2])
            self.assertFalse(r["stops"][1][2])
            self.assertIn("Nine", [s for _,s,_ in r["stops"]])
            self.assertNotIn("Braga", [s for _,s,_ in r["stops"]])
        self.assertEqual(self.read("831")["stops"][-1][:2],["09:33","Nine"])
        self.assertIn(["19:39","Nine",False],self.read("830")["stops"])
        self.assertEqual(self.read("830")["stops"][0][:2],["18:19","Valença"])
        self.assertEqual(self.read("830")["stops"][-1][:2],["22:35","Figueira da Foz"])

    def test_ip_divergence(self):
        nodes = [[s,False,t] for s,t,_ in a.IR["821"]]
        nodes[0][2] = "14:17"
        r = self.read("821",nodes=nodes)
        self.assertTrue(r["reference"])
        self.assertEqual(r["stops"][0][0], "14:17")
        with self.assertRaises(ValueError):
            self.read("821",nodes=nodes[::-1])
