"""Catálogo declarativo, sem import de rede/subprocess nem execução de rotas."""
from dataclasses import dataclass

ORDEM = ('api', 'cli', 'mcp', 'navegador')


@dataclass(frozen=True)
class Rota:
    tipo: str
    nome: str
    disponivel: bool = False
    autorizada: bool = False


def recomendar(catalogo):
    """Disponibilidade/autorização são fatos fornecidos pelo operador.

    Autorizar a API é específico à finalidade deste catálogo; credencial não
    conta como autorização. Recomendar nunca executa nem testa disponibilidade.
    """
    rotas = tuple(catalogo)
    if any(type(r) is not Rota or r.tipo not in ORDEM or not r.nome
           or type(r.disponivel) is not bool or type(r.autorizada) is not bool for r in rotas):
        raise ValueError('catálogo inválido')
    recusadas = []
    for tipo in ORDEM:
        for rota in rotas:
            if rota.tipo != tipo:
                continue
            if not rota.disponivel:
                recusadas.append((rota.nome, 'indisponível'))
            elif tipo == 'api' and not rota.autorizada:
                recusadas.append((rota.nome, 'API sem autorização explícita para esta finalidade'))
            else:
                return rota, tuple(recusadas)
    raise ValueError('nenhum caminho disponível e permitido')


def main():
    import argparse
    import json
    from pathlib import Path
    import sys

    cli = argparse.ArgumentParser(description='Indica uma rota local cadastrada para a tarefa.')
    cli.add_argument('catalogo', type=Path)
    cli.add_argument('tarefa')
    args = cli.parse_args()
    try:
        tarefas = json.loads(args.catalogo.read_text(encoding='utf-8'))
        escolhida, recusadas = recomendar(Rota(**r) for r in tarefas[args.tarefa])
    except (OSError, ValueError, KeyError, TypeError) as erro:
        print(f'Nenhuma rota selecionada: {erro}', file=sys.stderr)
        return 2
    print(json.dumps({'tipo': escolhida.tipo, 'nome': escolhida.nome,
                      'recusadas': recusadas}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
