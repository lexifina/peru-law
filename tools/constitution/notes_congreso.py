"""Writes the notes of the Congress edition of the Constitution (December 2024) to constitucion/notes.json, adds one
line about them to constitucion/README.md, and optionally commits.

    python -X utf8 tools/constitution/notes_congreso.py --src DIR [--commit]

Source: Congreso de la República, "Constitución Política del Perú" (edición del Congreso, diciembre 2024),
https://www3.congreso.gob.pe/Docs/files/constitucion/constitucion-12-2024.pdf (DIR/const_cong.pdf), read with
`pdftotext`. Each note starts with "(*)" (the edition's mark) and runs to the end of its sentence (a line ending in "." or ":");
only the note itself is kept (to the end of its sentence, "... cuyo texto es el siguiente:"), not the new wording that
follows it in quotation marks: the text layer interleaves that wording with the body text.
Running headers and footers ("CONSTITUCIÓN POLÍTICA DEL PERÚ 11", "40 Edición del Congreso de la República") are
dropped. Each note is attached to the last "Artículo N." before it. Check: the number of notes equals the number of
lines starting with "(*)".
--commit: one commit, Kind: documentation, author and committer Lexifina, dated now.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://www3.congreso.gob.pe/Docs/files/constitucion/constitucion-12-2024.pdf'
LINE = ('Notas: notes.json reúne las notas (*) de la edición del Congreso (diciembre de 2024): la ley que modificó cada '
        'disposición y desde cuándo rige.')
RUNNING = re.compile(r'^(CONSTITUCIÓN POLÍTICA DEL PERÚ \d+|\d+ Edición del Congreso de la República)$')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', type=Path, required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    pdf = a.src / 'const_cong.pdf'
    if not pdf.exists():
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120) as r:
            pdf.write_bytes(r.read())
    raw = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True, check=True).stdout.decode()
    lines = [l.strip() for l in raw.replace('\f', '\n').split('\n')]
    lines = [l for l in lines if not RUNNING.match(l)]
    marks = sum(1 for l in lines if l.startswith('(*)'))
    notes, art, i = [], 'Preámbulo', 0
    while i < len(lines):
        l = lines[i]
        found = re.findall(r'Artículo (\d+(?:-[A-Z])?)\.', l)
        if l.startswith('(*)'):
            buf = [l]
            i += 1
            while not re.search(r'[.:]$', buf[-1]) and i < len(lines) and not lines[i].startswith('“') \
                    and not lines[i].startswith('(*)') and not lines[i].startswith('Artículo '):
                if lines[i]:  # the sentence may run over a page break (blank lines, dropped running header)
                    buf.append(lines[i])
                i += 1
            notes.append({'provision': f'Artículo {art}' if art != 'Preámbulo' else art,
                          'note': re.sub(r'\s+', ' ', ' '.join(buf)).strip(), 'source': URL})
            continue
        if found:
            art = found[-1]
        i += 1
    print(f'{len(notes)} notes; (*) lines: {marks}; equal: {len(notes) == marks}')
    if len(notes) != marks:
        return 1
    c = ROOT / 'constitucion'
    (c / 'notes.json').write_text(json.dumps({'status': [], 'notes': notes}, ensure_ascii=False, indent=2) + '\n',
                                  encoding='utf-8', newline='\n')
    readme = subprocess.run(['git', '-C', str(ROOT), 'show', 'HEAD:constitucion/README.md'], capture_output=True,
                            check=True).stdout.decode('utf-8')
    if LINE not in readme:
        readme = readme.rstrip('\n') + '\n\n' + LINE + '\n'
    (c / 'README.md').write_text(readme, encoding='utf-8', newline='\n')
    if a.commit:
        env = dict(os.environ, GIT_AUTHOR_NAME='Lexifina', GIT_AUTHOR_EMAIL='peru-law@lexifina.com',
                   GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL='peru-law@lexifina.com')
        env.pop('GIT_AUTHOR_DATE', None)
        env.pop('GIT_COMMITTER_DATE', None)
        msg = ('constitucion/notes.json: notas de la edición del Congreso\n\n'
               'Las notas (*) de la edición del Congreso de diciembre de 2024: la ley que modificó cada disposición\n'
               'y desde cuándo rige.\n\n'
               f'Source: {URL}\n'
               'Kind: documentation\n')
        subprocess.run(['git', '-C', str(ROOT), 'add', '--sparse', '--', 'constitucion/notes.json',
                        'constitucion/README.md', 'tools/constitution/notes_congreso.py'], check=True, env=env)
        subprocess.run(['git', '-C', str(ROOT), '-c', 'user.name=Lexifina', '-c', 'user.email=peru-law@lexifina.com',
                        'commit', '-q', '-F', '-'], input=msg.encode('utf-8'), check=True, env=env)
    return 0


if __name__ == '__main__':
    sys.exit(main())
