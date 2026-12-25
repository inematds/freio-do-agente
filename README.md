# Freio do Agente

[![Freio do Agente](guia/assets/banner.jpg)](https://inematds.github.io/freio-do-agente/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## O que é

Você põe uma pausa entre a sua mão e o próximo clique do agente. O kit reúne um vigia de mouse e teclado, um filtro de janelas e um roteiro de escolha da automação. Você liga essas peças ao agente que já usa. Comece em um ambiente de teste com Linux e X11.

[Guia e trilha](https://inematds.github.io/freio-do-agente/guia/) · [Construir do zero](PLAYBOOK.md) · [Código e testes](freio/)

As três visões estão disponíveis. O guia traz a trilha, o playbook mostra a implementação e este repositório traz o kit.

🎬 Vídeo: em produção para os canais INEMA.

## Comece pela demonstração

O [guia](https://inematds.github.io/freio-do-agente/guia/#jeitos) tem três cenas que você pode explorar sem instalar o kit. Para usar em um agente, baixe o código deste repositório e primeiro rode os testes locais. O kit é aberto, gratuito e dispensa chaves de API.

> Leia o README e o playbook. Com meu sim, baixe o kit em uma pasta de teste e rode a suíte sem tocar no meu desktop. Mostre onde os passos do meu agente consultariam o freio. Aguarde meu sim antes de monitorar meu ambiente ou mudar a configuração.

## Quanto custa

O guia e o kit são gratuitos, e o freio roda no seu Linux sem chave de API e sem cobrança por uso. Você só precisa já ter o agente de IA que quer pausar. Se ele for pago, vale o plano que você já usa: confira o preço no site oficial.

- **🧠 IA:** Lê o README e o playbook, roda os testes com o seu sim e mostra onde ligar o freio. Isso gasta o limite do plano do seu agente.
- **⚙️ Programa, sem IA:** Vigia de mouse e teclado, checagem de cada passo, filtro de janelas, escolha de rota e testes. Tudo roda no computador, sem gastar IA.

## O que vem no kit

Este kit serve para você pausar o próximo passo do seu agente no Linux com o mouse ou o teclado e decidir quando ele continua. Para isso, você recebe:

**As peças principais**

- **[Vigia de mouse e teclado](freio/backends.py)**: sinaliza pausa quando você mexe no mouse, clica ou tecla; Esc duas vezes seguidas trava a parada.
- **[Painel de comandos do freio](freio/__main__.py)**: liga o vigia, mostra o estado e retoma depois da pausa, tudo pelo terminal.
- **[Estado com validade curta](freio/estado.py)**: guarda o sinal do freio sem registrar teclas; se ele falta ou vence, a checagem recusa o passo.
- **[Checagem por passo e foto coberta](freio/integracao.py)**: confere o freio antes e depois de cada passo ligado a ele e troca a captura recusada por uma tarja.
- **[Filtro de janelas](freio/janelas.py)**: recusa janelas com termos da lista, como “password”, “banco” e “incógnito”, ou sem identificação suficiente.
- **[Escada de escolha da automação](freio/escada.py)**: indica a primeira opção disponível, nesta ordem: API autorizada, comando local, MCP (conector) e navegador. Não executa nada.

**O que vem junto**

- **[Exemplos de ligação com o agente](exemplos)**: mostra como ligar o freio ao Claude Code e ao Playwright, ferramenta que controla o navegador.
- **[Modelo de regras de janelas](exemplos/politica.json)**: traz termos extras de janelas a recusar e um exemplo de exceção, para você adaptar.
- **[Modelo de catálogo de caminhos](exemplos/rotas.json)**: traz um catálogo fictício com os caminhos possíveis de uma tarefa, para você trocar pelos seus.
- **[Playbook de implementação](PLAYBOOK.md)**: explica a montagem em quatro etapas, com conferências, um pedido pronto para a sua IA e ajuda para erros.
- **[Testes automáticos](tests)**: confere pausa, parada, filtro e escolha de caminho com eventos fictícios, sem vigiar sua tela.
- **[Bancada de medição](bancada/latencia_xvfb.py)**: mede o tempo até a pausa e testa o Esc duplo em uma tela virtual, sem mover o seu mouse.

## Instalação técnica

- O kit usa Python 3.10+ no Linux, sem pacotes Python externos. Testes básicos usam eventos fictícios.
- No X11, use `xinput` e `xmodmap` para entrada. O filtro usa `xdotool` e `wmctrl`, com metadados via `xprop` quando necessário. A janela precisa oferecer identidade suficiente e corresponder à janela que você integrou.
- A bancada isolada usa também Xvfb. Ela injeta entrada na tela virtual sem mover seu mouse real.
- A alternativa `evdev` abre apenas os dispositivos informados e só em leitura. Seu usuário precisa de acesso aos dispositivos selecionados. O kit roda sem root no X11 e jamais altera permissões do sistema.
- No Wayland, a observação X11 pode se limitar ao XWayland e a detecção de janelas nativas fica fora desta implementação. O acesso direto a dispositivos, quando autorizado pelo sistema, só fornece os eventos. Wayland e periféricos físicos seguem sem medição neste projeto.

## O que cada peça faz

| Peça | Contrato |
|---|---|
| Vigia | Movimento, clique ou tecla sinalizam pausa. Dois toques separados em Esc em até 0,8 s travam o estado. |
| Estado | Arquivo local atualizado atomicamente. Se faltar, for inválido ou estiver vencido, o agente integrado recebe bloqueio. |
| Modo SEGURO | Padrão. Cada passo recebe uma confirmação explícita, validada pela integração. |
| Modo SOLTO | Disponível por escolha explícita do operador. Mantém a pausa, a parada e o filtro de janelas dos passos que usam o filtro. |
| Filtro e captura | Comparam a identidade gerenciada e o título ou classe com as regras. Uma captura recusada devolve PNG sintético com tarja. |
| Escada | Seleciona, do catálogo do operador, API autorizada → CLI → MCP → navegador. A escolha é local e nenhuma rota é executada. |

O freio é cooperativo. Cada integração precisa consultar o estado antes de ações e capturas. Um clique já enviado pode surtir efeito. X11 também pode entregar entrada simulada ou gerada pelo próprio agente e isso pode causar pausa. Título e classe são pistas que o aplicativo anuncia. Algumas janelas privadas não exibem um nome útil e o conteúdo de uma aba pode mudar. Configure as regras em um perfil de teste e use somente dados fictícios ao validar.

## O processo, do início ao fim

| Passo | Quem faz | Como conferir |
|---|---|---|
| 1. Baixe e entre no kit | Você | `git clone https://github.com/inematds/freio-do-agente && cd freio-do-agente` |
| 2. Rode os testes sem capturar o desktop | Python | `python3 -m unittest discover -v` → 25 testes, OK |
| 3. Reproduza a medição com uma tela isolada | Python + Xvfb | `python3 bancada/latencia_xvfb.py --amostras 20` → latência e Esc duplo confirmados |
| 4. Consulte uma rota de exemplo | Python | `python3 -m freio.escada exemplos/rotas.json ler-relatorio` → CLI, com API indisponível para a finalidade por falta de autorização |
| 5. Conecte o agente de teste | Você | Use o diretório de estado compartilhado e o adaptador abaixo. Confira que o próximo passo recusa quando pausado. |

### Ligar em uma sessão X11 de teste

No terminal de controle, crie uma pasta privada nova por sessão e compartilhe o mesmo caminho absoluto com o seu agente:

```bash
export FREIO_ESTADO="$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/freio-do-agente.XXXXXXXX")"
printf '%s\n' "$FREIO_ESTADO"
python3 -m freio vigiar
```

Use o caminho exibido no terminal que inicia o agente ou no processo que inicia o Claude Code. Consulte com `python3 -m freio --estado /caminho/exibido status`. Mova o mouse ou pressione uma tecla. O estado passa de `armado` para `pausado`. Retome com `python3 -m freio --estado /caminho/exibido retomar` a partir de um terminal de controle fora da sessão gráfica observada, por exemplo, uma conexão SSH autorizada. Digitar no desktop observado pode provocar outra pausa. Uma parada travada ou falha exige revisar o motivo e iniciar um vigia com nova pasta de estado, repassando o caminho ao consumidor.

A alternativa só leitura usa `python3 -m freio vigiar --backend evdev --dispositivo /dev/input/eventN --dispositivo /dev/input/eventM` com caminhos reais de mouse e teclado sob controle do operador. Para testar sem leitura de dispositivos físicos, use a bancada Xvfb.

### Ligar a Playwright e Claude Code

- **Playwright síncrono.** Veja [o exemplo](exemplos/playwright_sync.py). Conecte `passo` por ação, fornecendo contexto X11 e vínculo da página com a janela gerenciada. A validação de vínculo vem do integrador. Ela precisa confirmar o alvo controlado, inclusive se ele usar várias abas. Passe a política de [exemplo](exemplos/politica.json) ou acrescente os nomes conhecidos do seu ambiente. A captura devolve bytes de PNG. Em bloqueio devolve a tarja gerada localmente antes de ler a janela.
- **Claude Code.** O [JSON de exemplo](exemplos/claude-hook.json) e o [comando](exemplos/pretooluse.sh) ilustram `PreToolUse` na raiz deste kit, com a variável `FREIO_ESTADO` exportada antes de iniciar o Claude. Copie para um projeto descartável e ajuste o caminho de execução caso o módulo fique fora da raiz dele. O exemplo não aprova nenhuma chamada no modo SEGURO. Nesse modo, a integração que coleta a confirmação do operador precisa invocar a checagem por ação com confirmação explícita. Use `python3 -m freio vigiar --modo solto` somente para o teste em que você optou por dispensar essa confirmação. O hook de exemplo consulta a pausa e a parada. Instrumente ações de navegador com o filtro no adaptador.
- **Parada e expiração.** Os consumidores verificam o estado antes do próximo passo. Sem atualização, o sinal expira em 1,5 s. O resultado de ações em curso pode já ter sido aplicado.

## Medição nesta máquina

Em **20/12/2026**, 20 movimentos relativos XTEST em um servidor virtual Xvfb. O tempo inclui iniciar o xdotool, receber o evento no xinput e observar o estado pausado. Mediana **8,71 ms**, percentil 95 **11,67 ms**, máximo **12,75 ms**. A mesma rodada confirmou que dois toques simulados em Esc acionam a parada e que `retomar` a recusa. Mouse físico, Wayland e cancelamento de ação em andamento ficaram fora da medição.

## Referências técnicas

[Eventos de entrada no Linux](https://www.kernel.org/doc/html/v4.18/input/event-codes.html) · [Captura no Playwright](https://playwright.dev/python/docs/screenshots) · [Hooks do Claude Code](https://code.claude.com/docs/en/hooks)
