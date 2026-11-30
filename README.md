# sway-zona

Enmarca una región de un escritorio de sway y deja una **"línea en vivo"**:
cada vez que su contenido cambia, se captura sola. Las capturas no pisan tu
portapapeles normal: se pegan con su propia tecla.

Pensado para clases, slides, vídeos, dashboards, chats…

## Manual rápido

| Atajo | Qué hace |
|---|---|
| **Mod + Alt + S** | Enmarca una región (arrastrar) y la empieza a vigilar. Con una zona ya activa: captura al momento. |
| **Mod + Alt + V** | Pega la última captura de zona en la ventana enfocada. Tu `Ctrl+C` / `Ctrl+V` no se tocan. |
| **Mod + Alt + Q** | Cierra: quita el marco y deja de vigilar. |

### Paso a paso

1. **`Mod + Alt + S`** y arrastra con el ratón sobre lo que te interesa (p. ej.
   la slide del profesor). Aparece un marco con esquinas rojas: la zona está
   activa y **ya tiene su primera captura**.
2. Sigue con lo tuyo. Cada vez que el contenido de la zona cambia, se vuelve a
   capturar sola (el marco parpadea en verde). Tu `Ctrl+C` / `Ctrl+V` normal
   sigue funcionando como siempre.
3. Pon el cursor donde quieras la imagen (tus apuntes, un chat…) y pulsa
   **`Mod + Alt + V`**: se pega la última captura de la zona.
4. Cuando termines, **`Mod + Alt + Q`**.

`Mod + Alt + V` pega en apps que aceptan imágenes con `Ctrl+V` (navegador,
LibreOffice, Obsidian, chats…). En una terminal no pega nada: las terminales
no aceptan imágenes.

### Dos portapapeles

| | Dónde va | Cómo se pega |
|---|---|---|
| Lo que copias tú (`Ctrl+C`) | portapapeles normal | `Ctrl+V` |
| Capturas automáticas de zona | "línea" de zona | `Mod + Alt + V` |
| Captura manual (`Mod + Alt + S` con zona activa) | ambos | cualquiera de los dos |

`Mod + Alt + V` pone la imagen en el portapapeles, pulsa `Ctrl+V` por ti y
1,5 s después restaura lo que tenías copiado (`ZONA_PASTE_HOLD` cambia ese
tiempo). Sin `wtype` instalado no puede pulsar `Ctrl+V`: deja la imagen lista
8 s para que pulses `Ctrl+V` tú, y luego restaura igual.

Si en alguna app no pega, mira `$XDG_RUNTIME_DIR/zona-paste.log`: registra en
qué ventana se intentó y cuándo la app leyó la imagen.

Todas las capturas se guardan además en `~/Pictures/zona/`.

### Ajustar la zona con el ratón

Arrastra cualquiera de las **4 esquinas** del marco para agrandar o achicar la
zona. Al pasar el ratón por una esquina, el cursor cambia y la esquina se
resalta; al soltar, la zona nueva queda guardada, se toma una captura con el
tamaño nuevo y la vigilancia sigue con ella. Fuera de las esquinas, el marco deja pasar todos los clics.

### La zona pertenece a su escritorio

Si enmarcas algo en el escritorio 2 y te vas al 1, el marco desaparece del 1
(solo se ve en su escritorio) pero **la vigilancia sigue**: si la zona está
sobre una sola ventana (lo normal: un navegador, una VM, un panel de
monitoreo), zona captura *esa ventana* aunque no esté a la vista, y recorta tu
zona. `Mod + Alt + V` pega lo último desde cualquier escritorio.

Si la zona abarca varias ventanas (o la ventana se cierra), se captura la
pantalla, y eso solo es posible con el escritorio a la vista: al volver al 2
se retoma, y si la zona cambió mientras no estabas, se captura en cuanto la
ves quieta.

### Lo que verás

