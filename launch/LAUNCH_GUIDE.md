# Guía de lanzamiento

Dos lanzamientos, uno detrás de otro, desde las mismas cuentas:

1. **Keycap Gambit**: del 5 al 26 de enero de 2027. Textos en [`keycap-gambit/kit/`](keycap-gambit/kit/).
2. **repo-herald** (terminal y web): desde el 2 de febrero de 2027. Textos en [`repo-herald/kit/`](repo-herald/kit/).

Keycap Gambit va primero porque es lo más vistoso, y así repo-herald podrá contar un caso real.
Entre el 20 de diciembre y el 4 de enero hay poca gente: mejor no gastar ahí ningún anuncio.

Todas las horas de esta guía son de España peninsular. Dentro del kit están en UTC (una hora menos en invierno).
También puedes importar `kit/launch.ics` en tu calendario.

## 1. Antes del 5 de enero

### Cuentas

- **Reddit**: participa unos días antes, comentando de verdad en r/commandline, r/learntyping y r/roguelites.
  Una cuenta que solo se anuncia acaba filtrada.
- **Hacker News**: crea la cuenta ya si no la tienes. A las cuentas nuevas les pueden limitar Show HN.
- **Lemmy**: con una cuenta en cualquier servidor puedes publicar en todos.

### Los textos

- Léelos y **reescríbelos con tus palabras**. El motivo de cada proyecto (campo `why` del perfil) es una propuesta:
  cámbialo si no es tu motivo real.
- **Uso de IA**: algunas comunidades piden declararlo y otras no lo aceptan. Cada borrador lo avisa. Si preguntan,
  di la verdad; si una comunidad no lo acepta y no lo cumples, no publiques en ella.
- **Show HN no admite textos generados ni editados con IA**. Ahí solo hay un esquema: el comentario lo escribes tú.

Si cambias un perfil, regenera su kit:

```bash
repo-herald kit JoelDin/keycap-gambit --profile launch/keycap-gambit/profile.json --out launch/keycap-gambit/kit --lang en --force
repo-herald kit JoelDin/repo-herald --profile launch/repo-herald/profile.json --out launch/repo-herald/kit --lang en --force
```

### Keycap Gambit: lo que falta en el repositorio

La auditoría le da 79 sobre 100. Por orden de importancia:

1. **GIF nuevo**. El de esta carpeta dura 37 segundos y enseña texto, puntuación, tienda y el aviso del jefe. Desde tu copia de keycap-gambit:

   ```bash
   cp RUTA/repo-herald/launch/keycap-gambit/demo.gif docs/demo.gif
   git add docs/demo.gif && git commit -m "Update the demo GIF" && git push
   ```

   El README ya enlaza `docs/demo.gif`, así que no hay que tocar nada más. Las teclas las pulsa un programa
   ([`keycap_autoplay.py`](tools/keycap_autoplay.py)), pero el juego y la puntuación son los reales.
2. **Una release**. Ya hay etiquetas, pero ninguna publicada como release, y AUR, Homebrew y WinGet la necesitan:

   ```bash
   gh release create v2.9.0 --repo JoelDin/keycap-gambit --verify-tag --generate-notes
   ```

   Comprueba antes con `git tag` cuál es la última etiqueta.
3. **Campo Website**: `gh repo edit JoelDin/keycap-gambit --homepage "https://..."` cuando tengas página (itch.io o PyPI sirven).
4. **CONTRIBUTING.md y dos o tres "good first issue"**.

### repo-herald: lo que falta

- Subir la imagen social a mano: Settings, General, Social preview, y elegir `site/social.png`.
- Publicarlo en PyPI si quieres que se instale con `pipx install repo-herald`. El nombre estaba libre el 24 de diciembre de 2026.

## 2. Calendario

### Keycap Gambit

