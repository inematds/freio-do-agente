"""Entrada efêmera: descarta coordenadas e teclas não Esc imediatamente.

X11 não distingue com segurança entrada física de XTEST/automação. O próprio
agente pode causar pausa. Não se deve ignorar eventos durante suas ações.
XI2 é necessário. Contamos Esc novamente só depois de soltá-lo.
"""
import fcntl
import os
import pty
import re
import select
import stat
import struct
import subprocess
import time

from .estado import Bloqueado


def comando(args):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          timeout=2, env={**os.environ, 'LC_ALL': 'C'}).stdout


def mapa_esc(texto):
    codigos = set()
    for linha in texto.splitlines():
        m = re.match(r'\s*keycode\s+(\d+)\s*=\s*(.*)', linha)
        if m and 'Escape' in m[2].split():
            codigos.add(int(m[1]))
    if not codigos:
        raise Bloqueado('Escape não encontrado no xmodmap')
    return codigos


class XIParser:
    HEADER = re.compile(r'\((RawMotion|RawButtonPress|RawKeyPress|RawKeyRelease)\)')

    def __init__(self, esc, mestres):
        self.esc, self.mestres = esc, mestres
        self.tipo = None
        self.esc_apertados = set()

    def linha(self, linha):
        if linha.startswith('EVENT type'):
            evento = self.HEADER.search(linha)
            self.tipo = evento[1] if evento else None
            self.origem = None
            self.codigo_esc = None
            self.instante = None
            self.repeat = False
            return None
        if self.tipo is None:
            return None
        campo, _, valor = linha.strip().partition(':')
        if campo == 'device':
            dispositivo = re.fullmatch(r'\s*(\d+)\s*\((\d+)\)\s*', valor)
            if not dispositivo:
                raise Bloqueado('evento XI2 inválido')
            if int(dispositivo[1]) not in self.mestres:
                self.tipo = None
                return None
            self.origem = int(dispositivo[2])
            if self.tipo in ('RawMotion', 'RawButtonPress'):
                self.tipo = None
                return ('atividade', None)
        elif self.origem is not None and campo == 'time':
            self.instante = int(valor) / 1000
        elif self.origem is not None and campo == 'detail':
            codigo = int(valor)
            self.codigo_esc = codigo if codigo in self.esc else None
        elif campo == 'flags':
            if valor.strip().lower() not in ('', 'repeat'):
                raise Bloqueado('flag XI2 desconhecido')
            self.repeat = valor.strip().lower() == 'repeat'
        elif self.origem is not None and campo == 'valuators':
            return self.tecla()
        return None

    def tecla(self):
        tipo = self.tipo
        self.tipo = None
        chave = (self.origem, self.codigo_esc)
        if tipo == 'RawKeyRelease':
            self.esc_apertados.discard(chave)
            return None
        if self.codigo_esc is None or self.repeat or chave in self.esc_apertados:
            return ('atividade', None)
        if self.instante is None:
            raise Bloqueado('Esc sem timestamp XI2')
        self.esc_apertados.add(chave)
        return ('esc', self.instante)


