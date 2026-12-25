# Freio do Agente

[![Freio do Agente](guia/assets/banner-es.jpg)](https://inematds.github.io/freio-do-agente/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## Qué es

Pones una pausa entre tu mano y el próximo clic del agente. El kit reúne un monitor del mouse y el teclado, un filtro de ventanas y un procedimiento para elegir la automatización. Conecta estas piezas al agente que ya usas. Empieza en un entorno de prueba con Linux y X11.

[Guía y ruta de aprendizaje](https://inematds.github.io/freio-do-agente/guia/es/) · [Construir desde cero](PLAYBOOK.es.md) · [Código y pruebas](freio/)

Las tres perspectivas están disponibles. La guía presenta la ruta de aprendizaje, el playbook muestra la implementación y este repositorio contiene el kit.

🎬 Video en producción para los canales de INEMA.

## Empieza por la demostración

La [guía](https://inematds.github.io/freio-do-agente/guia/es/#jeitos) tiene tres escenas que puedes explorar sin instalar el kit. Para usarlo con un agente, descarga el código de este repositorio y ejecuta primero las pruebas locales. El kit es abierto, gratuito y no requiere claves de API.

> Lee el README y el playbook. Cuando te dé mi aprobación, descarga el kit en una carpeta de prueba y ejecuta la suite sin tocar mi escritorio. Muéstrame en qué pasos mi agente consultaría el freno. Espera mi aprobación antes de monitorear mi entorno o cambiar la configuración.

## Cuánto cuesta

La guía y el kit son gratuitos, y el freno funciona en tu Linux sin clave de API y sin cobro por uso. Solo necesitas tener ya el agente de IA que quieres pausar. Si es de pago, aplica el plan que ya usas: revisa el precio en el sitio oficial.

- **🧠 IA:** Lee el README y el playbook, ejecuta las pruebas con tu sí y te muestra dónde conectar el freno. Esto consume el límite del plan de tu agente.
- **⚙️ Programa, sin IA:** Monitor de mouse y teclado, verificación de cada paso, filtro de ventanas, elección de ruta y pruebas. Todo funciona en la computadora, sin gastar IA.

## Qué incluye el kit

Este kit te ayuda a pausar el siguiente paso de tu agente en Linux con el mouse o el teclado y a decidir cuándo puede continuar. Para eso, recibes lo siguiente:

**Las piezas principales**

- **[Monitor de mouse y teclado](freio/backends.py)**: le indica al agente que haga una pausa cuando mueves el mouse, haces clic o presionas una tecla. Si presionas Esc dos veces seguidas, se activa la parada con bloqueo.
- **[Controles del freno](freio/__main__.py)**: activa el monitor, muestra el estado del freno y te permite reanudar la tarea después de una pausa desde la terminal.
- **[Estado con vigencia breve](freio/estado.py)**: guarda la señal del freno sin registrar qué teclas presionaste. Si la señal falta o caduca, la comprobación rechaza el paso.
- **[Comprobación por paso e imagen censurada](freio/integracao.py)**: comprueba el estado del freno antes y después de cada paso conectado al kit y sustituye la captura rechazada por una imagen censurada.
- **[Filtro de ventanas](freio/janelas.py)**: bloquea las acciones sobre ventanas que coinciden con términos de la lista, como «password», «banco» e «incógnito», o que no se pueden identificar con suficiente información.
- **[Orden de las rutas de automatización](freio/escada.py)**: indica la primera opción disponible en este orden: conexión directa por API autorizada, comando local en la terminal, conector del agente (MCP) y navegador. No ejecuta ninguna acción.

**Qué más incluye el kit**

- **[Ejemplos de integración con el agente](exemplos)**: muestra cómo conectar el freno a Claude Code y a Playwright, una herramienta que controla el navegador.
- **[Plantilla de reglas para ventanas](exemplos/politica.json)**: incluye términos adicionales para identificar ventanas que quieres bloquear y un ejemplo de excepción que puedes adaptar.
- **[Plantilla del catálogo de rutas](exemplos/rotas.json)**: incluye un catálogo ficticio con las posibles rutas de una tarea para que las reemplaces por las tuyas.
- **[Playbook de implementación](PLAYBOOK.es.md)**: explica cómo integrar las piezas en cuatro pasos, con comprobaciones, una instrucción lista para darle a tu IA y ayuda para resolver errores.
- **[Pruebas automatizadas](tests)**: comprueba la pausa, la parada con bloqueo, el filtro de ventanas y la elección de la ruta con eventos ficticios, sin vigilar tu pantalla.
- **[Banco de pruebas de respuesta](bancada/latencia_xvfb.py)**: mide cuánto tarda en activarse la pausa y comprueba qué pasa al presionar Esc dos veces en una pantalla virtual, sin mover tu mouse.

## Instalación técnica

- El kit usa Python 3.10+ en Linux, sin paquetes externos de Python. Las pruebas básicas usan eventos ficticios.
- En X11, usa `xinput` y `xmodmap` para la entrada. El filtro usa `xdotool` y `wmctrl`, con metadatos obtenidos mediante `xprop` cuando hace falta. La ventana debe proporcionar datos suficientes para identificarla y coincidir con la que integraste.
- El entorno de pruebas aislado también usa Xvfb. Inyecta eventos de entrada en la pantalla virtual sin mover tu mouse real.
- La alternativa `evdev` abre únicamente los dispositivos indicados y en modo de solo lectura. Tu usuario necesita acceso a los dispositivos seleccionados. El kit se ejecuta sin root en X11 y nunca cambia los permisos del sistema.
- En Wayland, el monitoreo de X11 puede limitarse a XWayland y la detección de ventanas nativas queda fuera de esta implementación. El acceso directo a los dispositivos, cuando el sistema lo autoriza, solo proporciona los eventos. Wayland y los periféricos físicos siguen sin medirse en este proyecto.

## Qué hace cada pieza

| Pieza | Contrato |
|---|---|
| Monitor | Un movimiento, un clic o una pulsación activan la pausa. Dos pulsaciones separadas de Esc en un máximo de 0,8 s bloquean el estado. |
| Estado | Archivo local que se actualiza de forma atómica. Si falta, es inválido o caducó, el agente integrado recibe una señal de bloqueo. |
| Modo SEGURO | Predeterminado. Cada paso recibe una confirmación explícita que valida la integración. |
| Modo SOLTO | Disponible por elección explícita del operador. Mantiene la pausa, la detención y el filtro de ventanas en los pasos que usan el filtro. |
| Filtro y captura | Comparan la identidad gestionada y el título o la clase con las reglas. Si se rechaza una captura, devuelven un PNG sintético con una franja. |
| Escalera | Selecciona del catálogo del operador en este orden, API autorizada → CLI → MCP → navegador. La selección es local y ninguna ruta se ejecuta. |

El freno es cooperativo. Cada integración debe consultar el estado antes de realizar acciones o capturas. Un clic que ya se envió puede surtir efecto. X11 también puede entregar eventos de entrada simulados o generados por el propio agente, lo que puede activar la pausa. El título y la clase son datos que anuncia la aplicación y sirven como pistas. Algunas ventanas privadas carecen de un nombre que permita identificarlas y el contenido de una pestaña puede cambiar. Configura las reglas en un perfil de prueba y usa únicamente datos ficticios para validarlas.

## El proceso, de principio a fin

| Paso | Quién lo hace | Cómo verificarlo |
|---|---|---|
| 1. Descarga el kit y entra en su carpeta | Tú | `git clone https://github.com/inematds/freio-do-agente && cd freio-do-agente` |
| 2. Ejecuta las pruebas sin capturar el escritorio | Python | `python3 -m unittest discover -v` → 25 pruebas, OK |
| 3. Reproduce la medición con una pantalla aislada | Python + Xvfb | `python3 bancada/latencia_xvfb.py --amostras 20` → latencia y doble pulsación de Esc confirmadas |
| 4. Consulta una ruta de ejemplo | Python | `python3 -m freio.escada exemplos/rotas.json ler-relatorio` → CLI, con la API indisponible para ese fin por falta de autorización |
| 5. Conecta el agente de prueba | Tú | Usa el directorio de estado compartido y el adaptador que se indica a continuación. Verifica que el agente rechace el próximo paso cuando esté en pausa. |

### Activar el freno en una sesión de prueba con X11

Desde la terminal de control, crea una carpeta privada nueva para cada sesión y comparte la misma ruta absoluta con tu agente.

```bash
export FREIO_ESTADO="$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/freio-do-agente.XXXXXXXX")"
printf '%s\n' "$FREIO_ESTADO"
python3 -m freio vigiar
```

Usa la ruta que se muestra en la terminal desde la que inicias el agente o en el proceso que inicia Claude Code. Consulta el estado con `python3 -m freio --estado /ruta/mostrada status`. Mueve el mouse o presiona una tecla. El estado pasa de `armado` a `pausado`. Reanuda con `python3 -m freio --estado /ruta/mostrada retomar` desde una terminal de control fuera de la sesión gráfica monitoreada, por ejemplo, mediante una conexión SSH autorizada. Escribir en el escritorio monitoreado puede activar otra pausa. Si la detención quedó bloqueada o se produjo una falla, revisa el motivo, inicia un monitor con una nueva carpeta de estado y pasa esa ruta al consumidor.

La alternativa de solo lectura usa `python3 -m freio vigiar --backend evdev --dispositivo /dev/input/eventN --dispositivo /dev/input/eventM` con las rutas reales del mouse y el teclado bajo el control del operador. Para probar sin leer dispositivos físicos, usa el entorno de pruebas con Xvfb.

### Conectar el freno a Playwright y Claude Code

- **Playwright síncrono.** Consulta [el ejemplo](exemplos/playwright_sync.py). Usa `passo` para cada acción y proporciona el contexto X11 y el vínculo entre la página y la ventana gestionada. La validación del vínculo está a cargo de quien integra el kit. Debe confirmar qué objetivo controla, incluso si usa varias pestañas. Pasa la política de [ejemplo](exemplos/politica.json) o agrega los nombres conocidos de tu entorno. La captura devuelve los bytes de un PNG. Si se bloquea, devuelve la franja generada localmente antes de leer la ventana.
- **Claude Code.** El [JSON de ejemplo](exemplos/claude-hook.json) y el [comando](exemplos/pretooluse.sh) muestran cómo usar `PreToolUse` en la raíz de este kit, con la variable `FREIO_ESTADO` exportada antes de iniciar Claude. Cópialos a un proyecto desechable y ajusta la ruta de ejecución si el módulo queda fuera de la raíz de ese proyecto. El ejemplo no aprueba ninguna llamada en el modo SEGURO. En ese modo, la integración que obtiene la confirmación del operador debe llamar a la verificación para cada acción con la confirmación explícita. Usa `python3 -m freio vigiar --modo solto` únicamente para la prueba en la que decidiste prescindir de esa confirmación. El hook de ejemplo consulta si hay una pausa o una detención activa. Aplica el filtro del adaptador a las acciones del navegador.
- **Detención y caducidad.** Los consumidores verifican el estado antes del próximo paso. Si no se actualiza, la señal caduca en 1,5 s. Las acciones en curso pueden haber surtido efecto.

## Medición en esta máquina

El **20/12/2026** se realizaron 20 movimientos relativos con XTEST en un servidor virtual Xvfb. El tiempo incluye iniciar xdotool, recibir el evento en xinput y detectar el estado de pausa. La mediana fue de **8,71 ms**, el percentil 95 fue de **11,67 ms** y el máximo fue de **12,75 ms**. La misma ronda confirmó que dos pulsaciones simuladas de Esc activan la detención y que `retomar` rechaza la reanudación. El mouse físico, Wayland y la cancelación de acciones en curso quedaron fuera de la medición.

## Referencias técnicas

[Eventos de entrada en Linux](https://www.kernel.org/doc/html/v4.18/input/event-codes.html) · [Capturas en Playwright](https://playwright.dev/python/docs/screenshots) · [Hooks de Claude Code](https://code.claude.com/docs/en/hooks)