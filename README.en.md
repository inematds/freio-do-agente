# Freio do Agente

[![Freio do Agente](guia/assets/banner-en.jpg)](https://inematds.github.io/freio-do-agente/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## What it is

Put a pause between your input and the agent’s next click. The kit includes a mouse and keyboard watcher, a window filter, and a way to choose an automation route. You connect these pieces to the agent you already use. Start in a Linux test environment running X11.

[Guide and roadmap](https://inematds.github.io/freio-do-agente/guia/en/) · [Build from scratch](PLAYBOOK.en.md) · [Code and tests](freio/)

All three views are available. The guide lays out the roadmap, the playbook walks through the implementation, and this repository contains the kit.

🎬 A video is in production for the INEMA channels.

## Start with the demo

The [guide](https://inematds.github.io/freio-do-agente/guia/en/#jeitos) has three scenes you can explore without installing the kit. To use the kit with an agent, download the code from this repository and run the local tests first. The kit is open source and free, with no API keys required.

> Read the README and the playbook. Once I give you the go-ahead, download the kit into a test folder and run the suite without touching my desktop. Show me where my agent would check the brake before taking a step. Wait for my go-ahead before monitoring my environment or changing the configuration.

## How much it costs

The guide and the kit are free, and the pause check runs on your Linux system with no API key and no usage fees. You only need to already have the AI agent you want to pause. If it's a paid agent, the plan you already use applies: check the price on the official website.

- **🧠 AI:** Reads the README and the playbook, runs the tests with your OK, and shows you where to connect the pause check. This uses up your agent's plan limit.
- **⚙️ Software, no AI:** Mouse and keyboard monitor, a check on every step, window filter, route selection, and tests. Everything runs on your computer, without using any AI.

## What’s in the kit

This kit helps you pause your agent’s next step on Linux with your mouse or keyboard and decide when it resumes. Here’s what you get:

**Main components**

- **[Mouse and keyboard monitor](freio/backends.py)**: signals a pause when you move the mouse, click, or press a key. Press Esc twice in quick succession to trigger a locked stop.
- **[Terminal controls for the brake](freio/__main__.py)**: lets you start the monitor, check its status, and resume after a pause, all from the terminal.
- **[Brake signal with a short expiration](freio/estado.py)**: stores the brake signal without recording which keys you press. The check blocks the step if the signal is missing or expired.
- **[Step checks and screenshot masking](freio/integracao.py)**: checks the brake before and after each connected step and replaces any blocked screenshot with a masked image.
- **[Window filter](freio/janelas.py)**: blocks windows that match listed terms such as “password,” “bank,” and “incognito,” or that don’t provide enough information to identify them.
- **[Route priority](freio/escada.py)**: identifies the first available route in order of priority, starting with an authorized direct connection (API), followed by a local terminal command, an agent connector (MCP), and finally the browser interface. It doesn’t execute the task.

**What’s included**

- **[Agent integration examples](exemplos)**: shows how to connect the brake to Claude Code and Playwright, a tool for controlling the browser.
- **[Window filter rules template](exemplos/politica.json)**: includes additional terms for flagging windows to block and a sample exception you can adapt.
- **[Route catalog template](exemplos/rotas.json)**: includes a sample catalog of available routes for a fictional task that you can replace with your own.
- **[Implementation playbook](PLAYBOOK.en.md)**: walks you through setup in four steps, with checks, a ready-to-use prompt for your AI, and troubleshooting help.
- **[Automated tests](tests)**: tests the pause, locked stop, window filter, and route selection with simulated events, without monitoring your screen.
- **[Timing benchmark](bancada/latencia_xvfb.py)**: measures how long it takes to pause and tests pressing Esc twice on a virtual display without moving your mouse.

## Technical setup

- The kit uses Python 3.10+ on Linux and requires no third-party Python packages. Basic tests use synthetic events.
- On X11, use `xinput` and `xmodmap` for input. The filter uses `xdotool` and `wmctrl`, and gets metadata from `xprop` when needed. The window must provide enough information to identify it and must match the window you integrated.
- The isolated test harness also uses Xvfb. It injects input into the virtual display without moving your physical mouse.
- The `evdev` alternative opens only the specified devices, in read-only mode. Your user account needs access to the selected devices. The kit runs without root on X11 and never changes system permissions.
- On Wayland, X11 monitoring may be limited to XWayland. Detecting native Wayland windows is outside the scope of this implementation. Direct device access, when authorized by the system, provides input events only. Wayland and physical peripherals have yet to be benchmarked in this project.

## What each component does

| Component | Contract |
|---|---|
| Watcher | Mouse movement, a click, or a keypress signals a pause. Two separate presses of Esc within 0.8 s latch the stop state. |
| State | A local file updated atomically. If the file is missing or invalid, or if the state has expired, the integration blocks the agent. |
| SEGURO mode | The default. Each step requires explicit confirmation, which the integration validates. |
| SOLTO mode | Available when explicitly selected by the operator. Pause and stop still apply, and steps that use the window filter remain subject to it. |
| Window filter and capture | Check the managed window’s identity and its title or class against the rules. If a capture is denied, the kit returns a synthetic PNG with a blocking banner. |
| Route selector | Chooses from the operator’s catalog in this order: authorized API → CLI → MCP → browser. It makes the choice locally without executing any route. |

The brake is cooperative. Each integration must check the state before taking actions or capturing screenshots. A click that has already been sent can still take effect. X11 may also deliver simulated input or input generated by the agent itself, which can trigger a pause. The title and class are clues reported by the application. Some private windows provide no useful name, and a tab’s contents can change. Configure the rules in a test profile and use only fictitious data for validation.

## The process from start to finish

| Step | Who does it | How to verify |
|---|---|---|
| 1. Clone the kit and enter its directory | You | `git clone https://github.com/inematds/freio-do-agente && cd freio-do-agente` |
| 2. Run the tests without capturing the desktop | Python | `python3 -m unittest discover -v` → 25 tests, OK |
| 3. Reproduce the benchmark on an isolated display | Python + Xvfb | `python3 bancada/latencia_xvfb.py --amostras 20` → latency measured and double Esc verified |
| 4. Look up an example route | Python | `python3 -m freio.escada exemplos/rotas.json ler-relatorio` → CLI because the API lacks authorization for this purpose |
| 5. Connect the test agent | You | Use the shared state directory and the adapter below. Verify that the agent blocks the next step while paused. |

### Set up the kit in an X11 test session

In the control terminal, create a new private directory for each session and share the same absolute path with your agent.

```bash
export FREIO_ESTADO="$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/freio-do-agente.XXXXXXXX")"
printf '%s\n' "$FREIO_ESTADO"
python3 -m freio vigiar
```

Use the displayed path in the terminal that launches the agent or in the process that launches Claude Code. Check the state with `python3 -m freio --estado /displayed/path status`. Move the mouse or press a key. The state changes from `armado` to `pausado`. Resume with `python3 -m freio --estado /displayed/path retomar` from a control terminal outside the monitored graphical session, such as an authorized SSH connection. Typing on the monitored desktop may trigger another pause. After a latched stop or a failure, review the cause, start a watcher with a new state directory, and pass the new path to the consumer.

The read-only alternative uses `python3 -m freio vigiar --backend evdev --dispositivo /dev/input/eventN --dispositivo /dev/input/eventM` with the actual paths to the mouse and keyboard devices under the operator’s control. To test without reading physical devices, use the Xvfb test harness.

### Connect to Playwright and Claude Code

- **Synchronous Playwright.** See [the example](exemplos/playwright_sync.py). Call `passo` for each action, supplying the X11 context and the association between the page and the managed window. The integration must validate that association and confirm which target it controls, even when multiple tabs are open. Pass in the [example policy](exemplos/politica.json) or add the known names from your environment. The capture returns PNG bytes. If blocked, it returns a locally generated image with a blocking banner before reading the window.
- **Claude Code.** The [example JSON](exemplos/claude-hook.json) and [command](exemplos/pretooluse.sh) show how to use `PreToolUse` from the kit’s root directory. Export `FREIO_ESTADO` before starting Claude. Copy the example into a disposable project and adjust the execution path if the module is outside that project’s root. The example approves no calls in SEGURO mode. In this mode, the integration that collects the operator’s confirmation must run the check for each action with explicit confirmation. Use `python3 -m freio vigiar --modo solto` only for a test where you have chosen to skip that confirmation. The example hook checks for pause and stop. Apply the window filter to browser actions in the adapter.
- **Stop and expiration.** Consumers check the state before the next step. The signal expires after 1.5 s without an update. Actions already in progress may have taken effect.

## Benchmark on this machine

On **December 20, 2026**, the benchmark ran 20 relative XTEST pointer movements on a virtual Xvfb server. The timing includes starting xdotool, receiving the event in xinput, and observing the paused state. The median was **8.71 ms**, the 95th percentile was **11.67 ms**, and the maximum was **12.75 ms**. The same run verified that two simulated Esc presses latch the stop and that `retomar` refuses to resume. The benchmark excluded physical mouse input, Wayland, and cancellation of in-progress actions.

## Technical references

[Linux input events](https://www.kernel.org/doc/html/v4.18/input/event-codes.html) · [Playwright screenshots](https://playwright.dev/python/docs/screenshots) · [Claude Code hooks](https://code.claude.com/docs/en/hooks)