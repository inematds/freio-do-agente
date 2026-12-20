import os
import stat
import types
import unittest
from unittest.mock import Mock, patch

from freio.backends import Evdev, INPUT_EVENT, XIParser, XInput, mapa_esc
from freio.estado import Bloqueado


def raw(tipo='RawKeyPress', code=9, flags='', device=3, time=1000):
    linhas = [f'EVENT type 13 ({tipo})', f'    device: {device} (5)',
              f'    time: {time}', f'    detail: {code}']
    if flags:
        linhas.append(f'    flags: {flags}')
    return linhas + ['    valuators:', '         0: 999.99 (999.99)', '']


def alimentar(parser, linhas):
    return [r for linha in linhas if (r := parser.linha(linha)) is not None]


class BackendsTests(unittest.TestCase):
    def test_mapeamento_nao_fixa_9(self):
        self.assertEqual(mapa_esc('keycode 27 = Escape NoSymbol\nkeycode 9 = a A'), {27})
        with self.assertRaises(Bloqueado): mapa_esc('keycode 9 = a A')

    def test_xi_filtra_e_repeat(self):
        p = XIParser({9}, {2, 3})
        self.assertEqual(alimentar(p, raw()), [('esc', 1)])
        self.assertEqual(alimentar(p, raw()), [('atividade', None)])  # Esc ainda pressionada
        self.assertEqual(alimentar(p, raw('RawKeyRelease')), [])
        self.assertEqual(alimentar(p, raw(flags='repeat')), [('atividade', None)])
        self.assertEqual(alimentar(p, raw(time=1400)), [('esc', 1.4)])
        self.assertEqual(alimentar(p, raw(code=38)), [('atividade', None)])
        self.assertEqual(alimentar(p, raw(device=5)), [])  # cópia slave
        self.assertEqual(alimentar(p, raw('RawMotion')), [('atividade', None)])
        self.assertEqual(alimentar(p, raw('RawButtonPress')), [('atividade', None)])
        for tipo in ('Motion', 'KeyPress', 'RawKeyRelease', 'RawButtonRelease', 'TouchBegin'):
            self.assertEqual(alimentar(p, raw(tipo)), [])
        with self.assertRaises(Bloqueado): alimentar(p, raw(flags='desconhecido'))

    def test_xi_sem_tempo_falha(self):
        p = XIParser({9}, {3})
        with self.assertRaises(Bloqueado):
            alimentar(p, [l for l in raw() if 'time:' not in l])

    def test_evdev_press_repeat_release(self):
        e = Evdev(['/dev/input/event99'])
        self.assertEqual(e.evento(1, 1, 1, 1), 'esc')
        self.assertEqual(e.evento(1, 1, 1, 2), 'atividade')
        self.assertEqual(e.evento(1, 1, 1, 1), 'atividade')
        self.assertIsNone(e.evento(1, 1, 1, 0))
        self.assertEqual(e.evento(1, 1, 1, 1), 'esc')
        self.assertEqual(e.evento(1, 1, 272, 1), 'atividade')
        self.assertEqual(e.evento(1, 2, 0, 34), 'atividade')
        with self.assertRaises(Bloqueado): e.evento(1, 0, 3, 0)
        with self.assertRaises(Bloqueado): Evdev([])

    def test_evdev_estrutura_fragmentada_e_eof(self):
        e = Evdev(['escolhido']); e.fds[4] = b''
        pacote = INPUT_EVENT.pack(12, 500000, 1, 1, 1)
        with patch('freio.backends.select.select', return_value=([4], [], [])), \
             patch('freio.backends.os.read', side_effect=[pacote[:7], pacote[7:], b'']):
            self.assertEqual(e.ler(0), [])
            self.assertEqual(e.ler(0), [('esc', 12.5)])
            with self.assertRaises(Bloqueado): e.ler(0)

    def test_evdev_somente_selecao_readonly_e_cleanup(self):
        e = Evdev(['/dev/input/event99'])
        with patch('freio.backends.os.open', return_value=8) as abrir, \
             patch('freio.backends.os.fstat', return_value=types.SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=99)), \
             patch('freio.backends.fcntl.ioctl'), patch('freio.backends.os.close') as fechar:
            with e: pass
            args = abrir.call_args.args
            self.assertEqual(args[0], '/dev/input/event99')
            self.assertEqual(args[1] & os.O_ACCMODE, os.O_RDONLY)
            fechar.assert_called_once_with(8)
        with patch('freio.backends.os.open', side_effect=PermissionError):
            with self.assertRaises(PermissionError): e.__enter__()

    def test_xinput_morto_e_leitura_fragmentada(self):
        x = XInput(); x.fd = 8; x.pronto = False
        x.parser = XIParser({9}, {3})
        x.processo = Mock(); x.processo.poll.return_value = None
        dados = ('\n'.join(raw()) + '\n').encode()
        with patch('freio.backends.select.select', return_value=([8], [], [])), \
             patch('freio.backends.os.read', side_effect=[dados[:20], dados[20:], b'']):
            self.assertEqual(x.ler(0), [])
            self.assertEqual(x.ler(0), [('esc', 1)])
            with self.assertRaises(Bloqueado): x.ler(0)
        x.processo.poll.return_value = 1
        with self.assertRaises(Bloqueado): x.ler(0)
