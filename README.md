# sway-zona

Fija una región de la pantalla **una sola vez** y captúrala tantas veces como
quieras, con una sola tecla o automáticamente cada vez que su contenido cambie.
Pensado para sway (Wayland): clases, slides, vídeos, dashboards, chats…

Un marco tenue marca la zona. No roba el foco, deja pasar los clics y se
dibuja **por fuera** de la región, así que nunca sale en la captura.

## Manual rápido

| Atajo | Qué hace |
|---|---|
| **Mod + Alt + S** | Captura la zona. La primera vez te deja elegirla (arrastrar con el ratón). |
| **Mod + Alt + A** | Modo **auto**: captura sola cada vez que la zona cambia. Púlsalo otra vez para parar. |
| **Mod + Alt + R** | Cambia la zona. (`Esc` mientras eliges = conservar la anterior.) |
| **Mod + Alt + Q** | Sale del modo zona: quita el marco y para el auto. |

Es la misma tecla `S` que ya usas para capturar (`Mod + Shift + S`), con `Alt`
en vez de `Shift`.

### Lo que verás

- **Esquinas blancas** alrededor de la zona: el modo zona está activo.
- **Parpadeo verde**: se acaba de tomar una captura.
- **Esquinas rojas**: el modo auto está vigilando la zona.

### Dónde van las capturas

Cada captura se **copia al portapapeles** (pégala con `Ctrl + V` donde quieras)
y además se guarda en `~/Pictures/zona/zona-AAAAMMDD-HHMMSS-mmm.png`, para que
no pierdas las anteriores si capturas varias seguidas.

### Flujo típico

1. `Mod + Alt + S` → arrastra sobre la zona que te interesa (p. ej. la slide del profesor).
2. `Mod + Alt + S` cada vez que quieras una foto de esa zona…
3. …o `Mod + Alt + A` y olvídate: cada slide nueva se captura sola.
4. `Mod + Alt + Q` cuando termines.

### Cómo decide el modo auto

Mira la zona unas 2–3 veces por segundo a media resolución. Captura cuando el
contenido **cambia y luego se queda quieto**, así no guarda fotos a mitad de un
scroll o de una animación. Ignora cambios minúsculos como el cursor de texto
parpadeando. El puntero del ratón nunca cuenta (no sale en las capturas).

## Instalación

Dependencias (Arch):

```sh
sudo pacman -S --needed grim slurp wl-clipboard libnotify gtk-layer-shell \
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

## Ajustes

| Variable | Por defecto | Para qué |
|---|---|---|
| `ZONA_DIR` | `~/Pictures/zona` | Carpeta donde se guardan las capturas |
| `ZONA_STATE` | `$XDG_RUNTIME_DIR/zona` | Estado interno (zona actual, PIDs) |

La sensibilidad del modo auto (`INTERVAL`, `PIX_DIFF`, `MIN_FRAC`, `MIN_PIX`)
está al principio de `bin/zona-vigia`.

## Uso desde terminal

```sh
zona          # capturar (o elegir zona si no hay)
zona set      # elegir / cambiar zona
zona auto     # activar / desactivar el modo auto
zona off      # salir
```

## Cómo está hecho

- `bin/zona` — lógica: estado, selección con `slurp`, captura con `grim` + `wl-copy`.
- `bin/zona-marco` — el marco: superficie *layer-shell* en la capa overlay, sin
  teclado y con región de entrada vacía (los clics la atraviesan).
- `bin/zona-vigia` — el modo auto: compara muestras y llama a `zona shot`.

Tests del detector (no necesitan Wayland):

```sh
python3 tests/test_vigia.py
```

## Licencia

MIT
