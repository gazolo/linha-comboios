from datetime import datetime
import unittest
import atualizar as a


class TestValenca(unittest.TestCase):
    def read(self, n, nodes, status="Programado"):
        day = "2026-12-26"
        return a.parse(n, day, dict(n=n, date=day, nodes=nodes, status=status),
                       datetime.fromisoformat(day+"T07:25:00"))

    def test_ic730(self):
        names = ["Valença", "V.N. Cerveira", "Caminha", "Âncora Praia", "Viana do Castelo",
                 "Barroselas", "Barcelos", "Nine", "Famalicão", "Trofa"]
        times = "06:52 07:00 07:08 07:14 07:23 07:36 07:50 08:00 08:06 08:13".split()
        nodes = [[s, i == 4, t] for i,(s,t) in enumerate(zip(names, times))]
        nodes += [[s, False, t] for s,t,_ in a.CP["730"]["times"]]
        row = self.read("730", nodes, "Em circulação com atraso de 5 min")
        self.assertFalse(row["reference"] or row["longer"])
        self.assertEqual(row["delay"], "5")
        self.assertEqual(len(row["stops"]), 23)
        self.assertEqual(row["stops"][4], ["07:24","Viana do Castelo",True])
        self.assertEqual(row["stops"][10], ["08:36","Porto Campanhã",False])
        self.assertEqual(row["stops"][-1][:2], ["12:00","Lisboa Santa Apolónia"])
        self.assertEqual(self.read("730", [], "Suprimido")["stops"][0], ["06:52","Valença",False])
        nodes[0][2] = "06:55"
        changed = self.read("730", nodes)
        self.assertTrue(changed["reference"])
        self.assertEqual(changed["stops"][0][0], "06:55")

    def test_ir(self):
        for n in ("830","850","852","854","856"):
            nodes = [[s, False, t] for s,t,_ in a.IR[n]]
            nodes[1][1] = True
            row = self.read(n, nodes, "Circula")
            self.assertEqual(row["stops"][0][1], "Valença")
            self.assertTrue(row["stops"][1][2])
            self.assertFalse(row["stops"][2][2])
            self.assertFalse(row["longer"] or row["reference"])
            self.assertFalse(self.read(n, [], "Suprimido")["longer"])
