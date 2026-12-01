#!/usr/bin/env python3
"""Generate .zenodo.json from AUTHORS.yaml and each dataset's contributors.json.

Creators are every registered author with ``verified: true`` who contributed
to at least one dataset.
Order: ``first_authors`` (AUTHORS.yaml ids, in that order), then everyone else
alphabetically by last name, then ``last_authors``. Static fields and the
two id lists live in docs/zenodo_template.json.

Run from the repo root:
  python docs/make_zenodo.py [--output .zenodo.json]
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'docs' / 'source'))

from _ext.validator import collect_contributions, load_authors  # noqa: E402


def build_zenodo(root=ROOT, template_path=None):
    template_path = template_path or root / 'docs' / 'zenodo_template.json'
    template = json.loads(Path(template_path).read_text(encoding='utf-8'))
    first_ids = template.pop('first_authors', [])
    last_ids = template.pop('last_authors', [])

    authors = load_authors(root / 'AUTHORS.yaml')
    contributors = {p.parent.name: p for p in sorted(root.glob('*/contributors.json'))}

    contributing = {}
    for entries in collect_contributions(contributors, authors).values():
        for author, _key, _roles in entries:
            if author and author.get('verified'):
                contributing[author['id']] = author

    pinned = set(first_ids) | set(last_ids)
    unknown = [i for i in pinned if i not in contributing]
    if unknown:
        raise SystemExit(
            f"first_authors/last_authors not found among verified contributing authors: {sorted(unknown)}"
        )

    rest = sorted(
        (a for i, a in contributing.items() if i not in pinned),
        key=lambda a: (a['last_name'].lower(), a['first_name'].lower()),
    )
    ordered = [contributing[i] for i in first_ids] + rest + [contributing[i] for i in last_ids]

    creators = []
    for a in ordered:
        creator = {'name': f"{a['last_name']}, {a['first_name']}"}
        if a.get('orcid'):
            creator['orcid'] = a['orcid']
        if a.get('affiliations'):
            creator['affiliation'] = '; '.join(a['affiliations'])
        creators.append(creator)

    # creators go after title, as in a hand-written .zenodo.json
    out = {'upload_type': template.pop('upload_type'), 'title': template.pop('title'),
           'creators': creators}
    out.update(template)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--output', default=str(ROOT / '.zenodo.json'))
    args = parser.parse_args()
    data = build_zenodo()
    Path(args.output).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    print(f"Wrote {args.output} ({len(data['creators'])} creators)")


if __name__ == '__main__':
    main()