| Día | Hora | Dónde | Texto | Qué adjuntar |
|---|---|---|---|---|
| Mar 5 ene | 15:00 | [r/commandline](https://www.reddit.com/r/commandline/) | [01](keycap-gambit/kit/posts/01-r-commandline.md) | GIF |
| Mié 6 ene | 18:00 | [!roguelikes@lemmy.world](https://lemmy.world/c/roguelikes) | [02](keycap-gambit/kit/posts/02-lemmy-roguelikes.md) | GIF |
| Jue 7 ene | 10:00 | [Terminal Trove](https://terminaltrove.com/post/) | [03](keycap-gambit/kit/posts/03-terminal-trove.md) | PNG y GIF |
| Dom 10 ene | 18:00 | [Show HN](https://news.ycombinator.com/submit) | [04](keycap-gambit/kit/posts/04-show-hn.md) | Solo el enlace |
| Lun 11 ene | 10:00 | PyCoder's Weekly | [05](keycap-gambit/kit/posts/05-pycoders.md) | Formulario |
| Mar 12 ene | 15:00 | [r/SideProject](https://www.reddit.com/r/SideProject/) | [06](keycap-gambit/kit/posts/06-r-sideproject.md) | GIF |
| Mié 13 ene | 11:00 | awesome-ttygames | [PR 01](keycap-gambit/kit/awesome/01-ttygames.md) | |
| Vie 15 ene | 11:00 | awesome-python-applications | [PR 02](keycap-gambit/kit/awesome/02-python-applications.md) | |
| Lun 18 ene | 15:00 | [r/roguelites](https://www.reddit.com/r/roguelites/) | [07](keycap-gambit/kit/posts/07-r-roguelites.md) | GIF. **Pide permiso antes a los moderadores** |
| Mar 19 ene | 10:00 | Changelog News | [08](keycap-gambit/kit/posts/08-changelog.md) | Formulario |
| Mié 20 ene | 11:00 | Awesome-keyboard-typing | [PR 03](keycap-gambit/kit/awesome/03-keyboard-typing.md) | |
| Jue 21 ene | 15:00 | [r/learntyping](https://www.reddit.com/r/learntyping/) | [09](keycap-gambit/kit/posts/09-r-learntyping.md) | GIF |
| Vie 22 ene | 11:00 | awesome-cli-apps-in-a-csv | [PR 04](keycap-gambit/kit/awesome/04-cli-apps-in-a-csv.md) | |
| Lun 25 ene | 15:00 | [r/coolgithubprojects](https://www.reddit.com/r/coolgithubprojects/) | [10](keycap-gambit/kit/posts/10-r-coolgithubprojects.md) | GIF |
| Mar 26 ene | 11:00 | open-source-games | [PR 05](keycap-gambit/kit/awesome/05-bobeff-open-source-games.md) | |

### repo-herald

| Día | Hora | Dónde | Texto | Qué adjuntar |
|---|---|---|---|---|
| Mar 2 feb | 10:00 | [PyCoder's Weekly](https://pycoders.com/submissions) | [01](repo-herald/kit/posts/01-pycoders.md) | Formulario |
| Mié 3 feb | 15:00 | [r/SideProject](https://www.reddit.com/r/SideProject/) | [02](repo-herald/kit/posts/02-r-sideproject.md) | GIF de la web |
| Jue 4 feb | 10:00 | [Terminal Trove](https://terminaltrove.com/post/) | [03](repo-herald/kit/posts/03-terminal-trove.md) | PNG y GIF de la terminal |
| Dom 7 feb | 18:00 | [Show HN](https://news.ycombinator.com/showhn.html) | [04](repo-herald/kit/posts/04-show-hn.md) | Solo el enlace de la web |
| Lun 8 feb | 15:00 | [r/commandline](https://www.reddit.com/r/commandline/) | [05](repo-herald/kit/posts/05-r-commandline.md) | GIF de la terminal |
| Mar 9 feb | 10:00 | [Changelog News](https://changelog.com/news/submit) | [06](repo-herald/kit/posts/06-changelog.md) | Formulario |
| Mié 10 feb | 11:00 | [awesome-python-applications](https://github.com/mahmoud/awesome-python-applications) | [PR 01](repo-herald/kit/awesome/01-python-applications.md) |  |
| Jue 11 feb | 15:00 | [r/github](https://www.reddit.com/r/github/) | [07](repo-herald/kit/posts/07-r-github.md) | Nada: es un comentario en su hilo de proyectos |
| Vie 12 feb | 11:00 | [awesome-cli-apps-in-a-csv](https://github.com/toolleeo/awesome-cli-apps-in-a-csv) | [PR 02](repo-herald/kit/awesome/02-cli-apps-in-a-csv.md) |  |
| Lun 15 feb | 15:00 | [r/coolgithubprojects](https://www.reddit.com/r/coolgithubprojects/) | [08](repo-herald/kit/posts/08-r-coolgithubprojects.md) | GIF de la web |
| Mar 16 feb | 10:00 | [Console](https://console.dev/selection-criteria) | [09](repo-herald/kit/posts/09-console-dev.md) | Correo |
| Mié 17 feb | 11:00 | [awesome-github](https://github.com/phillipadsmith/awesome-github) | [PR 03](repo-herald/kit/awesome/03-github.md) |  |
| Jue 18 feb | 15:00 | [r/indiehackers](https://www.reddit.com/r/indiehackers/) | [10](repo-herald/kit/posts/10-r-indiehackers.md) | GIF de la web. Etiqueta SHOW IH |

GIF de la web: [`docs/demo-web.gif`](../docs/demo-web.gif). GIF de la terminal: [`docs/demo-cli.gif`](../docs/demo-cli.gif).

Si un día no puedes quedarte a contestar, pásalo al siguiente. Es mejor retrasar que publicar y desaparecer.

## 3. Cómo publicar en cada sitio

En cada fichero del kit, lo que copias está en **Title** y **Text**. Lo de arriba son las normas: léelas, y léelas también en la propia comunidad, porque cambian.

### Reddit

1. Entra en la comunidad y pulsa **Create Post**.
2. Elige la pestaña de imágenes y vídeo, y sube el fichero `.gif` (no pegues un enlace al GIF).
3. Pega el título. Si hay campo de texto, pega ahí el cuerpo. Si no lo hay, publica y pon el cuerpo como primer comentario.
4. Elige la etiqueta (flair) si la pide.
5. Abre el post en una ventana privada. Si no aparece, lo ha retenido un filtro: escribe con educación a los moderadores y no lo publiques otra vez.

### Hacker News

1. En [submit](https://news.ycombinator.com/submit) pon el título (empieza por `Show HN:`) y la URL. Deja el texto vacío.
2. HN no muestra imágenes ni GIF: la gente verá el del README.
3. Añade enseguida un comentario tuyo con el esquema del kit, escrito por ti.
4. Si no despega, no pasa nada: la mediana de un Show HN son 2 puntos. No lo repitas a los pocos días.

### Lemmy

**Create post**, elige la comunidad, sube el GIF en el campo de imagen y pega título y texto.

### GitHub (README, issues y PR)

- En un README, el GIF es un fichero del repositorio: `![texto](docs/demo.gif)`.
- En un issue o un PR, arrastra el GIF al cuadro de texto y GitHub lo sube solo.

### Terminal Trove y boletines

Son formularios: copia cada campo del fichero. Terminal Trove pide además una captura PNG.

## 4. Pull requests a listas awesome

Una cada dos días como mucho, y nunca la misma tarde. Para cada una:

1. Lee su guía de contribución y busca si el proyecto ya está.
2. Haz un fork, edita solo el fichero indicado y pega la línea en su sitio (casi siempre por orden alfabético).
3. Usa el título y el texto del kit, y marca las casillas solo cuando lo hayas hecho.
4. Si no contestan en dos semanas, un único recordatorio amable. Si dicen que no, se agradece y ya está.

| Proyecto | Lista | Fichero que se edita | Qué piden | PR |
|---|---|---|---|---|
| keycap-gambit | [awesome-ttygames](https://github.com/ligurio/awesome-ttygames) | `games.yaml` | Edita games.yaml, no el README. Orden alfabético. | [texto y línea](keycap-gambit/kit/awesome/01-ttygames.md) |
| keycap-gambit | [awesome-python-applications](https://github.com/mahmoud/awesome-python-applications) | `projects.yaml` | Abre una issue con la plantilla de proyecto. No repitas Python, free u open source en la descripción. | [texto y línea](keycap-gambit/kit/awesome/02-python-applications.md) |
| keycap-gambit | [Awesome-keyboard-typing](https://github.com/osufiles/Awesome-keyboard-typing) | `README.md` | Lista muy pequeña pero justo del tema. No tiene normas escritas: copia el estilo de las entradas vecinas. | [texto y línea](keycap-gambit/kit/awesome/03-keyboard-typing.md) |
| keycap-gambit | [awesome-cli-apps-in-a-csv](https://github.com/toolleeo/awesome-cli-apps-in-a-csv) | `data/apps.csv` | Añade una fila solo en data/apps.csv; el README se genera. También vale una issue con los mismos datos. | [texto y línea](keycap-gambit/kit/awesome/04-cli-apps-in-a-csv.md) |
| keycap-gambit | [open-source-games](https://github.com/bobeff/open-source-games) | `README.md` | Su autor solo añade juegos que le parecen interesantes. Orden alfabético, un pull request por juego. | [texto y línea](keycap-gambit/kit/awesome/05-bobeff-open-source-games.md) |
| repo-herald | [awesome-python-applications](https://github.com/mahmoud/awesome-python-applications) | `projects.yaml` | Abre una issue con la plantilla de proyecto. No repitas Python, free u open source en la descripción. | [texto y línea](repo-herald/kit/awesome/01-python-applications.md) |
| repo-herald | [awesome-cli-apps-in-a-csv](https://github.com/toolleeo/awesome-cli-apps-in-a-csv) | `data/apps.csv` | Añade una fila solo en data/apps.csv; el README se genera. También vale una issue con los mismos datos. | [texto y línea](repo-herald/kit/awesome/02-cli-apps-in-a-csv.md) |
| repo-herald | [awesome-github](https://github.com/phillipadsmith/awesome-github) | `README.md` | Añádelo al final de la categoría y explica por qué. Última actualización en 2024: puede tardar. | [texto y línea](repo-herald/kit/awesome/03-github.md) |

Para más adelante: awesome-tuis (6 meses de vida) y awesome-open-source-games (30 días y 40 estrellas).

## 5. Las primeras horas

- **Quédate dos o tres horas** después de publicar. Contesta a todo lo que tenga sustancia, también a las críticas.
- [`kit/replies.md`](keycap-gambit/kit/replies.md) tiene respuestas preparadas: adáptalas, no las pegues tal cual.
- Si alguien encuentra un fallo, abre un issue, arréglalo ese mismo día si puedes y vuelve a contárselo.
- Si alguien da una buena idea, invítale a abrir un issue. Así llegan los primeros colaboradores.
- Apunta qué preguntan: lo que se repite falta en el README. Corrígelo antes del siguiente sitio.
- Mira en GitHub **Insights, Traffic** de dónde llega la gente. GitHub solo guarda 14 días.

## 6. Lo que no debes hacer

- Pedir estrellas o votos, ni en público ni a amigos. En HN y Reddit puede costarte la cuenta.
- Intercambiar o comprar estrellas.
- Publicar lo mismo en varios sitios el mismo día, o borrar y volver a publicar.
- Usar varias cuentas, o no decir que el proyecto es tuyo.
- Anunciarte en sitios que no lo admiten: r/programming y r/gamedev, entre otros.
- Discutir. Si una crítica es injusta, un dato y punto.

## 7. Cómo saber si ha ido bien

Un lanzamiento normal de un proyecto pequeño trae unas pocas estrellas por sitio, y eso ya es bueno.
Vale más un usuario que abre un issue que cincuenta visitas. Cuando haya una novedad grande, dentro de unos meses,
puedes volver a contarla en los sitios donde gustó.
