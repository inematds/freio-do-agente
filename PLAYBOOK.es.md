# Playbook de implementación de Freio do Agente

Vas a construir un monitor de actividad que proporciona una señal local para cada paso del agente. Permanece activo durante una automatización en Linux y se puede cerrar junto con el proceso o presionando Esc dos veces.

```mermaid
flowchart LR
    X[Entrada del operador] --> V[Monitor de Linux]
    V --> E[Estado local con vigencia]
    E --> C[Verificación por paso]
    J[Ventana administrada y política] --> C
    C --> A[Acción integrada]
    C --> P[Pausa, detención o imagen enmascarada]
```

## Antes de empezar

Usa Linux con Python 3.10+, X11, xinput, xmodmap y xdotool. Para integrar ventanas, incluye wmctrl y xprop. El banco de pruebas usa Xvfb. Las herramientas y el kit son gratuitos (20/12/2026). En esta máquina Linux usamos la suite con eventos ficticios y Xvfb con XTEST. El método depende de la cooperación del agente y de las señales que exponen sus ventanas.

## Árbol

```text
freio/
  __init__.py        Exporta Guard y Bloqueado
  __main__.py        Ofrece monitoreo, estado, reanudación y hook
  estado.py          Guarda el estado atómico, el reloj y la detención
  backends.py        Lee eventos XI2 y evdev
  janelas.py         Identifica la ventana y aplica reglas de exclusión
  integracao.py      Verifica cada paso o devuelve una imagen enmascarada en PNG
  escada.py          Selecciona una ruta del catálogo local
exemplos/
  claude-hook.json   Ejemplo de configuración de PreToolUse
  pretooluse.sh      Consulta el estado para Claude Code
  playwright_sync.py Ejemplo síncrono de acción y captura
  politica.json      Nombres adicionales de la lista de bloqueo
  rotas.json         Catálogo ficticio de capacidades
tests/               Suite de pruebas unitarias y de integración con entradas simuladas
bancada/
  latencia_xvfb.py   Mide la pausa en una pantalla virtual aislada
```

## 1. Copia el kit a un espacio vacío

**Quién lo hace** Tú y Git. Empieza en una carpeta vacía y descarga el código:

```bash
mkdir freio-ensaio
cd freio-ensaio
git clone https://github.com/inematds/freio-do-agente kit
cd kit
python3 -m freio --help
```

**Verificación** Aparecen los comandos `vigiar`, `status`, `retomar`, `check` y `hook`. El núcleo que gestiona el estado está en [estado.py](freio/estado.py). El contrato de `Guard.check` exige que el estado esté vigente, armado y confirmado cuando la sesión está en modo SEGURO.

## 2. Configura el banco de pruebas y la política

**Quién lo hace** Tú eliges las reglas. Python valida la entrada. Copia [politica.json](exemplos/politica.json) al proyecto que integra el agente y revisa los nombres de tus ventanas de prueba. El código de [backends.py](freio/backends.py) interpreta los eventos como actividad o como pulsaciones de Esc. [janelas.py](freio/janelas.py) solo autoriza la identidad que conoce el integrador.

```bash
python3 -m unittest discover -v
python3 bancada/latencia_xvfb.py --amostras 20
```

**Verificación** 25 pruebas OK y una línea de latencia con `duplo Esc latched: OK`. Xvfb tiene su propia pantalla.

## 3. Conecta el punto de decisión

**Quién lo hace** Tú o tu agente de programación. Para adaptar un flujo existente, usa esta instrucción:

> Encuentra el punto en el que mi agente dispara cada acción. Muestra cómo recibe la ruta del estado de Freio do Agente. Agrega la verificación antes de cada acción siguiendo `freio/integracao.py`. Para las acciones sobre ventanas, usa el contexto y el vínculo de la ventana administrada. Incluye una prueba en la que la política rechace la ventana antes de leerla o capturarla y otra en la que el estado cambie durante la acción. No uses mi escritorio ni datos reales en esas pruebas.

**Verificación** `python3 -m unittest tests.test_integracao -v` → se deniega el acceso a la ventana sin invocar la captura y el hook rechaza la operación durante la pausa. En `exemplos/playwright_sync.py`, el integrador confirma cada acción y conoce el vínculo de la página. En el ejemplo de Claude Code, `exemplos/pretooluse.sh` convierte los errores de ejecución en el código de bloqueo. En modo SEGURO, el flujo real solo puede avanzar cuando el integrador obtiene y aplica la confirmación.

## 4. Selecciona la ruta de prueba

**Quién lo hace** Tú completas los datos de disponibilidad y autorización. Python recomienda la primera ruta aplicable.

```bash
python3 -m freio.escada exemplos/rotas.json ler-relatorio
```

**Verificación** El resultado muestra `"tipo": "cli"` y explica por qué se descarta la API. Puedes usar el [mismo catálogo](exemplos/rotas.json) en un flujo más amplio. La ruta todavía requiere la verificación correspondiente antes de ejecutarse.

## Monitoreo

Inicia el monitor en primer plano junto con la sesión de prueba del agente, como se muestra en el [README](README.es.md). Para automatizaciones programadas, usa una unidad de usuario vinculada a la sesión gráfica X11 con la misma ruta de estado en el servicio y en el consumidor. Supervisa el monitor con el código de salida y con `python3 -m freio status`. El monitor devuelve 2 cuando se detiene o falla. Mantén el reinicio manual después de una detención que queda bloqueada para evitar que la unidad cree automáticamente una sesión nueva. El kit mantiene el estado local sin registrar teclas, posiciones ni títulos.

## Cuando algo falle

- **El banco de pruebas indica timeout.** Consulta la corrección en [Fallas](FALHAS.md). La prueba requiere un movimiento relativo que aparezca como evento sin procesar y una instancia aislada de Xvfb disponible.
- **La reanudación dispara otra pausa.** Escribe el comando en una terminal fuera de la pantalla monitoreada.
- **La ventana no tiene identidad.** Verifica el vínculo en una ventana de prueba y mantén el bloqueo activo hasta corregir la integración.
- **La señal caducó.** Comprueba si el monitor se cerró o si cambió la sesión gráfica. Inicia un monitor para la sesión que acabas de verificar y pásale la ruta al agente.

## Siguiente paso

Adapta un comando reversible y luego agrega más pasos. Usa un directorio de estado distinto para cada sesión independiente y escribe la regla de ventana con datos ficticios antes de iniciar la automatización real.