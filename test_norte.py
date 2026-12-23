from unittest import TestCase
from contextlib import redirect_stdout
from io import StringIO
from datetime import datetime
import json
from atualizar import parse, gather, service_day, CP, DATA, LISBON

DAY = "2026-12-23"
NOW = datetime(2026,12,23,13,36,tzinfo=LISBON)
AP125 = dict(n="125",date=DAY,status="",nodes=[
    ["LISBOA-APOLÓNIA", True, "12:00"],["LISBOA-ORIENTE",True,"12:08"],
    ["COIMBRA-B",False,"13:46"],["AVEIRO",False,"14:15"],
    ["GAIA-DEVESAS",False,"14:54"],["PORTO-CAMPANHÃ",False,"14:59"]])


class TestNorte(TestCase):
    def test_daily_cutover(self):
        for day in ("2026-12-24", "2026-06-07", "2026-03-29", "2026-10-25"):
            t = datetime.fromisoformat(day).replace(tzinfo=LISBON)
            self.assertLess(service_day(t.replace(hour=4,minute=59)),day)
            self.assertEqual(service_day(t.replace(hour=5)),day)
            self.assertEqual(service_day(t.replace(hour=23,minute=59)),day)
        self.assertEqual(service_day(datetime(2027,1,1,2,0,tzinfo=LISBON)), "2026-12-31")

    def test_overnight(self):
        journey = CP["529"]
        nodes = [[s[0], idx < 2, s[1]] for idx,s in enumerate(journey["times"])]
        raw = dict(n="529", date=DAY, status="", nodes=nodes)
        midnight = datetime(2026,12,24,0,10,tzinfo=LISBON)
        row = parse("529", DAY, raw, midnight)
        self.assertEqual((row["k"],row["checked"],row["at"]), ("c","2026-12-24","00:10:00"))
        self.assertEqual(parse("529",DAY,raw,midnight.replace(hour=2))["k"],"u")
        self.assertEqual(parse("125",DAY,AP125,midnight)["k"],"u")

    def test_schedule_preserves_complete_journeys(self):
        rows = [dict(n=n,k="r") for n in CP]
        rows[0] = dict(n=rows[0]["n"],k="d")
        seen = []
        def fetch(n):
            seen.append(n)
            if n in CP:
                return dict(n=n,k="r")
        old = dict(date=DAY,rows=rows)
        updated = gather(DAY,old,fetch,scheduled=True)
        self.assertEqual(len(updated["rows"]),len(CP))
        self.assertEqual(set(seen).intersection(CP),{rows[0]["n"]})
        seen.clear()
        gather("2026-12-24",old,fetch,scheduled=True)
        self.assertTrue(set(CP).issubset(seen))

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
