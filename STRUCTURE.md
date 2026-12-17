# Structure

The law of Peru, by kind of norm, in folders named as the norms are named in Peru (El Peruano, the Congreso): Leyes,
decretos legislativos, decretos leyes, decretos de urgencia, decretos supremos, resoluciones legislativas, and the
codes.

## Top-level folders

- `constitucion/`: the Constitution of 1993 as amended, one file per article (`constitucion/art-112.md`).
- `codigos/`: the nine codes, consolidated, one folder each, one file per provision, one commit per version:
  `codigos/codigo-civil/` (Decreto Legislativo 295), `codigos/codigo-penal/`, `codigos/codigo-procesal-civil/`,
  `codigos/codigo-procesal-penal/`, `codigos/codigo-procesal-constitucional/`, `codigos/codigo-tributario/`,
  `codigos/codigo-consumidor/`, `codigos/codigo-ninos-adolescentes/`, `codigos/codigo-ejecucion-penal/`.
- `leyes/`, `decretos-legislativos/`, `decretos-leyes/`, `decretos-supremos/`: each holds two forms of its kind:
  - the consolidated acts, one folder each named after the act, one file per provision, one commit per version
    (53): `leyes/ley-general-salud/` (Ley 26842), `decretos-legislativos/decreto-legislativo-migraciones/`
    (Decreto Legislativo 1350), `decretos-leyes/ley-general-pesca/` (Decreto Ley 25977),
    `decretos-supremos/ley-procedimiento-administrativo-general/` (the Texto Único Ordenado of Ley 27444, approved by
    Decreto Supremo 004-2019-JUS). Each is filed under the instrument its own title names: a Texto Único Ordenado
    under the decreto supremo that approved it;
  - every other norm as published, in `<kind>/<year>/<number>-<subject>/` (year of publication in El Peruano):
    `decretos-legislativos/1980/1-crean-el-sistema-nacional-de-cooperacion-popular/`.
- `decretos-de-urgencia/` and `resoluciones-legislativas/`: the norms as published, in `<kind>/<year>/<number>-<subject>/`.
- `international/`: treaties, one folder each (`international/antarctic-treaty/`).
- `data/`: the tables the tools and global-law read: `versions.json` (every consolidated act and the day each version
  took effect), `laws.csv`, `commits.csv`, `paths.json` (each consolidated act's id and its folder), `repo.json`,
  and the README charts.
- `tools/`: the build, append, check and reading scripts (`on.py` and `vigente_el.py` read an act on a given day).
- `vulnerabilities/` and `visualisations/`: possible drafting mistakes found so far, and charts (none yet).

`data/paths.json` maps every consolidated act's id (the folder's own name, which `tools/on.py` and
`data/versions.json` use) to its folder: `codigo-civil` -> `codigos/codigo-civil`.

## Inside a consolidated act's folder

- `README.md`: the act's provisions and how often each changed.
- `art-001.md`, `art-0549.md`, `art-007-a.md`, ...: one file per article; `dft-01.md`, `dte-01.md` and the like for
  final, transitional and other provisions.

## The move of 2026-12-17

Until 2026-12-17 the consolidated acts were at the top of the repository (`codigo-civil/`, `ley-general-salud/`,
`decreto-legislativo-cas/`). The commit `Layout: the consolidated codes and laws in folders by kind` moved them, file
for file, with no change to any text, and added `data/paths.json`; commits before it, and the other branches, hold
the old paths (links to a past commit, as in `vulnerabilities/`, keep them). `git log --follow
codigos/codigo-civil/art-0549.md` follows a file across the move, and `tools/on.py` and `tools/vigente_el.py` take an
act id and read either layout.
