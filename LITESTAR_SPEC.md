# Satloc LiteStar original · Referencia del simulador

El objetivo es practicar en FlightGear con una barra similar a la unidad del piloto. La identificación «software 2008» proviene del piloto y queda pendiente la versión exacta. Para futuras modificaciones, registrar la versión, la secuencia observada y, si se dispone de ella, una foto o video antes de atribuir un comportamiento al fabricante.

## Frente y fuentes

La fotografía de referencia muestra una caja negra horizontal con dos visores rojos en los extremos, dos líneas centrales de luces y ménsulas oscuras. La vista Tk reproduce su distribución mediante dibujo escalable y caracteres segmentados. Los soportes forman parte del dibujo. El texto amarillo sobre el equipo en la foto es un rótulo de la imagen. El piloto confirma MENU, SELECT y ENTER en su controlador. Su geometría, la división de SELECT en dos mitades y la posición del interruptor de práctica son provisionales. [Fotografía original](https://cafmustang.com/wp-content/uploads/2015/07/satloc1.jpg)

El relato de operación aérea identifica los dos visores como pasada y distancia lateral en una configuración habitual. Describe la fila superior como desplazamiento y la inferior como ángulo respecto a la trayectoria. El estudio de Tennessee describe ambas filas en una variante terrestre. Su figura 3.2 sirve de referencia histórica; la unidad aérea concreta requiere comprobación propia. [Relato y fotografía](https://cafmustang.com/2015/07/04/satloc/) · [Universidad de Tennessee, p. 19 impresa y fig. 3.2](https://trace.tennessee.edu/server/api/core/bitstreams/655de762-75a4-4e2d-a669-a08b37b60de3/content#page=30)

## Configuración y trabajo

La referencia funcional es la transcripción del manual aportada por el piloto. SELECT cambia la opción. ENTER avanza por patrón, ancho (§4.2), unidades (§4.3) y sensibilidad (§4.4). Sólo el último ENTER confirma los cuatro valores. MENU retrocede y, desde patrones, descarta la edición y vuelve a A o Select. MENU arriba en sensibilidad llega al diagnóstico reservado; MENU permite salir. Su contenido espera documentación.

El ancho se edita por centenas, decenas, unidades y décimas. MENU arriba recorre S1–S4. En S3 con 25.0, SELECT cambia el 5. Por defecto se usan 18 m (aproximadamente 60 pies). U1/Ft expresa distancia en pies, área en acres y velocidad en MPH. U2/NN usa metros, hectáreas y KPH. La geometría conserva el ancho físico al cambiar de unidad; sólo se redondea la lectura o el valor que el usuario vuelve a editar.

| Patrón | Comportamiento |
| --- | --- |
| P0 CL | A/B definen la línea 0. El GPS permite recorrer los ejes en cualquier orden. El registro de Spray identifica el eje geométrico. |
| P1 bb | A/B definen 0. Positivos a la derecha de A→B y negativos a la izquierda. SELECT invierte el sentido y ENTER cambia una línea. |
| P2 RT | A/B en 0, C en el extremo opuesto. Para C en 11 se recorren 0,11,1,6,2,7,3,8,4,9,5,10 y luego 12,13… Durante la búsqueda de C aparecen desvío y número del eje candidato. |
| P3 SO | Desde los extremos al centro. Para C en 10 se recorren 0,10,1,9,2,8,3,7,4,6,5 y luego 11,12… El signo cambia si C queda a la izquierda. |
| P4 RRT | Para C en 5 se recorren 0,5,−1,4,−2,3,−3,2,−4,1,−5 y luego 6,−6,7,−7… |
| P5 bb1 | El eje geométrico 0 muestra 1, sus vecinos muestran −2 y 2. La separación sigue siendo un ancho. |

Durante el trabajo manual el punto al final del número indica avance decreciente. MENU y SELECT reinician el lote y sus marcas. Se conserva el retorno a la marca independiente mediante F7. Ante telemetría vencida se suspende la guía hasta recibir posición válida; se conserva el trabajo. El protocolo UDP es de sólo recepción.

## Sensibilidad y convenciones pendientes de validación física

L1–L7 muestran 9ND, A,R9, RO 1, RO 2, FORE, SURV y DSAT. El ajuste de fábrica es L4. La fila superior usa directamente los 15 umbrales métricos de cada perfil, incluido cada límite exacto. La tabla transcrita está en `guidance.LED_THRESHOLDS`. La fila angular conserva su graduación anterior.

- P0 reutiliza la asignación al eje más próximo usada para ubicar C. Los empates se resuelven hacia afuera. El firmware podría usar histéresis. El aviso Spray conserva el criterio provisional de movimiento con Spray y salida de la línea. La superficie estima distancia por ancho. Falta verificar el criterio de cobertura completa.
- Para P2 con cantidad impar de líneas se mantiene la partición anterior del centro. Para P2–P4 se conserva 0 inmediatamente después de C y el primer ENTER selecciona el extremo. Falta verificar la actuación en los límites de la secuencia al retroceder.
- El lado iluminado, el encendido acumulativo, el centro, el color durante la espera de B y la cadencia de parpadeo conservan las convenciones visuales anteriores. Falta contrastarlos con el instrumento, además de la referencia angular con viento y la representación exacta de letras en siete segmentos.
- La migración de los antiguos BK_BK conserva P1. RC_TRK, Squeeze y RV_TRK se corresponden con P2, P3 y P4. Expand y QK_RTRK se abren como P1 por falta de equivalencia. La sensibilidad lineal anterior se reemplaza por L4. Los cambios se escriben al confirmar sensibilidad.
