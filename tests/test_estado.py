import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from freio.estado import Bloqueado, Guard, Interruptor, TTL


def disputar(pasta, fila):
    try:
        with Guard(pasta).trava('vigia', exclusiva=True):
            fila.put(False)
    except Bloqueado:
        fila.put(True)


class EstadoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.g = Guard(self.tmp.name)

    def iniciar(self, modo='seguro'):
        return self.g.iniciar(modo)

    def test_ausente_corrompido(self):
        with self.assertRaises(Bloqueado): self.g.check(True)
        self.g.arquivo.write_text('{')
        with self.assertRaises(Bloqueado): self.g.check(True)
        with self.assertRaises(Bloqueado): self.g.iniciar()

    def test_seguro_solto_e_copia(self):
        self.iniciar()
        with self.assertRaises(Bloqueado): self.g.check()
        s = self.g.check(True)
        s['estado'] = 'parado'
        self.assertEqual(self.g.check(True)['estado'], 'armado')
        with self.g.trava():
            s = self.g.ler(); s['modo'] = 'solto'; self.g.escrever(s)
        self.assertEqual(self.g.check()['estado'], 'armado')

    def test_expira_sem_resgate_por_heartbeat(self):
        sessao = self.iniciar('solto')
        with self.g.trava():
            s = self.g.ler(); s['heartbeat'] -= TTL + 1; self.g.escrever(s)
        with self.assertRaises(Bloqueado): self.g.check()
        with self.assertRaises(Bloqueado): self.g.retomar()
        self.g.atualizar(sessao)
        self.assertEqual(self.g.ler()['estado'], 'falha')
        with self.assertRaises(Bloqueado): self.g.retomar()

    def test_pausa_manual_e_parada_latched_reinicio(self):
        sessao = self.iniciar('solto')
        self.g.atualizar(sessao, 'pausar')
        with self.assertRaises(Bloqueado): self.g.check()
        self.g.atualizar(sessao)
        self.assertEqual(self.g.ler()['estado'], 'pausado')
        self.g.retomar(); self.g.check()
        self.g.atualizar(sessao, 'parar')
        self.g.atualizar(sessao, 'falha')
        self.g.iniciar()
        self.assertEqual(self.g.ler()['estado'], 'parado')
        with self.assertRaises(Bloqueado): self.g.retomar()

    def test_reinicio_nao_rearma(self):
        self.iniciar()
        self.iniciar()
        self.assertEqual(self.g.ler()['estado'], 'pausado')

    def test_falha_sessao(self):
        self.iniciar()
        with self.assertRaises(Bloqueado): self.g.atualizar('outra')

    def test_estado_invalido(self):
        self.iniciar()
        base = self.g.ler()
        for campo, valor in [('heartbeat', float('inf')), ('heartbeat', True),
                             ('modo', 'qualquer'), ('estado', 'livre'),
                             ('geracao', -1), ('boot', 'outro'), ('v', 9)]:
            with self.subTest(campo=campo, valor=valor):
                self.g.arquivo.write_text(json.dumps({**base, campo: valor}))
                with self.assertRaises(Bloqueado): self.g.check(True)
        self.g.arquivo.write_text(json.dumps({**base, 'heartbeat': time.monotonic()+10}))
        with self.assertRaises(Bloqueado): self.g.check(True)

    def test_write_atomico_leitura_concorrente(self):
        self.iniciar()
        antes = self.g.arquivo.read_bytes()
        with patch('freio.estado.os.replace', side_effect=OSError('simulado')):
            with self.assertRaises(OSError): self.g.retomar()
        self.assertEqual(antes, self.g.arquivo.read_bytes())
        self.assertEqual(list(Path(self.tmp.name).glob('.estado-*')), [])

    def test_colisao_processos(self):
        ctx = multiprocessing.get_context('spawn')
        fila = ctx.Queue()
        with self.g.trava('vigia', exclusiva=True):
            p = ctx.Process(target=disputar, args=(self.tmp.name, fila))
            p.start()
            self.assertTrue(fila.get(timeout=3))
            p.join(3)
            self.assertEqual(p.exitcode, 0)
        fila.close()

    def test_symlink_e_pasta_aberta(self):
        self.g.arquivo.symlink_to('/dev/null')
        with self.assertRaises(Bloqueado): self.g.ler()
        self.g.arquivo.unlink()
        os.chmod(self.tmp.name, 0o755)
        with self.assertRaises(Bloqueado): self.g.ler()
        os.chmod(self.tmp.name, 0o700)

    def test_duplo_esc_limites(self):
        for distancia, esperado in [(.1, 'parar'), (.8, 'parar'), (.801, 'pausar'), (0, 'pausar')]:
            i = Interruptor()
            self.assertEqual(i.evento('esc', 0), 'pausar')
            self.assertEqual(i.evento('esc', distancia), esperado)
        i = Interruptor()
        i.evento('esc', 1)
        self.assertEqual(i.evento('atividade', 1.1), 'pausar')
        self.assertEqual(i.evento('esc', 1.3), 'parar')
