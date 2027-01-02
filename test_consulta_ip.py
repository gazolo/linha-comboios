"""Testes sem rede para os dados de circulação e a recuperação de falhas da IP."""
import unittest
from datetime import datetime
from unittest.mock import Mock, patch

import atualizar as app


class ConsultaIP(unittest.TestCase):
    def setUp(self):
        self.day = "2027-01-02"
        self.now = datetime(2027, 1, 2, 12, 10, tzinfo=app.LISBON)
        self.info = dict(
            DataHoraOrigem="02/01/2027 11:31:00",
            SituacaoComboio="Circula com atraso de 7 min.",
            NodesPassagemComboio=[
                dict(NomeEstacao=name, HoraProgramada=arrival, ComboioPassou=i < 2)
                for i, (name, arrival, _) in enumerate(app.CP["124"]["times"])
            ],
        )

    def read(self):
        return app.parse_ip("124", self.day, {"response": self.info}, self.now)

    def test_atraso_e_passagens(self):
        row = self.read()
        self.assertEqual((row["n"], row["k"], row["delay"]), ("124", "d", "7"))
        self.assertTrue(row["stops"][1][2])
        self.assertFalse(row["stops"][2][2])

    def test_resposta_de_outro_dia(self):
        self.info["DataHoraOrigem"] = "01/01/2027 11:31:00"
        with self.assertRaises(ValueError):
            self.read()

    def test_sem_servico_nao_e_supressao(self):
        self.info = dict.fromkeys(self.info)
        self.assertIsNone(self.read())

    def test_dados_incompletos(self):
        self.info["NodesPassagemComboio"][0]["ComboioPassou"] = "false"
        with self.assertRaises(ValueError):
            self.read()

    @patch("atualizar.time.sleep")
    def test_falha_temporaria(self, _sleep):
        page = Mock()
        response = Mock(ok=True, status=200)
        response.json.return_value = {"response": self.info}
        page.request.get.side_effect = [app.BrowserError("timeout"), response, response]
        with patch("atualizar.datetime") as clock:
            clock.now.return_value = self.now
            clock.strptime = datetime.strptime
            clock.fromisoformat = datetime.fromisoformat
            collect = app.collector(page, self.day)
            self.assertEqual(collect("124"), self.read())
            self.assertEqual(collect("124"), self.read())
        calls = page.request.get.call_args_list
        self.assertEqual(calls[1], calls[2])
        self.assertNotEqual(calls[0], calls[1])
        self.assertEqual(response.dispose.call_count, 2)

    @patch("atualizar.time.sleep")
    def test_limite_de_pedidos(self, _sleep):
        page = Mock()
        page.request.get.return_value.status = 429
        with self.assertRaises(SystemExit):
            app.collector(page, self.day)("124")
        page.request.get.assert_called_once()
        page.goto.assert_not_called()
