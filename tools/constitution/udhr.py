"""Writes the Universal Declaration of Human Rights, as the United Nations publishes it, into a law repository as
a reference text, and optionally commits it.

    python -X utf8 tools/constitution/udhr.py --lang es [--src DIR] [--named-by "art. 75 inc. 22"] [--commit SLUG]

What it does
1. Reads https://www.un.org/<lang>/about-us/universal-declaration-of-human-rights (lang: en, fr, es, ar, ru, zh)
   or the saved copy DIR/udhr_<lang>.html.
2. Writes international/universal-declaration-of-human-rights/: preamble.md (the preamble and the proclamation)
   and one file per article (art-NNN.md, "# <heading as printed>" then its paragraphs; a line break in the page
   starts a new paragraph), plus README.md naming the instrument, the adopting body and date, the source and the
   constitutional provision that names it.
3. Checks that the files, read in order, equal the page's text blocks after whitespace normalisation ("N/N
   match") and that articles 1 to 30 are all there.
4. --commit SLUG: one commit, Kind: reference. Author: the United Nations General Assembly (resolution 217 A
   (III)), dated 1970-01-01 noon (adopted 1948-12-10; dates before 1970 are clamped, the true date is in the
   trailer); committer Lexifina <SLUG-law@lexifina.com>, dated now.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / 'international' / 'universal-declaration-of-human-rights'
NAMES = {'en': 'Universal Declaration of Human Rights', 'fr': 'Déclaration universelle des droits de l\'homme',
         'es': 'Declaración Universal de los Derechos Humanos', 'ar': 'الإعلان العالمي لحقوق الإنسان',
         'ru': 'Всеобщая декларация прав человека', 'zh': '世界人权宣言'}
PREAMBLE = ('Preamble', 'Préambule', 'Preámbulo', 'الديباجة', 'Преамбула', '序言')
ART = re.compile(r'^(Article|Artículo|Статья|المادة|第)\s*(\d+)')


def url(lang: str) -> str:
    return f'https://www.un.org/{lang}/about-us/universal-declaration-of-human-rights'


class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[str, str]] = []
        self.cur: list[str] | None = None
        self.tag = ''

    def flush(self):
        text = re.sub(r'\s+', ' ', ''.join(self.cur or [])).strip()
        if text:
            self.blocks.append((self.tag, text))
        self.cur = None

    def handle_starttag(self, tag, attrs):
        if tag in ('h2', 'h3', 'p', 'li'):
            if self.cur is not None:
                self.flush()
            self.tag, self.cur = tag, []
        elif tag == 'br' and self.cur is not None:
            t = self.tag
            self.flush()
            self.tag, self.cur = t, []

    def handle_endtag(self, tag):
        if tag in ('h2', 'h3', 'p', 'li') and self.cur is not None:
            self.flush()

    def handle_data(self, data):
        if self.cur is not None:
            self.cur.append(data)


def blocks(page: str) -> list[tuple[str, str]]:
    m = re.search(r'<h2[^>]*>\s*(' + '|'.join(PREAMBLE) + r')\s*</h2>', page)
    a = m.start()
    b = page.index('<div class="col-sm-3">', a)
    p = Blocks()
    p.feed(page[a:b])
    return p.blocks


def split(bl):
    units = []
    for tag, text in bl:
        m = ART.match(text) if tag in ('h2', 'h3') else None
        if not units:
            units.append(('preamble', ['# ' + text]))
        elif m:
            units.append((f'art-{int(m.group(2)):03d}', ['# ' + text]))
        else:
            units[-1][1].append(text)
    return units


def write(lang: str, src: Path | None, named_by: str) -> int:
    saved = src / f'udhr_{lang}.html' if src else None
    if saved and saved.exists():
        page = saved.read_text(encoding='utf-8')
    else:
        with urllib.request.urlopen(urllib.request.Request(url(lang), headers={'User-Agent': 'Mozilla/5.0'}),
                                    timeout=60) as r:
            page = r.read().decode('utf-8')
    bl = blocks(page)
    units = split(bl)
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, lines in units:
        (FOLDER / f'{name}.md').write_text('\n\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    named = f' The constitution names it in {named_by}.' if named_by else ''
    (FOLDER / 'README.md').write_text(
        f'# {NAMES[lang]}\n\nReference text named by the constitution.{named} Adopted and proclaimed by the United '
        f'Nations General Assembly in resolution 217 A (III) of 10 December 1948.\n\nText as published by the United '
        f'Nations: {url(lang)}\n\nFiles: preamble.md (preamble and proclamation), art-001.md to art-030.md.\n',
        encoding='utf-8', newline='\n')
    ok, got = 0, []
    for name, lines in units:
        fb = [re.sub(r'^# ', '', t) for t in (FOLDER / f'{name}.md').read_text(encoding='utf-8').strip('\n').split('\n\n')]
        ok += fb == [re.sub(r'^# ', '', l) for l in lines]
        got.extend(fb)
    arts = [int(n[4:]) for n, _ in units if n.startswith('art-')]
    good = ok == len(units) and got == [t for _, t in bl] and arts == list(range(1, 31))
    print(f'files: {ok}/{len(units)} match; blocks equal: {got == [t for _, t in bl]}; articles {len(arts)}')
    return 0 if good else 1


def commit(slug: str, lang: str) -> None:
    env = dict(os.environ, GIT_AUTHOR_NAME='United Nations General Assembly',
               GIT_AUTHOR_EMAIL='a-res-217-a-iii@un.org.invalid', GIT_AUTHOR_DATE='1970-01-01T12:00:00+0000',
               GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL=f'{slug}-law@lexifina.com')
    env.pop('GIT_COMMITTER_DATE', None)
    msg = (f'{NAMES[lang]}: reference text\n\n'
           f'{NAMES[lang]} (General Assembly resolution 217 A (III)), as published by the United Nations,\n'
           f'under international/ as a reference text named by the constitution.\n\n'
           f'In-force: 1948-12-10\n'
           f'In-force-basis: adopted and proclaimed on 10 December 1948; author date clamped to 1970-01-01\n'
           f'Source: {url(lang)}\n'
           f'Kind: reference\n')
    subprocess.run(['git', '-C', str(ROOT), 'add', '--sparse', '--', 'international/universal-declaration-of-human-rights',
                    'tools/constitution/udhr.py'], check=True, env=env)
    subprocess.run(['git', '-C', str(ROOT), '-c', 'user.name=Lexifina', '-c', f'user.email={slug}-law@lexifina.com',
                    'commit', '-q', '-F', '-'], input=msg.encode('utf-8'), check=True, env=env)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lang', required=True, choices=sorted(NAMES))
    ap.add_argument('--src', type=Path)
    ap.add_argument('--named-by', default='')
    ap.add_argument('--commit', metavar='SLUG')
    a = ap.parse_args()
    rc = write(a.lang, a.src, a.named_by)
    if rc == 0 and a.commit:
        commit(a.commit, a.lang)
    return rc


if __name__ == '__main__':
    sys.exit(main())
