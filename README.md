# Satloc LiteStar · Simulador para FlightGear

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
