"""Integração cooperativa sync: envolva CADA passo, não um roteiro inteiro.

Há uma corrida inevitável entre verificar e agir. Não cancela ações em voo.
Vínculo de page -> janela/PID deve vir do integrador, nunca do título.
Callbacks são código confiável: o kit não isola um callback malicioso.
"""
from dataclasses import dataclass
from functools import wraps
import struct
import zlib

from .estado import Bloqueado
from .janelas import Politica


def passo(guard, *, confirmado=False, contexto=None, escopo=None, politica=None):
    """Para passos de janela, informe o contexto e o escopo gerenciado."""
    politica = politica or Politica()

    def janela_permitida():
        if contexto is None and escopo is None:
            return None
        try:
            janela = contexto.atual()
            if politica.permite(janela, (escopo.janela, escopo.pid)) and escopo.vinculado(janela):
                return janela
        except Exception:
            # Não expõe título, URL ou mensagem do adaptador.
            pass
        raise Bloqueado('janela proibida ou não gerenciada')

    def decorar(fn):
        @wraps(fn)
        def executar(*args, **kwargs):
            janela = janela_permitida()
            antes = guard.check(confirmado)
            resultado = fn(*args, **kwargs)
            outra = janela_permitida()
            depois = guard.check(confirmado)
            if outra != janela:
                raise Bloqueado('janela mudou durante o passo; efeito pode já ter ocorrido')
            if (antes['sessao'], antes['geracao']) != (depois['sessao'], depois['geracao']):
                raise Bloqueado('estado mudou durante o passo; efeito pode já ter ocorrido')
            return resultado
        return executar
    return decorar


def png_bloqueado():
    """PNG RGB preto 320x80 com tarja e BLOQUEADO em bitmap; nenhum dado real."""
    fonte = {
        'B': ('11110','10001','10001','11110','10001','10001','11110'),
        'L': ('10000','10000','10000','10000','10000','10000','11111'),
        'O': ('01110','10001','10001','10001','10001','10001','01110'),
        'Q': ('01110','10001','10001','10001','10101','10010','01101'),
        'U': ('10001','10001','10001','10001','10001','10001','01110'),
        'E': ('11111','10000','10000','11110','10000','10000','11111'),
        'A': ('01110','10001','10001','11111','10001','10001','10001'),
        'D': ('11110','10001','10001','10001','10001','10001','11110'),
    }
    w, h = 320, 80
    pixels = bytearray(w * h * 3)
    for y in range(24, 56):
        for x in range(w):
            i = (y*w+x)*3
            pixels[i:i+3] = b'\x40\x00\x00'
    for n, letra in enumerate('BLOQUEADO'):
        for y, linha in enumerate(fonte[letra]):
            for x, bit in enumerate(linha):
                if bit == '1':
                    for dy in range(2):
                        for dx in range(2):
                            i = ((33+y*2+dy)*w+106+n*12+x*2+dx)*3
                            pixels[i:i+3] = b'\xff\xff\xff'
    def chunk(tipo, dados):
        return struct.pack('!I', len(dados)) + tipo + dados + struct.pack('!I', zlib.crc32(tipo+dados))
    linhas = b''.join(b'\0'+pixels[y*w*3:(y+1)*w*3] for y in range(h))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(linhas)) + chunk(b'IEND', b''))


@dataclass(frozen=True)
class EscopoJanela:
    janela: int
    pid: int
    capturar_png: object  # Callable[[window_id], bytes], captura SÓ essa janela

    def vinculado(self, contexto):
        return (contexto.id, contexto.pid) == (self.janela, self.pid)

    def capturar(self):
        return self.capturar_png(self.janela)


@dataclass(frozen=True)
class EscopoPage:
    janela: int
    pid: int
    page: object
    verificar_vinculo: object  # Callable[[page, Janela], bool]; deve provar a associação

    def vinculado(self, contexto):
        return ((contexto.id, contexto.pid) == (self.janela, self.pid)
                and not self.page.is_closed()
                and self.verificar_vinculo(self.page, contexto) is True)

    def capturar(self):
        # Sem path: bytes originais jamais são gravados pelo kit.
        return self.page.screenshot(type='png', full_page=False, timeout=1000)


def captura(guard, contexto, escopo, *, politica=None, confirmado=False):
    """Retorna bytes. Bloqueio/erro retorna sintético ANTES de chamar screenshot.

    Se a janela muda durante a chamada, descarta bytes originais. Não é possível
    eliminar TOCTOU do servidor X11; o callback só pode capturar escopo explícito.
    Memória Python não oferece apagamento seguro dos bytes descartados.
    """
    politica = politica or Politica()
    try:
        if type(escopo) not in (EscopoPage, EscopoJanela):
            raise Bloqueado('escopo ausente')
        antes = guard.check(confirmado)
        janela = contexto.atual()
        gerenciada = (escopo.janela, escopo.pid)
        if not politica.permite(janela, gerenciada) or not escopo.vinculado(janela):
            raise Bloqueado('janela proibida ou não gerenciada')
        url = escopo.page.url if isinstance(escopo, EscopoPage) else None
        dados = escopo.capturar()
        outra = contexto.atual()
        depois = guard.check(confirmado)
        if (outra != janela or not politica.permite(outra, gerenciada)
                or not escopo.vinculado(outra)
                or (antes['sessao'], antes['geracao']) != (depois['sessao'], depois['geracao'])
                or (isinstance(escopo, EscopoPage) and escopo.page.url != url)):
            raise Bloqueado('contexto mudou durante captura')
        if not isinstance(dados, bytes) or not dados.startswith(b'\x89PNG\r\n\x1a\n'):
            raise Bloqueado('adaptador não retornou PNG')
        return dados
    except Exception:
        # Nunca propaga mensagens do backend contendo títulos/URLs ou bytes.
        return png_bloqueado()
