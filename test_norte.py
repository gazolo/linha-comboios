from unittest import TestCase
from contextlib import redirect_stdout
from io import StringIO
from datetime import datetime
import json
from atualizar import parse, gather, CP, DATA, LISBON

DAY = "2026-12-23"
NOW = datetime(2026,12,23,13,36,tzinfo=LISBON)
AP125 = dict(n="125",date=DAY,status="",nodes=[
    ["LISBOA-APOLÓNIA", True, "12:00"],["LISBOA-ORIENTE",True,"12:08"],
    ["COIMBRA-B",False,"13:46"],["AVEIRO",False,"14:15"],
    ["GAIA-DEVESAS",False,"14:54"],["PORTO-CAMPANHÃ",False,"14:59"]])


class TestNorte(TestCase):
    def test_schedule(self):
        for n,t in CP.items():
            nodes = [["Outra",False,"05:00"]]*t["offset"] + [[name,False,a] for name,a,d in t["times"]]
            nodes.extend([["Outra",False,"23:59"]]*(t["length"]-len(nodes)))
            row = parse(n,DAY,dict(n=n,date=DAY,status="Programado",nodes=nodes),NOW)
            self.assertFalse(row["reference"])
            self.assertEqual(row["stops"][0][0],t["times"][0][2])
            self.assertEqual(row["stops"][-1][0],t["times"][-1][1])
            self.assertEqual(row["k"],"p")

    def test_live_example(self):
        row = parse("125",DAY,AP125,NOW)
        self.assertEqual(row["k"],"c")
        self.assertFalse(row["reference"])
        self.assertEqual(row["stops"][1],["12:09","Lisboa Oriente",True])
        self.assertEqual(row["stops"][-1],["14:59","Porto Campanhã",False])

    def test_state(self):
        for status,k in [("Suprimido parcialmente","s"),("Realizado","r"),
                         ("Circula com atraso de 14 min.","d")]:
            row = parse("125",DAY,dict(AP125,status=status),NOW)
            self.assertEqual(row["k"],k)
            if k=="s":self.assertTrue(row["partial"])
            if k=="d":self.assertEqual(row["delay"],"14")
        self.assertEqual(parse("125",DAY,AP125,NOW.replace(hour=17))["k"],"u")
        with self.assertRaises(ValueError):
            parse("125","2026-12-24",AP125,NOW)

    def test_no_overwrite(self):
        previous = json.loads(DATA.read_text(encoding="utf-8"))
        with self.assertRaises(SystemExit):
            gather("2026-12-24",{},lambda n:None)
        rows = {r["n"]:r for r in previous["rows"]}
        self.assertGreaterEqual(len(rows),15)
        if len(rows)>15:
            n0 = next(iter(rows))
            with redirect_stdout(StringIO()):
                result = gather(previous["date"],previous,lambda n: None if n==n0 else rows.get(n))
            self.assertIn(rows[n0],result["rows"])
            self.assertEqual(result["failed"],[n0])
