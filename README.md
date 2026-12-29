# Simulador LiteStar III · Fase 2

**Solo para simulación. No usar para navegación aérea real.** La barra L7, el controlador y los mandos de cabina ocupan secciones propias en una ventana de Tkinter. La fuente de posición puede ser FlightGear o el panel de pruebas manual. [Manual LiteStar III, rev. A1](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide) · [Ficha del equipo](https://yorktonaircraft.com/pub/documents/gps/LiteStarIII_SpecSht.pdf)

## Instalación y ejecución en Debian

Desde una sesión gráfica de Debian, instala Python 3.10 o posterior con Tkinter. [Paquete `python3-tk`](https://packages.debian.org/stable/python/python3-tk)

```bash
sudo apt update
sudo apt install python3 python3-tk
```

Para ejecutar el simulador en modo manual, usa este comando desde su carpeta.

```bash
python3 main.py
```

## Conexión con FlightGear en Debian

Instala FlightGear y copia el protocolo desde la carpeta del proyecto. En los paquetes de Debian, `Protocol` está en `/usr/share/games/flightgear`. [Archivos del paquete de datos de FlightGear](https://packages.debian.org/bookworm/all/flightgear-data-base/filelist)

```bash
sudo apt install flightgear flightgear-data-base
sudo install -m 0644 litestar.xml /usr/share/games/flightgear/Protocol/litestar.xml
```

Inicia LiteStar en una terminal. También puedes elegir **FlightGear** en la aplicación si la abriste en modo manual.

```bash
python3 main.py --flightgear
```

En otra terminal, inicia FlightGear en modo ventana con la salida genérica a `127.0.0.1:5500`, a 10 Hz. El nombre del protocolo en la opción `--generic` va sin la extensión `.xml`. [Protocolo genérico de FlightGear](https://wiki.flightgear.org/Howto:Create_a_generic_protocol)

```bash
/usr/games/fgfs --fg-root=/usr/share/games/flightgear --disable-fullscreen \
  --generic=socket,out,10,127.0.0.1,5500,udp,litestar
```

Cuando el estado indique **Conectado**, configura el ancho y el patrón en Setup. En Guidance, pulsa **Swath Advance** desde la ventana de LiteStar al pasar por las posiciones A, B y, cuando corresponda, C. Cada marca toma la última posición vigente del avión simulado. Las luces y los campos se actualizan con la telemetría. **Manual** recupera el trabajo manual y **FlightGear** recupera el trabajo de esa fuente durante la sesión.

La ventana solicita permanecer encima. En X11, al seleccionar **FlightGear**, LiteStar indica al gestor de ventanas que conserve el foco de teclado en la otra aplicación. Los mandos siguen disponibles con el ratón. Selecciona **Manual** para volver a usar Tab y las flechas en LiteStar. El gestor de ventanas o compositor decide la superposición final, especialmente en pantalla completa. [Convenciones de foco de X11](https://xorg.freedesktop.org/archive/X11R7.6/doc/xorg-docs/specs/ICCCM/icccm.pdf#page=48)

### Lecturas y pérdida de datos

- **Esperando datos** indica que el socket escucha pero todavía no ha recibido una muestra válida. **Conectado** indica que hay una muestra vigente. Si pasan dos segundos sin una muestra nueva, se muestra **Desconectado** y `NO DATA` en Guidance, se apagan los LED y se deshabilitan los mandos que fijan posiciones. Setup sigue disponible y el trabajo se conserva. La recepción normal reanuda el guiado automáticamente. Si el puerto no pudo abrirse, corrige el error indicado y vuelve a seleccionar **FlightGear**.
- El indicador `AcftHdg` muestra el rumbo verdadero del morro. La aplicación muestra el rumbo y la trayectoria sobre el suelo por separado y calcula la corrección angular a partir de la trayectoria. Por debajo de `1 km/h`, la trayectoria se muestra como `—` y el guiado angular usa el rumbo. `Speed` muestra velocidad sobre el suelo en km/h y `GPS Alt` muestra la altitud sobre el nivel del mar en metros. [Propiedades de GPS en Debian](https://sources.debian.org/src/flightgear-data/1%3A2020.3.6%2Bdfsg-1/Protocol/foreflight-xgps.xml)
- `litestar.xml` envía latitud, longitud, altitud en pies, rumbo verdadero, trayectoria verdadera, velocidad en nudos y tiempo transcurrido de FlightGear. El receptor descarta datagramas inválidos, duplicados o fuera de orden. El cálculo horizontal proyecta latitud y longitud en un plano local este/norte sobre WGS84, fijado con la primera posición vigente del trabajo. La altitud se usa como lectura independiente. [Elipsoide WGS84](https://epsg.io/7030-ellipsoid)

## Setup y Guidance

En **Setup**, el nombre de la opción aparece en el extremo izquierdo de la barra y el valor en el derecho. **MENU** pasa a la opción siguiente. **SELECT ▲ / ▼** cambia el valor. **ENTER** confirma. Confirma `SWidth` y `Patrn` para pasar a **Guidance**. [Manual, capítulo 2](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide)

| Opción | Uso |
| --- | --- |
| `SWidth` | Ancho en metros. Empieza en `18.0`. Puedes ajustarlo a `30.0` u otro valor en incrementos de `0.1 m`. Mantén pulsado SELECT para recorrer el intervalo. |
| `Patrn` | Selección del patrón y, en Back-to-Back, de su lado. |
| `Dim` | `UseKnob` deja el brillo en el mando `DIM`. Desde `UseKnob`, SELECT ▼ entra en `100%`, con ajuste hasta `1%`. SELECT ▲ por encima de `100%` devuelve el control a `DIM`. |
| `Disp 1`–`Disp 4` | Campos de izquierda a derecha. Los valores iniciales son pasada, velocidad, rumbo y distancia lateral. `X-Track`, `GPS Alt` y `Dst2Mrk` están disponibles en los extremos. |
| `LBar` | Sensibilidad lateral. `Sens 3` empieza a encender LED a `3 ft` (`0.9144 m`). Un valor menor enciende antes las luces. |

En **Guidance**, la barra indica `A`, `B` y, en los patrones cerrados, `C`. **Swath Advance** guarda el punto solicitado. Una vez definido el patrón, el mismo botón selecciona la siguiente pasada en orden de vuelo y **Swath Decrement** vuelve a la anterior. **MENU** abre `Job`. `New Job` permite cambiar el ancho o el patrón. `Old Job` vuelve a pedir A con los ajustes del trabajo anterior. [Manual, capítulo 3](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide)

## Patrones

Las pasadas son paralelas a A–B. El ancho es la separación entre sus ejes. Los números de la tabla identifican las pasadas en el campo. El avance y el retroceso siguen el **orden de vuelo**, que puede saltar números. [Manual, pp. 20 y 26–32](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide)

| `Patrn` | Qué marcar | Orden de vuelo |
| --- | --- | --- |
| `BK_BK R` / `BK_BK L` | A–B en la primera pasada. | `1, 2, 3…` hacia el lado elegido. |
| `RC_TRK` | A–B en un extremo y C en el extremo opuesto. | Para ocho pasadas, `1, 8, 2, 5, 3, 6, 4, 7`. |
| `QK_RTRK` | A–B en un extremo y C en la pasada que se encuentra en el centro o inmediatamente después. | Con C en la pasada 5, `1, 5, 2, 6, 3, 7, 4, 8`. Luego sigue Back-to-Back desde la 9. |
| `RV_TRK` | A–B en el centro y C en un borde. | Con cuatro anchos entre A–B y C, `1, 6, 2, 7, 3, 8, 4, 9, 5`. La 6 está del lado de C. |
| `Squeeze` | A–B y C en bordes opuestos. | Para ocho pasadas, `1, 8, 2, 7, 3, 6, 4, 5`. |
| `Expand` | A–B en el centro. | Comienza `1, 2, 3…`. Desde la 2 alterna izquierda y derecha, alejándose del centro. |

`RC_TRK`, `RV_TRK` y `Squeeze` muestran `DONE` al avanzar después de la última pasada. `QK_RTRK` continúa sin ese aviso.

## Ejercicio manual

1. Selecciona **Manual** y abre **Panel de pruebas**. Deja este, norte y rumbo en cero. Para ajustes de un metro o un grado, enfoca el deslizador con Tab y usa las flechas.
2. En `SWidth` deja `18.0`. Pulsa **MENU** para llegar a `Patrn`. Deja `BK_BK R` y pulsa **ENTER**. La barra muestra `A`.
3. Pulsa **Swath Advance** para fijar A. Lleva **Norte** a `100 m` y pulsa **Swath Advance** para fijar B. La pasada `R1` queda centrada con **Este** en cero y **Rumbo** en `0°`.
4. Pulsa **Swath Advance** para ir a `R2`. La fila superior apunta hacia la derecha. La inferior muestra cómo girar para interceptar esa pasada en sentido recíproco. Lleva **Este** a `18 m` y **Rumbo** a `180°` para centrar la barra. **Swath Decrement** vuelve a `R1`.
5. Para probar `RC_TRK`, abre `New Job` con **MENU** y **ENTER**, conserva `18.0 m` y selecciónalo en `Patrn`. Fija A en `(este 0, norte 0)` y B en `(este 0, norte 100)`. Cuando aparezca `C`, llévalo a `(este 126, norte 100)` y pulsa **Swath Advance**. La primera pulsación posterior selecciona la pasada 8 y la siguiente selecciona la 2.

**Spray ON/OFF** registra el tramo simulado recorrido y enciende o apaga los dos LED azules. Si vuelves a activar Spray en una pasada previamente registrada, la fila superior parpadea hasta cambiar de pasada. El área se puede ver con `Hectare` en uno de los campos.

Con **Manual Mark**, pulsa una vez para abrir `Set Mark` y otra vez para guardar la posición. **ENTER** o **Swath Advance** cierra el menú. Para regresar a la marca, abre `RetMark` con **Manual Mark** y confirma con **ENTER** o **Swath Advance**. La barra muestra distancia y giro hacia la marca. Pulsa **ENTER** o **Swath Advance** otra vez para volver al patrón.

## Diferencias y detalles por verificar contra el equipo

- **Barra.** La fila superior tiene 21 posiciones, con diez LED rojos a la izquierda, diez verdes a la derecha y una posición central. La documentación identifica los dos LED azules de Spray y las señales centrales. Se usa una distribución simétrica de diez LED por lado en la fila inferior y una cadencia de parpadeo de 0,35 s por estado. La cantidad exacta de la fila inferior y la cadencia requieren verificación física. Los textos rojos usan una fuente monoespaciada de Tk. [Manual, pp. 6, 13 y 21–25](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide)
- **Rumbo y sensibilidad.** El manual explica las señales y el giro de 180°, pero no publica el algoritmo ni la tabla angular del LiteStar III. El simulador apunta a un punto de la pasada situado dos anchos por delante de la proyección perpendicular, usando el sentido de vuelo de esa pasada. `LBar` aplica un paso uniforme de tantos pies como indique `Sens`. El intervalo de 1 a 10 se toma de la documentación del L7 con LiteStar IV. [Manual LiteStar III, pp. 12–13 y 22–23](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide) · [Referencia de sensibilidad del L7](https://agrotec.etc.br/wp-content/uploads/2021/04/MANUAL-LITESTAR-IV.pdf#page=21)
- **Patrones.** Para convertir C a un eje, se redondea su distancia perpendicular al múltiplo de ancho más cercano, con empates hacia afuera. En Racetrack, cuando queda un eje central único se asigna a la mitad que comienza junto a A–B. El manual no define esas convenciones de redondeo y división. `Expand` inicia por la izquierda como en el ejemplo publicado. La guía menciona el otro sentido, pero no describe cómo seleccionarlo en este controlador. [Manual, pp. 26–32](https://manualzz.com/doc/7168123/satloc-litestar-iii-guidance-system-user-guide)
- **Datos y mandos.** `Time` muestra la hora local de Debian. Los campos de satélites y HDOP muestran `----`. En modo manual, la velocidad se introduce en el panel y la altitud no está disponible. Los trabajos existen durante la sesión. Spray acumula distancia recorrida por ancho y el regreso a una marca usa un rumbo directo. El destello de llegada a una marca y los menús y avisos de GPS/DGPS quedan fuera de esta fase.

## Código y pruebas

- `setup_menu.py` contiene la navegación de Setup, las opciones de visualización y los ajustes.
- `patterns.py` calcula la secuencia y los desplazamientos de cada patrón.
- `guidance.py` calcula la distancia perpendicular, el giro de interceptación y la cantidad de LED que corresponde a cada corrección.
- `device.py` coordina los modos, el trabajo activo, la marca y el registro de Spray.
- `flightgear.py` recibe y valida la telemetría UDP, vigila su vigencia y convierte las coordenadas a metros locales. `litestar.xml` define la salida de FlightGear.
- `lightbar.py` dibuja el banderillero y `main.py` conecta la ventana, el controlador, los mandos y el panel de pruebas.

Las pruebas se ejecutan sin una sesión gráfica. Además del guiado, el menú y los patrones, comprueban el protocolo, la recepción UDP, los estados de conexión, las marcas con posiciones proyectadas y la conversión WGS84, incluido el cruce del antimeridiano. La prueba con un socket real requiere que el entorno permita UDP en loopback.

```bash
python3 -m unittest discover -s tests -v
```
