# Freio do Agente Implementation Playbook

Build an activity monitor that provides a local signal for each step the agent takes. The monitor runs throughout a Linux automation session and can be stopped by ending its process or pressing Esc twice.

```mermaid
flowchart LR
    X[Operator input] --> V[Linux monitor]
    V --> E[Local state with an expiration time]
    E --> C[Per-step check]
    J[Managed window and policy] --> C
    C --> A[Integrated action]
    C --> P[Pause, stop, or redaction]
```

## Before you start

Use Linux with Python 3.10+, X11, xinput, xmodmap, and xdotool. For window integration, also install wmctrl and xprop. The test bench uses Xvfb. The tools and kit are free (20/12/2026). We ran the test suite with simulated events and used Xvfb with XTEST on this Linux machine. The method relies on the agent’s cooperation and the signals its windows expose.

## Directory tree

```text
freio/
  __init__.py        Exports Guard and Bloqueado
  __main__.py        Provides monitoring, status, resume, and hook commands
  estado.py          Manages atomic state, timing, and stop state
  backends.py        Reads XI2 and evdev events
  janelas.py         Identifies the window and applies exclusion rules
  integracao.py      Checks each step or returns a redaction as a PNG
  escada.py          Selects a route from the local catalog
exemplos/
  claude-hook.json   Example PreToolUse configuration
  pretooluse.sh      Checks state for Claude Code
  playwright_sync.py Synchronous action and capture example
  politica.json      Additional blocklist names
  rotas.json         Sample capability catalog
tests/               Unit and integration tests with simulated inputs
bancada/
  latencia_xvfb.py   Measures pause latency on an isolated virtual display
```

## 1. Copy the kit into an empty workspace

**Who does this** You and Git. Start in an empty directory and download the code.

```bash
mkdir freio-ensaio
cd freio-ensaio
git clone https://github.com/inematds/freio-do-agente kit
cd kit
python3 -m freio --help
```

**What to check** The help output lists `vigiar`, `status`, `retomar`, `check`, and `hook`. The core state logic is in [estado.py](freio/estado.py). In SEGURO mode, `Guard.check` requires the state to be fresh, armed, and confirmed.

## 2. Set up the test bench and policy

**Who does this** You choose the rules. Python validates the input. Copy [politica.json](exemplos/politica.json) into the project that integrates with the agent and review the names of your test windows. The code in [backends.py](freio/backends.py) interprets events as activity or Esc presses. [janelas.py](freio/janelas.py) only allows the window identity known to the integration.

```bash
python3 -m unittest discover -v
python3 bancada/latencia_xvfb.py --amostras 20
```

**What to check** All 25 tests pass, and the latency output includes `duplo Esc latched: OK`. Xvfb runs on its own display.

## 3. Connect the decision point

**Who does this** You or your coding agent. To adapt an existing workflow, use this prompt.

> Find where my agent initiates each action. Show how it receives the Freio do Agente state path. Add the check before each action, following `freio/integracao.py`. For window actions, use the managed window’s context and binding. Include a test where the policy rejects the window before any read or capture, and a test where the state changes during the action. Use simulated inputs for these tests and keep them isolated from my desktop and real data.

**What to check** Run `python3 -m unittest tests.test_integracao -v`. The window is denied without invoking capture, and the hook denies the action while the session is paused. In `exemplos/playwright_sync.py`, the integration confirms each action and knows which window the page is bound to. In the Claude Code example, `exemplos/pretooluse.sh` maps execution failures to the blocking exit code. In the live workflow, SEGURO mode allows actions only when the integration obtains and applies confirmation.

## 4. Select the test route

**Who does this** You specify availability and authorization. Python recommends the first applicable route.

```bash
python3 -m freio.escada exemplos/rotas.json ler-relatorio
```

**What to check** The result includes `"tipo": "cli"` and explains why the API route was rejected. You can use the [same catalog](exemplos/rotas.json) in a larger workflow. Run the appropriate check before executing the route.

## Monitoring

Start the monitor in the foreground alongside the agent’s test session, as shown in the [README](README.en.md). For scheduled automation, use a user service tied to the X11 graphical session and configure the service and the consumer with the same state path. Monitor the exit code and use `python3 -m freio status`. The monitor returns 2 when it stops or fails. Require a manual restart after a latched stop to prevent the service from automatically starting a new session. The kit keeps state local and leaves keystrokes, pointer position, and window titles out of its logs.

## Troubleshooting

- **The test bench reports a timeout.** See the fix in [Known failures](FALHAS.md). The test needs relative movement that appears as a raw event and an available, isolated Xvfb instance.
- **Resuming triggers another pause.** Enter the command in a terminal outside the monitored display.
- **The window has no identity.** Check the binding with a test window and keep blocking enabled until you fix the integration.
- **The signal expired.** Check whether the monitor exited or the graphical session changed. Start a monitor for the updated session and pass its state path to the agent.

## Next step

Adapt one reversible command before adding more steps. Give each independent session its own state directory, and write the window rule using sample data before running the live automation.