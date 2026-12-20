# Playbook de implementação do Freio do Agente

Você constrói um vigia de atividade que oferece um sinal local para cada passo do agente. Ele fica ativo durante uma automação no Linux e pode ser encerrado com o processo ou com Esc duplo.

```mermaid
flowchart LR
    X[Entrada do operador] --> V[Vigia Linux]
    V --> E[Estado local com validade]
    E --> C[Checagem por passo]
    J[Janela gerenciada e política] --> C
    C --> A[Ação integrada]
    C --> P[Pausa, parada ou tarja]
```

## Antes de começar

Use Linux com Python 3.10+, X11, xinput, xmodmap e xdotool. Para integrar janelas, inclua wmctrl e xprop. A bancada usa Xvfb. As ferramentas e o kit são gratuitos (20/12/2026). Usamos a suíte com eventos fictícios e Xvfb com XTEST nesta máquina Linux. O método depende da cooperação do agente e dos sinais expostos por suas janelas.

## Árvore

```text
freio/
  __init__.py        Exporta Guard e Bloqueado
  __main__.py        Oferece vigia, status, retomada e hook
  estado.py          Guarda o estado atômico, o relógio e a parada
  backends.py        Lê eventos XI2 e evdev
  janelas.py         Identifica a janela e aplica regras de exclusão
  integracao.py      Checa cada passo ou devolve uma tarja em PNG
  escada.py          Seleciona rota pelo catálogo local
exemplos/
  claude-hook.json   Exemplo de configuração PreToolUse
  pretooluse.sh      Consulta o estado para Claude Code
  playwright_sync.py Exemplo síncrono de ação e captura
  politica.json      Nomes adicionais da lista de bloqueio
  rotas.json         Catálogo fictício de capacidades
tests/               Suíte unitária e integração com entradas simuladas
bancada/
  latencia_xvfb.py   Mede a pausa em um display virtual isolado
```

## 1. Copie o kit para um espaço vazio

**Quem faz** Você e o Git. Comece de uma pasta vazia e baixe o código:

```bash
mkdir freio-ensaio
cd freio-ensaio
git clone https://github.com/inematds/freio-do-agente kit
cd kit
python3 -m freio --help
```

**Conferência** Aparecem os comandos `vigiar`, `status`, `retomar`, `check` e `hook`. O núcleo de estado está em [estado.py](freio/estado.py). O contrato em `Guard.check` exige um estado fresco, armado e confirmado quando a sessão é SEGURO.

## 2. Monte a bancada e a política

**Quem faz** Você escolhe as regras. Python valida a entrada. Copie [politica.json](exemplos/politica.json) para o projeto que integra o agente e revise os nomes das suas janelas de teste. O código de [backends.py](freio/backends.py) transforma eventos em atividade ou Esc. [janelas.py](freio/janelas.py) só libera a identidade conhecida pelo integrador.

```bash
python3 -m unittest discover -v
python3 bancada/latencia_xvfb.py --amostras 20
```

**Conferência** 25 testes OK e uma linha de latência com `duplo Esc latched: OK`. O Xvfb tem seu próprio display.

## 3. Conecte o ponto de decisão

**Quem faz** Você ou seu agente de programação. Para adaptar um fluxo existente, use este pedido:

> Encontre o ponto em que meu agente dispara cada ação. Mostre como ele recebe o caminho de estado do Freio do Agente. Ligue a checagem antes de cada ação, seguindo `freio/integracao.py`. Para ações de janela, use o contexto e o vínculo da janela gerenciada. Inclua um teste em que a política recusa a janela antes de ler ou capturar e um teste em que o estado muda durante a ação. Não use meu desktop ou dados reais nesses testes.

**Conferência** `python3 -m unittest tests.test_integracao -v` → janela negada sem chamar a captura e pausa recusada pelo hook. Em `exemplos/playwright_sync.py`, o integrador confirma cada ação e conhece o vínculo da página. No exemplo de Claude Code, `exemplos/pretooluse.sh` mapeia falhas de execução para o código de bloqueio. O fluxo real só passa no modo SEGURO quando o integrador coletar e aplicar confirmação.

## 4. Selecione a rota de teste

**Quem faz** Você preenche disponibilidade e autorização. Python recomenda a primeira rota aplicável.

```bash
python3 -m freio.escada exemplos/rotas.json ler-relatorio
```

**Conferência** O resultado traz `"tipo": "cli"` e explica a recusa da API. Você pode usar o [mesmo catálogo](exemplos/rotas.json) em um fluxo maior. A rota ainda precisa da checagem apropriada antes de executar.

## Monitoramento

Inicie o vigia junto à sessão de teste do agente, no primeiro plano, como no [README](README.md). Para automação agendada, use uma unidade de usuário vinculada à sessão gráfica X11 com o mesmo caminho de estado no serviço e no consumidor. Supervisione pelo código de saída e por `python3 -m freio status`. O monitor retorna 2 ao parar ou falhar. Mantenha reinício manual depois de uma parada travada para que a unidade não crie uma nova sessão automaticamente. O kit mantém o estado local sem log de teclas, posição ou títulos.

## Quando der errado

- **A bancada diz timeout.** Veja a correção em [Falhas](FALHAS.md). O ensaio precisa de movimento relativo que apareça como evento bruto e um Xvfb isolado disponível.
- **A retomada dispara outra pausa.** Digite o comando em um terminal fora do display observado.
- **A janela veio sem identidade.** Confira o vínculo em uma janela de teste e deixe o bloqueio ativo até corrigir a integração.
- **O sinal expirou.** Veja se o vigia encerrou ou se a sessão gráfica mudou. Inicie um vigia para a sessão revisada e passe o caminho ao agente.

## Próximo passo

Adapte um comando reversível e só então inclua mais passos. Separe sessões independentes por diretório de estado e escreva a regra de janela com dados fictícios antes de abrir a automação real.
