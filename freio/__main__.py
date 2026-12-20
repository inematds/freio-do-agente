"""python3 -m freio --estado /caminho/privado {vigiar,status,retomar,check,hook}."""
import argparse
import json
import os
from pathlib import Path
import signal
import sys
import time

from .backends import Evdev, XInput
from .estado import Bloqueado, Guard, Interruptor


def vigiar(guard, backend, modo):
    # Colisão deve falhar SEM tocar estado ou iniciar outro backend.
    with guard.trava('vigia', exclusiva=True):
        sessao = None
        try:
            with backend as entrada:
                sessao = guard.iniciar(modo)
                interruptor = Interruptor()
                ultimo = time.monotonic()
                while True:
                    eventos = entrada.ler(.05)
                    acao = None
                    for tipo, instante in eventos:
                        nova = interruptor.evento(tipo, instante)
                        if acao != 'parar':
                            acao = nova
                    agora = time.monotonic()
                    if acao or agora - ultimo >= .25:
                        guard.atualizar(sessao, acao)
                        ultimo = agora
                    if acao == 'parar':
                        return 2
        finally:
            if sessao:
                # Preserva 'parado' em qualquer encerramento/erro.
                guard.atualizar(sessao, 'falha')


def hook(guard, entrada, confirmado=False):
    # Não lê nem registra argumentos além da validação estrutural.
    bruto = entrada.read(65537)
    if len(bruto) > 65536:
        raise Bloqueado('entrada do hook excessiva')
    try:
        pedido = json.loads(bruto)
        if (not isinstance(pedido, dict) or pedido.get('hook_event_name') != 'PreToolUse'
                or not isinstance(pedido.get('tool_name'), str) or not pedido['tool_name']
                or not isinstance(pedido.get('tool_input'), dict)):
            raise ValueError
    except (ValueError, TypeError) as e:
        raise Bloqueado('entrada PreToolUse inválida') from e
    guard.check(confirmado)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='Freio cooperativo local; estado sempre relido.')
    parser.add_argument('--estado', default=os.environ.get('FREIO_ESTADO',
        str(Path.home() / '.local/state/freio-do-agente')))
    sub = parser.add_subparsers(dest='cmd', required=True)
    vigia = sub.add_parser('vigiar')
    vigia.add_argument('--backend', choices=('xinput', 'evdev'), default='xinput')
    vigia.add_argument('--dispositivo', action='append', default=[])
    vigia.add_argument('--modo', choices=('seguro', 'solto'), default='seguro',
                       help='solto só flexibiliza confirmação; pausa/filtro continuam')
    sub.add_parser('status')
    sub.add_parser('retomar')
    for nome in ('check', 'hook'):
        p = sub.add_parser(nome)
        p.add_argument('--confirmado', action='store_true',
                       help='integrador confirma explicitamente esta ação; não vem de tool_input')
    args = parser.parse_args(argv)
    if not Path(args.estado).is_absolute():
        parser.error('--estado deve ser absoluto e compartilhado com consumidores')
    guard = Guard(args.estado)
    try:
        if args.cmd == 'vigiar':
            if args.backend == 'xinput' and args.dispositivo:
                raise Bloqueado('--dispositivo só se aplica ao evdev')
            backend = XInput() if args.backend == 'xinput' else Evdev(args.dispositivo)
            anteriores = {}
            def terminar(*_):
                raise KeyboardInterrupt
            try:
                for sig in (signal.SIGTERM, signal.SIGINT):
                    anteriores[sig] = signal.signal(sig, terminar)
                return vigiar(guard, backend, args.modo)
            finally:
                for sig, antigo in anteriores.items():
                    signal.signal(sig, antigo)
        if args.cmd == 'status':
            s = guard.ler()
            guard.fresco(s)
            print(json.dumps({'estado': s['estado'], 'modo': s['modo'], 'heartbeat': 'válido'}))
            return 0 if s['estado'] == 'armado' else 2
        if args.cmd == 'retomar':
            guard.retomar()
        elif args.cmd == 'check':
            guard.check(args.confirmado)
        else:
            return hook(guard, sys.stdin, args.confirmado)
        return 0
    except (Exception, KeyboardInterrupt):
        # Nem stderr do xinput nem exceções com conteúdo de janela/teclas vazam.
        print('Freio: bloqueado (estado, confirmação ou backend indisponível).', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
