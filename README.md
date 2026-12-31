# Satloc LiteStar · Simulador para FlightGear y FSX Steam

Banderillero de práctica inspirado en el Satloc LiteStar original. Muestra el desvío lateral en el visor izquierdo y el número de línea en el derecho. Uso exclusivo en simulación. La referencia del frente y las aproximaciones de guiado están en [LITESTAR_SPEC.md](LITESTAR_SPEC.md).

## Arranque

En Debian se necesitan Python 3.10 o posterior y `python3-tk`. Desde la carpeta del proyecto:

```bash
python3 main.py
```

**F12** muestra u oculta el panel de prueba. Allí podés mover el avión manual, elegir la fuente y consultar el estado de conexión. Para usar FlightGear, copiá el protocolo una vez en su carpeta de datos (ruta del paquete Debian):

```bash
sudo install -m 0644 litestar.xml /usr/share/games/flightgear/Protocol/litestar.xml
python3 main.py --flightgear
```

En otra terminal, o como argumento adicional de tu lanzador habitual de FlightGear:

```bash
fgfs --generic=socket,out,10,127.0.0.1,5500,udp,litestar
```

## Primera práctica

1. En la primera puesta en marcha aparece `P 1 / bb`. Usá SELECT para elegir P0–P5 y ENTER para pasar al ancho.
2. MENU arriba elige una de las cuatro cifras y SELECT cambia su valor. ENTER pasa a unidades. Elegí `Ft` o `NN` y pulsá ENTER para configurar la sensibilidad. ENTER en L1–L7 guarda todo y vuelve a trabajo. MENU retrocede; salir desde patrones descarta las ediciones.
3. Fijá A y B con ENTER o F5 en dos posiciones diferentes. P2, P3 y P4 también solicitan C. En manual, F12 permite mover el avión.
4. En P1, A–B es la línea 0. ENTER pasa a 1. SELECT invierte el avance y enciende el punto a la derecha del número. ENTER vuelve a 0 y otro ENTER selecciona −1. P0 selecciona la línea por posición GPS.
5. Spray ON/OFF o F8/F9 controlan el registro de aplicación. F7 conserva la función de marca independiente. Durante el trabajo, MENU seguido de SELECT inicia otro lote. Desde la espera de A o la pantalla Select, MENU abre la configuración.
6. Los ajustes confirmados quedan en `~/.config/litestar/settings.json` o bajo `XDG_CONFIG_HOME`.

## Joystick y teclado

En Debian/X11 los mandos F5–F9 se leen aunque FlightGear tenga el foco. Las teclas también llegan a FlightGear: elegí teclas libres en tu configuración. Para F12 usá el foco de la ventana del banderillero. El joystick Linux usa `/dev/input/js0`. Por defecto sus botones 0, 1 y 2 corresponden a avance, retroceso y marca. El botón 3 actúa como interruptor mantenido de Spray (presionado ON, liberado OFF).

Para personalizar, creá `~/.config/litestar/controls.json` y reiniciá. Cada mapa suministrado reemplaza su mapa predeterminado. Los nombres de teclas son símbolos X11. Ejemplo con dos botones separados para Spray:

```json
{
  "keys": {"F5":"advance", "F6":"decrement", "F7":"mark", "F8":"spray_on", "F9":"spray_off"},
  "joystick": "/dev/input/js0",
  "buttons": {"0":"advance", "1":"decrement", "2":"mark", "3":"spray_on", "4":"spray_off"}
}
```

También se admiten `spray_switch` (contacto mantenido) y `spray_toggle` (pulsador alternante). La captura global de teclado requiere una sesión X11. El joystick se lee directamente con los permisos del usuario.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

La prueba gráfica necesita una sesión Tk accesible y la de UDP real necesita acceso a loopback. La suite indica si alguna se omite.

## Windows 11 y FSX Steam Edition

1. Instalá FSX Steam y extraé el ZIP completo de GitHub en una carpeta local.
2. Ejecutá **instalar_windows.bat**. Requiere Internet para instalar Python 3.12 x86 con Tk en `%LOCALAPPDATA%\LiteStar\Python312-x86`. Busca el redistribuible SimConnect FSX-XPACK en las bibliotecas de Steam. Si lo solicita, seleccioná la ruta que contiene `fsx.exe` y aceptá la elevación del instalador MSI.
3. Ejecutá **iniciar_fsx.bat** y cargá un vuelo en FSX Steam. El orden de arranque es indistinto. El lanzador comprueba la carga de la DLL y sus funciones antes de abrir el instrumento. F12 muestra el selector **Manual / FlightGear / FSX Steam** y el estado. En Windows los atajos de teclado requieren foco en el banderillero.

El adaptador usa el cliente nativo x86 con identidad de ensamblado 10.0.61259.0 y el MSI incluido en `SDK\Core Utilities Kit\SimConnect SDK\LegacyInterfaces\FSX-XPACK`. La prueba de carga funciona con FSX cerrado. [Instalación de SimConnect legado en FSX Steam](https://support.justflight.com/support/solutions/articles/17000073774-aircraft-not-appearing-correctly-in-fsx-se-install-legacy-simconnect)

### Comprobación pendiente en Windows con FSX abierto

- Iniciá primero LiteStar y luego un vuelo. En F12 verificá que FSX Steam pase a **Conectado**. Compará altura, velocidad sobre el suelo, rumbo verdadero y trayectoria con el simulador.
- Marcá A y B en posiciones distintas y comprobá el desvío al alejarte de la línea. Cerrá FSX en vuelo y verificá **Desconectado**, **NO DATA** en guiado y que el área no aumente. Volvé a abrir el vuelo y comprobá que recupere datos sin reiniciar LiteStar.
- Alterná Manual, FlightGear y FSX Steam. Comprobá que las escalas respondan en Manual y que al regresar a FSX se reciba la posición actual.

## Scripts para Debian

En Debian 12 o posterior ejecutá `./instalar_debian.sh` y luego `./iniciar_flightgear.sh`. Iniciá FlightGear con el argumento UDP indicado en **Arranque**. El protocolo y el puerto siguen siendo los mismos. Manual y FlightGear funcionan sin instalar SimConnect. Ambos transportes detectan dos segundos sin muestras válidas.
