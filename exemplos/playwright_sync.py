"""Sem import/dependência Playwright: receba page sync já criada pelo integrador."""
from freio import Guard
from freio.integracao import EscopoPage, captura, passo
from freio.janelas import X11Contexto


def executar(page, pasta_estado, window_id, pid, verificar_vinculo):
    guard = Guard(pasta_estado)

    contexto = X11Contexto()
    escopo = EscopoPage(window_id, pid, page, verificar_vinculo)

    @passo(guard, confirmado=True, contexto=contexto, escopo=escopo)
    def consultar():
        return page.locator('h1').inner_text(timeout=1000)

    titulo = consultar()
    png = captura(guard, contexto, escopo, confirmado=True)
    return titulo, png