class XInput:
    def __init__(self):
        self.processo = None
        self.fd = None
        self.buffer = b''
        self.pendentes = []

    def __enter__(self):
        try:
            esc = mapa_esc(comando(['xmodmap', '-pke']))
            lista = comando(['xinput', '--list', '--short'])
            mestres = {int(m[1]) for m in re.finditer(r'id=(\d+)\s+\[master (?:pointer|keyboard)', lista)}
            if len(mestres) < 2:
                raise Bloqueado('mestres XI2 não confirmados')
            self.parser = XIParser(esc, mestres)
            self.fd, slave = pty.openpty()
            try:
                # PTY faz xinput liberar linhas sem dependência de stdbuf.
                self.processo = subprocess.Popen(['xinput', 'test-xi2', '--root'],
                    stdin=subprocess.DEVNULL, stdout=slave, stderr=subprocess.DEVNULL,
                    env={k: v for k, v in {**os.environ, 'LC_ALL': 'C'}.items()
                         if k != 'XINPUT_XI2_VERSION'})
            finally:
                os.close(slave)
            self.pronto = False
            self.mestres_listados = set()
            limite = time.monotonic() + 2
            while time.monotonic() < limite:
                eventos = self.ler(.05)
                if self.pronto and self.processo.poll() is None:
                    # As mensagens iniciais confirmam acesso ao servidor/dispositivos.
                    self.pendentes = eventos + self.ler(.05)
                    return self
            raise Bloqueado('backend XI2 não confirmou inicialização')
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def ler(self, timeout):
        if self.pendentes:
            eventos, self.pendentes = self.pendentes, []
            return eventos
        if self.processo.poll() is not None:
            raise Bloqueado('xinput encerrou')
        if not select.select([self.fd], [], [], timeout)[0]:
            return []
        dados = os.read(self.fd, 8192)
        if not dados:
            raise Bloqueado('EOF do xinput')
        self.buffer += dados
        eventos = []
        while b'\n' in self.buffer:
            linha, self.buffer = self.buffer.split(b'\n', 1)
            texto = linha.decode('utf-8', errors='replace').rstrip('\r')
            mestre = re.search(r'id=(\d+)\s+\[master (?:pointer|keyboard)', texto)
            if mestre:
                self.mestres_listados.add(int(mestre[1]))
                self.pronto = self.parser.mestres <= self.mestres_listados
            evento = self.parser.linha(texto)
            if evento:
                eventos.append(evento)
        if len(self.buffer) > 8192:
            raise Bloqueado('linha XI2 excessiva')
        return eventos

    def __exit__(self, *_):
        if self.processo is not None:
            if self.processo.poll() is None:
                self.processo.terminate()
                try:
                    self.processo.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    self.processo.kill()
                    self.processo.wait(timeout=1)
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        self.buffer = b''


# ABI nativa do Linux: timeval (dois longs), type/code (ushort), value (int).
INPUT_EVENT = struct.Struct('@llHHi')
EVIOCGVERSION = 0x80044501
EVIOCGKEY = 0x80604518  # bitmap 96 bytes, KEY_MAX=0x2ff


class Evdev:
    def __init__(self, dispositivos):
        if not dispositivos:
            raise Bloqueado('evdev exige --dispositivo explícito (repita para cada um)')
        self.dispositivos = dispositivos
        self.fds = {}
        self.down = set()

    def __enter__(self):
        try:
            vistos = set()
            for caminho in self.dispositivos:
                # Nunca enumera/abre outros dispositivos; nunca muda permissões.
                fd = os.open(caminho, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW)
                self.fds[fd] = b''
                if not stat.S_ISCHR(os.fstat(fd).st_mode):
                    raise Bloqueado('evdev exige dispositivo de caracteres')
                identidade = os.fstat(fd).st_rdev
                if identidade in vistos:
                    raise Bloqueado('dispositivo evdev duplicado')
                vistos.add(identidade)
                fcntl.ioctl(fd, EVIOCGVERSION, bytearray(4), True)
                keys = bytearray(96)
                fcntl.ioctl(fd, EVIOCGKEY, keys, True)
                if keys[0] & 2:  # KEY_ESC já apertada ao iniciar
                    self.down.add(fd)
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def evento(self, fd, tipo, codigo, valor):
        if tipo == 0 and codigo == 3:  # SYN_DROPPED: não sabemos o que perdemos
            raise Bloqueado('evdev perdeu eventos')
        if tipo == 1:  # EV_KEY
            if codigo == 1:  # KEY_ESC
                if valor == 0:
                    self.down.discard(fd)
                    return None
                if valor == 1 and fd not in self.down:
                    self.down.add(fd)
                    return 'esc'
            if valor in (1, 2):  # 2 = autorepeat, jamais outro Esc
                return 'atividade'
        if tipo in (2, 3):  # EV_REL/EV_ABS: movimento; não guarda valor
            return 'atividade'
        return None

    def ler(self, timeout):
        eventos = []
        for fd in select.select(list(self.fds), [], [], timeout)[0]:
            dados = os.read(fd, INPUT_EVENT.size * 64)
            if not dados:
                raise Bloqueado('evdev desconectado')
            resto = self.fds[fd] + dados
            while len(resto) >= INPUT_EVENT.size:
                seg, micros, tipo, codigo, valor = INPUT_EVENT.unpack(resto[:INPUT_EVENT.size])
                resto = resto[INPUT_EVENT.size:]
                evento = self.evento(fd, tipo, codigo, valor)
                if evento:
                    eventos.append((evento, seg + micros / 1_000_000 if evento == 'esc' else None))
            self.fds[fd] = resto  # só fragmento da próxima estrutura
        return eventos

    def __exit__(self, *_):
        for fd in self.fds:
            os.close(fd)
        self.fds.clear()
        self.down.clear()
