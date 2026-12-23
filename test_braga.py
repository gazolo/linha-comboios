import unittest
from datetime import datetime
import atualizar as a


class BragaTest(unittest.TestCase):
    def test_percursos(self):
        day = "2026-12-23"
        now = datetime.fromisoformat(day+"T16:00:00")
        for n, hours in a.BRAGA.items():
            ref = a.CP[n]
            south = bool(ref["offset"])
            names = ["Braga","Nine","Famalicão"]
            extra = [[x,False,y] for x,y in zip(names if south else names[::-1],hours)]
            core = [[x,False,y] for x,y,_ in ref["times"]]
            raw = dict(n=n,date=day,status="Programado",nodes=extra+core if south else core+extra)
            row = a.parse(n,day,raw,now)
            self.assertFalse(row["longer"])
            self.assertEqual(row["stops"][0][0],ref["totalStart"])
            self.assertEqual(row["stops"][-1][0],ref["totalEnd"])
            self.assertEqual(row["stops"][0 if south else -1][1],"Braga")
            self.assertEqual(len(row["stops"]),ref["length"])
            self.assertEqual(a.parse(n,day,dict(raw,status="Suprimido",nodes=[]),now)["stops"],row["stops"])
            raw["nodes"][0][1] = True
            self.assertTrue(a.parse(n,day,raw,now)["stops"][0][2])
            raw["nodes"][0][2] = (datetime.strptime(raw["nodes"][0][2], "%H:%M") - a.timedelta(minutes=1)).strftime("%H:%M")
            self.assertTrue(a.parse(n,day,raw,now)["reference"])
