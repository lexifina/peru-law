"""Writes the Antarctic Treaty (Washington, 1 December 1959), Spanish text as the Antarctic Treaty Secretariat
publishes it, into a law repository as a reference text, and optionally commits it.

    python -X utf8 tools/constitution/antarctic_treaty.py --src DIR [--named-by "..."] [--commit SLUG]

Source: https://documents.ats.aq/keydocs/vol_1/vol1_2_AT_Antarctic_Treaty_s.pdf (DIR/at_s.pdf), text layer read with
`pdftotext`. The running header ("El Tratado Antártico") and page numbers are dropped. In this layer a printed line
break inside a numbered paragraph is a blank line and a break between unnumbered paragraphs a single newline, so
paragraphs are rebuilt on that rule; "1." and "(a)" start paragraphs. Under Article XIV the English, French, Russian
and Spanish texts are equally authentic.
Writes international/antarctic-treaty/: preamble.md, art-01.md to art-14.md (one per ARTÍCULO), testimonio.md, README.md.
Check: the non-space characters of the files equal those of the source text without header and page numbers.
--commit SLUG: one commit, Kind: reference. Author: the Conference on Antarctica, dated 1970-01-01 noon (signed
1959-12-01, the date the text itself gives; dates before 1970 are clamped, the true date is in the trailer); committer
Lexifina <SLUG-law@lexifina.com>, now.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'international' / 'antarctic-treaty'
URL = 'https://documents.ats.aq/keydocs/vol_1/vol1_2_AT_Antarctic_Treaty_s.pdf'
ROMAN = {'I': 1, 'V': 5, 'X': 10}


def roman(s: str) -> int:
    v = [ROMAN[c] for c in s]
    return sum(-x if i + 1 < len(v) and v[i + 1] > x else x for i, x in enumerate(v))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--src', type=Path, required=True)
    ap.add_argument('--named-by', default='')
    ap.add_argument('--commit', metavar='SLUG')
    a = ap.parse_args()
    pdf = a.src / 'at_s.pdf'
    if not pdf.exists():
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90) as r:
            pdf.write_bytes(r.read())
    raw = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True, check=True).stdout.decode()
    t = raw.replace('\f', '\n')
    lines = t.split('\n')
    # drop page numbers and the running header (the second line of the document, "El Tratado Antártico", is the
    # running header too: the title is "TRATADO ANTÁRTICO")
    kept = [l for l in lines if not re.fullmatch(r'\d{1,3}', l.strip()) and l.strip() != 'El Tratado Antártico']
    t = '\n'.join(kept)
    chunks = [c for c in re.split(r'\n\s*\n', t) if c.strip()]
    units: list[tuple[str, list[str]]] = [('preamble', [])]
    pending = ''
    for c in chunks:
        parts = [p.strip() for p in c.split('\n') if p.strip()]
        for k, p in enumerate(parts):
            m = re.fullmatch(r'ART[ÍíI]CULO ([IVX]+)', p)
            if m:
                units.append((f'art-{roman(m.group(1)):02d}', ['# ' + p]))
                continue
            if p.startswith('EN TESTIMONIO DE LO CUAL'):
                units.append(('testimonio', [p]))
                continue
            if re.fullmatch(r'\d+\.', p):
                pending = p + ' '
                continue
            new = (k > 0 or pending or re.match(r'\([a-z]\)', p) or not units[-1][1]
                   or units[-1][1][-1].startswith('# ') or units[-1][1][-1].isupper())
            if new:
                units[-1][1].append(pending + p)
                pending = ''
            else:
                units[-1][1][-1] += ' ' + p
    units[0] = ('preamble', ['# ' + units[0][1][0]] + units[0][1][1:])
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, ps in units:
        (FOLDER / f'{name}.md').write_text('\n\n'.join(ps) + '\n', encoding='utf-8', newline='\n')
    named = f' The constitution names it in {a.named_by}.' if a.named_by else ''
    (FOLDER / 'README.md').write_text(
        f'# Tratado Antártico\n\nReference text named by the constitution.{named} Signed at Washington on 1 December 1959; '
        f'in force since 1961. Spanish text (equally authentic, Article XIV) as published by the Antarctic Treaty '
        f'Secretariat: {URL}\n\nFiles: preamble.md, art-01.md to art-14.md, testimonio.md.\n', encoding='utf-8',
        newline='\n')
    strip = lambda s: re.sub(r'\s+', '', s)
    got = strip(''.join(re.sub(r'^# ', '', p, flags=re.M) for _, ps in units for p in ps))
    want = strip(t)
    arts = [n for n, _ in units if n.startswith('art-')]
    print(f'{len(units)} files; articles {len(arts)}; chars {len(got)}/{len(want)} equal: {got == want}')
    if got != want or len(arts) != 14:
        return 1
    if a.commit:
        env = dict(os.environ, GIT_AUTHOR_NAME='Conference on Antarctica', GIT_AUTHOR_EMAIL='antarctic-treaty-1959@ats.aq.invalid',
                   GIT_AUTHOR_DATE='1970-01-01T12:00:00+0000', GIT_COMMITTER_NAME='Lexifina',
                   GIT_COMMITTER_EMAIL=f'{a.commit}-law@lexifina.com')
        env.pop('GIT_COMMITTER_DATE', None)
        msg = ('Tratado Antártico (1959): reference text\n\n'
               'The Antarctic Treaty, Spanish text as published by the Antarctic Treaty Secretariat, under\n'
               'international/ as a reference text named by the constitution.\n\n'
               'In-force: 1959-12-01\n'
               'In-force-basis: signed at Washington on 1 December 1959, the date the text gives (it entered into force in 1961); author date clamped to 1970-01-01\n'
               f'Source: {URL}\n'
               'Kind: reference\n')
        subprocess.run(['git', '-C', str(ROOT), 'add', '--sparse', '--', 'international/antarctic-treaty',
                        'tools/constitution/antarctic_treaty.py'], check=True, env=env)
        subprocess.run(['git', '-C', str(ROOT), '-c', 'user.name=Lexifina', '-c', f'user.email={a.commit}-law@lexifina.com',
                        'commit', '-q', '-F', '-'], input=msg.encode('utf-8'), check=True, env=env)
    return 0


if __name__ == '__main__':
    sys.exit(main())
