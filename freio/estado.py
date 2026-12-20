"""Estado mínimo: sem teclas, posições, títulos ou histórico de atividade.

A pasta pertence ao usuário. Não é uma barreira contra código malicioso com
esse mesmo UID. Todos os consumidores devem usar o MESMO caminho absoluto.
Monotonic + boot_id evitam reaproveitar heartbeat de outro boot.
"""
import contextlib
import fcntl
import json
import math
import os
from pathlib import Path
import stat
import tempfile
import time
import uuid

TTL = 1.5


class Bloqueado(RuntimeError):
    pass


def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


class Guard:
    def __init__(self, pasta):
        self.pasta = Path(pasta).absolute()
        self.arquivo = self.pasta / 'estado.json'

    def preparar(self):
        self.pasta.mkdir(mode=0o700, parents=True, exist_ok=True)
        st = self.pasta.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise Bloqueado('pasta deve ser privada (0700), própria e sem symlink')

    @contextlib.contextmanager
    def trava(self, nome='transacao', exclusiva=False):
        self.preparar()
        fd = os.open(self.pasta / (nome + '.lock'),
                     os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (fcntl.LOCK_NB if exclusiva else 0))
            yield
        except BlockingIOError as e:
            raise Bloqueado('já existe vigia nesta pasta') from e
        finally:
            os.close(fd)

    def ler(self):
        try:
            self.preparar()
            fd = os.open(self.arquivo, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
            with os.fdopen(fd) as f:
                s = json.loads(f.read(4097))
            campos = {'v', 'sessao', 'boot', 'heartbeat', 'estado', 'modo', 'geracao'}
            if (not isinstance(s, dict) or set(s) != campos
                    or type(s['v']) is not int or s['v'] != 1
                    or not isinstance(s['sessao'], str) or not s['sessao']
                    or s['boot'] != boot_id()
                    or type(s['heartbeat']) not in (int, float) or not math.isfinite(s['heartbeat'])
                    or s['estado'] not in ('armado', 'pausado', 'parado', 'falha')
                    or s['modo'] not in ('seguro', 'solto')
                    or type(s['geracao']) is not int or s['geracao'] < 0):
                raise ValueError('estado inválido')
            return s  # cópia nova a cada leitura, nunca cache compartilhado
        except (OSError, ValueError, TypeError, OverflowError) as e:
            raise Bloqueado('estado ausente, inválido ou de outro boot') from e

    def fresco(self, s):
        idade = time.monotonic() - s['heartbeat']
        if not 0 <= idade <= TTL:
            raise Bloqueado('heartbeat expirado')

    def check(self, confirmado=False):
        s = self.ler()
        self.fresco(s)
        if s['estado'] != 'armado':
            raise Bloqueado('vigia ' + s['estado'])
        if s['modo'] == 'seguro' and confirmado is not True:
            raise Bloqueado('ação exige confirmação explícita do integrador')
        return s

    def escrever(self, s):
        # Chamador mantém transacao.lock; replace nunca expõe JSON parcial.
        fd, nome = tempfile.mkstemp(prefix='.estado-', dir=self.pasta)
        try:
            with os.fdopen(fd, 'w') as f:
                json.dump(s, f, separators=(',', ':'), allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(nome, self.arquivo)
            d = os.open(self.pasta, os.O_DIRECTORY)
            try:
                os.fsync(d)
            finally:
                os.close(d)
        finally:
            if os.path.exists(nome):
                os.unlink(nome)

    def iniciar(self, modo='seguro'):
        # Somente após confirmação do backend e segurando vigia.lock.
        with self.trava():
            estado = 'armado'
            if self.arquivo.exists() or self.arquivo.is_symlink():
                anterior = self.ler()  # corrupção nunca rearma
                estado = 'parado' if anterior['estado'] == 'parado' else 'pausado'
            s = dict(v=1, sessao=uuid.uuid4().hex, boot=boot_id(),
                     heartbeat=time.monotonic(), estado=estado, modo=modo, geracao=0)
            self.escrever(s)
            return s['sessao']

    def atualizar(self, sessao, evento=None):
        with self.trava():
            s = self.ler()
            if s['sessao'] != sessao:
                raise Bloqueado('sessão substituída')
            try:
                self.fresco(s)
            except Bloqueado:
                if s['estado'] != 'parado':
                    s['estado'] = 'falha'
            if evento and s['estado'] != 'parado':
                if evento == 'parar':
                    s['estado'] = 'parado'
                elif evento == 'falha':
                    s['estado'] = 'falha'
                elif s['estado'] != 'falha':
                    s['estado'] = 'pausado'
                s['geracao'] += 1
            s['heartbeat'] = time.monotonic()
            self.escrever(s)

    def retomar(self):
        with self.trava():
            s = self.ler()
            self.fresco(s)
            if s['estado'] not in ('pausado', 'armado'):
                raise Bloqueado('parada/falha não pode ser rearmada; revise e reinicie o vigia')
            s['estado'] = 'armado'
            s['geracao'] += 1
            # Retomar nunca renova heartbeat em nome de um vigia morto.
            self.escrever(s)


class Interruptor:
    def __init__(self):
        self.ultimo_esc = None

    def evento(self, tipo, agora=None):
        agora = time.monotonic() if agora is None else agora
        if tipo == 'esc':
            anterior, self.ultimo_esc = self.ultimo_esc, agora
            if anterior is not None and 0 < agora - anterior <= 0.8:
                return 'parar'
        return 'pausar'