- **Esquinas rojas** alrededor de la zona: está vigilando.
- **Parpadeo verde**: se acaba de tomar una captura.
- **`* Zona:2`** en la barra de estado: hay una zona activa (en el escritorio 2),
  útil cuando estás en otro escritorio. Ver [Indicador en la barra](#indicador-en-la-barra).

El marco no roba el foco, deja pasar los clics y se dibuja **por fuera** de la
región, así que nunca sale en la captura.

### Cómo decide cuándo capturar

Mira la zona unas 2–3 veces por segundo a resolución completa. Captura al
activarla y al terminar de redimensionarla; después, cuando el contenido
**cambia y luego se queda quieto**, así no guarda fotos a mitad de un
scroll o de una animación. Basta con que cambie **un número**, aunque la zona
sea grande (sirve para paneles de monitoreo). Ignora cambios de unos pocos
píxeles, y si algo parpadea (un cursor), lo captura como mucho una vez: un
estado igual a una de las dos últimas capturas no se repite. El puntero del ratón nunca cuenta (no sale en las capturas).

## Instalación

Dependencias (Arch):

```sh
sudo pacman -S --needed grim slurp wl-clipboard libnotify wtype gtk-layer-shell \
    python-gobject python-cairo python-numpy python-pillow
```

Luego:

```sh
git clone https://github.com/anycodef/sway-zona.git
cd sway-zona
./install.sh
```

`install.sh` enlaza los scripts en `~/.local/bin`, copia `sway/zona.conf` a
`~/.config/sway/`, añade el `include` a tu config (guardando una copia en
`config.bak-zona`) y recarga sway. Si tu config ya tiene atajos de zona, no la
toca. Puedes cambiar las teclas en `~/.config/sway/zona.conf`.

Si falta `gtk-layer-shell`, las capturas funcionan pero no hay marco; al
activar la zona verás una notificación avisándolo.

### Indicador en la barra

Para una barra de `status_command` hecha en bash, añade esto (0 forks):

```bash
get_zona() {
	local d=${XDG_RUNTIME_DIR:-/tmp}/zona ws=""
	[ -s "$d/geom" ] || return
	read -r ws < "$d/ws" 2>/dev/null
	printf '* Zona:%s | ' "${ws:-on}"
}
```

y pon `$(get_zona)` al principio de la línea que imprimes. Para que aparezca y
desaparezca al instante (sin esperar al siguiente tick), haz que el `sleep` del
bucle sea interrumpible:

```bash
trap 'kill "$sleep_pid" 2>/dev/null' USR1
while true; do
	# ...
	sleep 10 & sleep_pid=$!
	wait "$sleep_pid"
done
```

`zona` manda `SIGUSR1` a los procesos llamados `status.sh` (cámbialo con
`ZONA_BAR_PROC`), **solo** si capturan esa señal, así que nunca mata una barra
que no lo maneje.

## Ajustes

| Variable | Por defecto | Para qué |
|---|---|---|
| `ZONA_DIR` | `~/Pictures/zona` | Carpeta donde se guardan las capturas |
| `ZONA_STATE` | `$XDG_RUNTIME_DIR/zona` | Estado interno (zona, escritorio, PIDs, última captura) |
| `ZONA_BAR_PROC` | `status.sh` | Nombre del proceso de la barra a refrescar |
| `ZONA_PASTE_HOLD` | `1.5` | Segundos que la imagen sigue en el portapapeles tras `Mod+Alt+V` |

La sensibilidad de la vigilancia (`INTERVAL`, `PIX_DIFF`, `MIN_PIX`)
está al principio de `bin/zona-vigia`.

## Uso desde terminal

```sh
zona          # activar (o capturar al momento si ya hay zona)
zona paste    # pegar la última captura de zona
zona off      # cerrar
zona set      # cambiar la zona sin cerrar
zona auto     # pausar / reanudar la vigilancia
zona shot     # captura de "línea" (la que usa el vigía)
```

## Cómo está hecho

- `bin/zona` — lógica: estado, selección con `slurp`, captura con `grim`,
  pegado con `wl-copy` + `wtype` y restauración del portapapeles.
- `bin/zona-marco` — el marco: superficie *layer-shell* en la capa overlay que
  cubre la pantalla, sin teclado y con región de entrada limitada a los 4
  tiradores de las esquinas (el resto de clics la atraviesan). Al soltar un
  tirador escribe la zona nueva en `STATE/geom`. Se suscribe a los eventos de
  escritorio de sway y solo se muestra en el suyo.
- `bin/zona_grab.py` — obtiene la imagen de la zona: captura la ventana que
  hay debajo con `grim -T` (funciona en escritorios ocultos) y recorta, o
  captura la región de pantalla con `grim -g` si no hay una sola ventana.
- `bin/zona-vigia` — la vigilancia: compara muestras y llama a `zona shot`.

Tests del detector (no necesitan Wayland):

```sh
python3 tests/test_vigia.py
```

## Licencia

MIT
