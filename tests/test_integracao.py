from io import StringIO
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import unittest
from unittest.mock import Mock

from freio import Bloqueado, Guard
from freio.__main__ import hook
from freio.escada import Rota, recomendar
from freio.integracao import EscopoJanela, EscopoPage, captura, passo, png_bloqueado
from freio.janelas import Janela, Politica


class IntegracaoTests(unittest.TestCase):
    def setUp(self):
        pasta = self.enterContext(TemporaryDirectory())
        self.guard = Guard(pasta)
        self.sessao = self.guard.iniciar('solto')
        self.permitida = Janela(10, 100, 'Browser', 'Página neutra')
        self.privada = Janela(10, 100, 'Browser', 'Navegação privada')
        self.contexto = Mock()
        self.contexto.atual.return_value = self.permitida
        self.callback = Mock(return_value=b'\x89PNG\r\n\x1a\n dados')
        self.escopo = EscopoJanela(10, 100, self.callback)

    def test_janela_privada_recusa_acao_e_substitui_foto_sem_capturar(self):
        self.contexto.atual.return_value = self.privada
        acao = passo(self.guard, contexto=self.contexto, escopo=self.escopo)(self.callback)
        with self.assertRaises(Bloqueado):
            acao()
        self.assertEqual(captura(self.guard, self.contexto, self.escopo), png_bloqueado())
        self.callback.assert_not_called()

    def test_vinculo_permitido_e_mudanca_de_contexto(self):
        self.assertEqual(captura(self.guard, self.contexto, self.escopo), self.callback.return_value)
        self.callback.assert_called_once_with(10)
        self.contexto.atual.side_effect = [self.permitida, self.privada]
        self.assertEqual(captura(self.guard, self.contexto, self.escopo), png_bloqueado())

    def test_playwright_sem_path_e_recusa_de_alvo(self):
        pagina = Mock(url='about:blank')
        pagina.is_closed.return_value = False
        pagina.screenshot.return_value = self.callback.return_value
        confirmar = Mock(return_value=True)
        escopo = EscopoPage(10, 100, pagina, confirmar)
        self.assertEqual(captura(self.guard, self.contexto, escopo), self.callback.return_value)
        pagina.screenshot.assert_called_once_with(type='png', full_page=False, timeout=1000)
        confirmar.return_value = False
        self.assertEqual(captura(self.guard, self.contexto, escopo), png_bloqueado())

    def test_filtro_titulo_classe_e_dados_insuficientes(self):
        politica = Politica()
        for classe, titulo in [('KeePassXC','cofre'), ('Browser','Itaú'),
                               ('Browser',''), ('','Janela')]:
            self.assertFalse(politica.permite(Janela(10,100,classe,titulo), (10,100)))
        self.assertFalse(politica.permite(self.permitida, (10,200)))

    def test_pausa_durante_acao_suspende_retorno_e_proximo_passo(self):
        @passo(self.guard)
        def acao():
            self.guard.atualizar(self.sessao, 'pausar')
        with self.assertRaises(Bloqueado):
            acao()
        with self.assertRaises(Bloqueado):
            passo(self.guard)(self.callback)()
        self.callback.assert_not_called()

    def test_hook_bloqueia_pausa_payload_e_erro_de_ambiente(self):
        pedido = json.dumps(dict(hook_event_name='PreToolUse', tool_name='Bash', tool_input={}))
        self.assertEqual(hook(self.guard, StringIO(pedido)), 0)
        self.guard.atualizar(self.sessao, 'pausar')
        with self.assertRaises(Bloqueado):
            hook(self.guard, StringIO(pedido))
        with self.assertRaises(Bloqueado):
            hook(self.guard, StringIO('{}'))
        env = {k: v for k,v in os.environ.items() if k != 'FREIO_ESTADO'}
        resultado = subprocess.run(['sh','exemplos/pretooluse.sh'], input=pedido, text=True, env=env,
                                   capture_output=True, timeout=3)
        self.assertEqual(resultado.returncode, 2)

    def test_escada_respeita_ordem_e_autorizacao_de_api(self):
        api = Rota('api','API',True)
        cli = Rota('cli','CLI',True)
        mcp = Rota('mcp','MCP',True)
        navegador = Rota('navegador','web',True)
        r, recusadas = recomendar([navegador,mcp,cli,api])
        self.assertEqual(r, cli)
        self.assertEqual(recusadas[0][0],'API')
        self.assertEqual(recomendar([navegador, mcp])[0], mcp)
        self.assertEqual(recomendar([cli, Rota('api','API',True,True)])[0].tipo, 'api')
        with self.assertRaises(ValueError):
            recomendar([api])
