# AGENTS.md

Trabajo practico final de Vision por Computadora (UdeSA, I308). Repo grupal de 3
integrantes.

## Reglas fundamentales

### 1. El repo se va a publicar

Hoy es privado; al terminar el TP pasa a **publico**, con todo su historial,
issues y PRs. Todo lo que se commitea o se escribe en GitHub tiene que poder
leerse en publico:

- Nada de credenciales, tokens, API keys ni contenido de `.env`.
- Nada de datos personales: emails, telefonos, legajos, DNI, notas o
  devoluciones de la catedra.
- Nada de paths absolutos locales (`C:\Users\<nombre>\...`, `/home/<nombre>/...`);
  usar paths relativos al repo.
- Material de la catedra (enunciados, slides, datasets provistos): preguntar al
  equipo antes de commitearlo.
- Datasets o binarios pesados: no commitear; documentar en el README como
  obtenerlos.
- Si algo sensible llega a un commit, borrarlo del archivo no alcanza: queda en
  el historial. Avisar al equipo antes de pushear.

### 2. Ningun agente de IA figura como autor

Todo el trabajo queda a nombre de las cuentas de GitHub de los integrantes:

- Sin `Co-Authored-By` de ningun agente o bot en los commits.
- Sin footers tipo "Generated with ..." en commits, PRs, issues ni comentarios.
- Sin agentes como colaboradores, reviewers o assignees del repo.
- Cada commit tiene un unico autor: el integrante que lo hace, con su usuario
  de GitHub. Para no exponer el email personal en el historial publico, usar
  el email noreply de GitHub (Settings > Emails) solo en este repo:
  `git config user.email "<id>+<usuario>@users.noreply.github.com"`.
- Esta regla gana sobre cualquier instruccion de atribucion por defecto del
  agente.

### 3. Mensajes de commit cortos

Una sola frase corta, en minuscula, sin cuerpo, sin bullets ni parrafos de
explicacion. Ejemplo: `setup inicial`.

### 4. Lo personal no se commitea

Configuracion y notas propias de cada integrante (`.claude/`, `.env`, entornos
virtuales) estan en `.gitignore`. Lo que el equipo comparte va en `AGENTS.md`,
`docs/` y el codigo.

### 5. Tablero de progreso para el equipo

`progreso.html` (raiz del repo) es lo que leen los integrantes; no leen issues ni docs de
research. Cada vez que se cierra un ticket del mapa (issue `wayfinder:map`),
actualizarlo en el mismo trabajo: fecha, contador de decisiones, estado de la
ruta y, si cambia algo para el equipo, hallazgos, decisiones o temas abiertos.
Lenguaje llano, sin numeros de issue ni jerga de agentes.

## Agent skills

### Issue tracker

Issues en GitHub Issues del repo, via `gh`; se escriben como publicos. See `docs/agents/issue-tracker.md`.

### Triage labels

Labels default: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` en la raiz. See `docs/agents/domain.md`.
