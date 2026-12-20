"""Metadados X11 são sinais, NÃO prova de aba, URL, destino ou conteúdo.

Incógnito pode ocultar seu indicador; títulos/classes são controlados pelo app.
A lista negativa não é DLP. Exceções são exatas e responsabilidade do operador.
Sem contexto ou sem vínculo com a janela gerenciada: recusar.
"""
from dataclasses import dataclass
import json
import re

from .backends import comando
from .estado import Bloqueado


@dataclass(frozen=True)
class Janela:
    id: int
    pid: int
    classe: str
    titulo: str


class X11Contexto:
    def atual(self):
        wid = int(comando(['xdotool', 'getactivewindow']).strip(), 0)
        if wid <= 0:
            raise Bloqueado('sem janela ativa')
        # wmctrl precisa de um WM EWMH; xprop é fallback para os metadados.
        try:
            for linha in comando(['wmctrl', '-lpx']).splitlines():
                partes = linha.split(None, 5)
                if len(partes) == 6 and int(partes[0], 16) == wid:
                    return Janela(wid, int(partes[2]), partes[3], partes[5])
        except (OSError, ValueError, RuntimeError):
            pass
        except Exception as e:
            # CalledProcessError/TimeoutExpired sem incluir stdout sensível.
            if type(e).__module__ != 'subprocess':
                raise
        pid = int(comando(['xdotool', 'getwindowpid', str(wid)]).strip())
        props = comando(['xprop', '-id', str(wid), 'WM_CLASS', '_NET_WM_NAME', 'WM_NAME'])
        campos = {}
        for linha in props.splitlines():
            if '=' not in linha:
                continue
            nome, valor = linha.split('=', 1)
            strings = re.findall(r'"(?:[^"\\]|\\.)*"', valor)
            campos[nome.split('(')[0].strip()] = ' '.join(json.loads(s) for s in strings)
        return Janela(wid, pid, campos.get('WM_CLASS', ''),
                      campos.get('_NET_WM_NAME') or campos.get('WM_NAME', ''))


NEGAR = ('incognito', 'incógnito', 'private browsing', 'navegação privada',
         'inprivate', 'password', 'senha', '1password', 'bitwarden', 'keepass',
         'bank', 'banco', 'banking', 'nubank', 'itaú', 'itau', 'bradesco',
         'santander', 'caixa econômica', 'bancodobrasil')


class Politica:
    def __init__(self, negar=NEGAR, excecoes=()):
        self.negar = tuple(x.casefold() for x in negar)
        # Pares EXATOS (classe, título); não reabilitam falta de contexto/vínculo.
        self.excecoes = {(c.casefold(), t.casefold()) for c, t in excecoes}

    @classmethod
    def arquivo(cls, path):
        with open(path) as f:
            config = json.load(f)
        if set(config) - {'negar', 'excecoes'}:
            raise ValueError('campo desconhecido na política')
        extras = config.get('negar', [])
        excecoes = config.get('excecoes', [])
        if not isinstance(extras, list) or not all(isinstance(x, str) and x for x in extras):
            raise ValueError('negar exige lista de textos não vazios')
        if not isinstance(excecoes, list) or not all(isinstance(x, list) and len(x) == 2
                and all(isinstance(v, str) and v for v in x) for x in excecoes):
            raise ValueError('excecoes exige pares exatos [classe, título]')
        return cls((*NEGAR, *extras), excecoes)

    def permite(self, janela, gerenciada):
        if not isinstance(janela, Janela) or (janela.id, janela.pid) != gerenciada:
            return False
        if janela.id <= 0 or janela.pid <= 0 or not janela.classe.strip() or not janela.titulo.strip():
            return False
        c, t = janela.classe.casefold(), janela.titulo.casefold()
        if (c, t) in self.excecoes:
            return True
        return not any(p in c or p in t for p in self.negar)
