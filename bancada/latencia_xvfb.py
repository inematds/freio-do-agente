#!/usr/bin/env python3
"""python3 bancada/latencia_xvfb.py --amostras 20

Somente XTEST sintético num Xvfb novo. Mede comando xdotool -> estado pausado,
não mouse físico, nem tempo de cancelamento de uma ação já em andamento.
Não captura tela; não usa DISPLAY herdado; não instala nem muda permissões.
"""
import argparse
import os
from pathlib import Path
import select
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from freio import Guard, Bloqueado


def esperar(fn, timeout=4):
    limite = time.monotonic() + timeout
    while time.monotonic() < limite:
        try:
            if fn():
                return
        except Bloqueado:
            pass
        time.sleep(.002)
    raise RuntimeError('timeout esperando estado do vigia')


def encerrar(p):
    if p is not None and p.poll() is None:
        p.terminate()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--amostras', type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.amostras <= 100:
        parser.error('amostras entre 1 e 100')
    if any(shutil.which(x) is None for x in ('Xvfb', 'xdotool', 'xinput', 'xmodmap')):
        print('SKIP: Xvfb/xdotool/xinput/xmodmap indisponível; nada instalado.')
        return 77
    x = vigia = None
    r, w = os.pipe()
    try:
        x = subprocess.Popen(['Xvfb', '-displayfd', str(w), '-screen', '0',
                              '800x600x24', '-nolisten', 'tcp'], pass_fds=(w,),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(w)
        w = None
        if not select.select([r], [], [], 4)[0]:
            print('SKIP: Xvfb não conseguiu abrir display isolado (ambiente/socket).')
            return 77
        numero = os.read(r, 40).decode().strip()
        if not numero.isdecimal() or x.poll() is not None:
            print('SKIP: Xvfb não conseguiu abrir display isolado (ambiente/socket).')
            return 77
        env = {**os.environ, 'DISPLAY': ':' + numero, 'XAUTHORITY': '', 'LC_ALL': 'C'}
        # Nenhum fallback para DISPLAY original, mesmo em erro.
        with tempfile.TemporaryDirectory(prefix='freio-bancada-') as pasta:
            guard = Guard(pasta)
            vigia = subprocess.Popen([sys.executable, '-m', 'freio', '--estado', pasta,
                                      'vigiar'], cwd=RAIZ, env=env,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            esperar(lambda: guard.check(True))
            tempos = []
            for _ in range(args.amostras):
                guard.retomar()
                inicio = time.monotonic()
                subprocess.run(['xdotool', 'mousemove_relative', '--', '2', '1'],
                               env=env, check=True, timeout=2,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                esperar(lambda: guard.ler()['estado'] == 'pausado')
                tempos.append((time.monotonic() - inicio) * 1000)
            guard.retomar()
            subprocess.run(['xdotool', 'key', '--delay', '100', 'Escape', 'Escape'],
                           env=env, check=True, timeout=2,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            esperar(lambda: guard.ler()['estado'] == 'parado')
            try:
                guard.retomar()
            except Bloqueado:
                pass
            else:
                raise RuntimeError('parada não ficou latched')
            print('XTEST sintético → pausa (inclui lançamento do xdotool), ms: '
                  f'n={len(tempos)} mediana={statistics.median(tempos):.2f} '
                  f'p95={sorted(tempos)[max(0, int(len(tempos)*.95+.999)-1)]:.2f} '
                  f'máximo={max(tempos):.2f}; duplo Esc latched: OK')
            return 0
    except Exception as e:
        print(f'FAIL: bancada isolada falhou ({type(e).__name__}): {e}')
        return 2
    finally:
        if w is not None:
            os.close(w)
        os.close(r)
        encerrar(vigia)
        encerrar(x)


if __name__ == '__main__':
    raise SystemExit(main())
