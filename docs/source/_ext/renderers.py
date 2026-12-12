import json
import re
import yaml
from pathlib import Path

from .constants import _COMPONENT_ICON, _CREDIT_ROLES, _DASH_BASE_URL, _DATASET_EMOJI, _MATURITY, _STATS_EMOJI, _STATS_LABEL, _STATS_UNIT, _STATUS_ICON
from .validator import collect_contributions, contributor_key


def _render_unreleased_warning():
    msg = (
        "This dataset has been collected but has not yet been finalized and publicly released. "
        "The CNeuroMod team is working hard to finalize and release all datasets, "
        "but good things take time."
    )
    return f"\n\n:::{{warning}}\n{msg}\n:::\n"


def _render_citation(cff_path):
    with open(cff_path, encoding='utf-8') as f:
        data = yaml.safe_load(f)
    ref = data.get('preferred-citation')
    if not ref:
        return ''

    authors = ref.get('authors', [])
    if len(authors) > 5:
        author_str = ', '.join(
            f"{a.get('family-names', '')}, {a.get('given-names', '')[0]}."
            for a in authors[:5]
        ) + ', et al.'
    else:
        author_str = ', '.join(
            f"{a.get('family-names', '')}, {a.get('given-names', '')}"
            for a in authors
        )

    title = ref.get('title', '')
    journal = ref.get('journal', '')
    year = ref.get('year', '')
    volume = ref.get('volume', '')
    pages = ref.get('pages', '')
    doi = ref.get('doi', '')

    citation_line = f"{author_str} ({year}). _{title}_."
    if journal:
        citation_line += f" **{journal}**"
        if volume:
            citation_line += f", {volume}"
        if pages:
            citation_line += f", {pages}"
        citation_line += '.'
    if doi:
        citation_line += f" [doi: {doi}](https://doi.org/{doi})"

    return f"\n\n:::{{admonition}} How to cite\n:class: tip\n\n{citation_line}\n:::\n"


def _author_name(author, key):
    if not author:
        return key
    return f"{author.get('first_name', '')} {author.get('last_name', '')}".strip() or key


def _author_link(author):
    if not author:
        return ''
    if author.get('orcid'):
        return f"https://orcid.org/{author['orcid']}"
    if author.get('gitid'):
        return f"https://github.com/{author['gitid']}"
    return author.get('profile', '')


def _render_contributors(rc_path, authors=None):
    """Render the Contributors admonition, grouped by CRediT role.

    ``authors`` is the index built by ``validator.load_authors``. Contributors
    that do not resolve fall back to their raw identifier (the validator
    reports them as warnings).
    """
    authors = authors or {}
    with open(rc_path, encoding='utf-8') as f:
        data = json.load(f)
    contributors = data.get('contributors', [])
    funding = data.get('funding', [])
    if not contributors and not funding:
        return ''

    by_role = {}
    for c in contributors:
        key = contributor_key(c)
        author = authors.get(key)
        name = _author_name(author, key)
        link = _author_link(author)
        entry = f"[{name}]({link})" if link else name
        for role in c.get('roles', []):
            by_role.setdefault(role, []).append(entry)

    lines = [
        f"**{role}:** {' · '.join(by_role[role])}"
        for role in _CREDIT_ROLES
        if role in by_role
    ]
    if funding:
        funders = ' · '.join(
            f"[{f['name']}]({f['url']})" if f.get('url') else f['name'] for f in funding
        )
        lines.append(f"**Funding:** {funders}")

    body = '\n\n'.join(lines)
    return f"\n\n:::{{admonition}} Contributors\n:class: note\n\n{body}\n:::\n"


def _render_authors_list(discovery):
    """Render the table of all registered authors (AUTHORS.yaml), alphabetical,
    with the datasets each one contributed to and their CRediT roles."""
    unique = {}
    for a in discovery._authors.values():
        unique[a['id']] = a
    contributions = {}  # author id -> {dataset: [roles]}
    for ds, entries in collect_contributions(discovery._dataset_contributors, discovery._authors).items():
        for a, _key, c_roles in entries:
            if a:
                roles = contributions.setdefault(a['id'], {}).setdefault(ds, [])
                roles.extend(r for r in c_roles if r not in roles)

    ordered = sorted(
        unique.values(),
        key=lambda a: (a.get('last_name', '').lower(), a.get('first_name', '').lower()),
    )
    aff_index = {}  # affiliation -> number, in order of first appearance
    for a in ordered:
        for aff in a.get('affiliations') or []:
            aff_index.setdefault(aff, len(aff_index) + 1)

    rows = ['| Name | Contributions |', '|---|---|']
    for a in ordered:
        name = _author_name(a, a['id'])
        link = _author_link(a)
        name = f"[{name}]({link})" if link else name
        nums = ','.join(str(aff_index[aff]) for aff in a.get('affiliations') or [])
        if nums:
            name += f"{{sup}}`{nums}`"
        contrib = '; '.join(
            f"{ds} ({', '.join(roles)})" for ds, roles in sorted(contributions.get(a['id'], {}).items())
        )
        rows.append(f"| {name} | {contrib} |")

    aff_rows = ['| | Affiliation |', '|---|---|']
    aff_rows += [f"| {n} | {aff} |" for aff, n in aff_index.items()]
    return '\n'.join(rows) + '\n\n### Affiliations\n\n' + '\n'.join(aff_rows) + '\n'


def _resolve_stats_key(stats, dotted_key):
    val = stats
    for part in dotted_key.split('.'):
        val = val.get(part, {}) if isinstance(val, dict) else {}
    return val


def _maturity_badge(level):
    """Inline badge for a maturity level, or '' if the level is unknown."""
    m = _MATURITY.get(level)
    return f"{m['emoji']} {m['label']}" if m else ''


def _maturity_pill(level, extra_class=''):
    """HTML pill wrapping the maturity badge, or '' if the level is unknown."""
    badge = _maturity_badge(level)
    if not badge:
        return ''
    classes = f'ds-maturity ds-maturity--{level} {extra_class}'.strip()
    return f'<span class="{classes}">{badge}</span>'


def _render_maturity_cell(maturity):
    """Facts-table cell: badge, level definition, validation citations and reuse count."""
    badge = _maturity_badge(maturity.get('level'))
    if not badge:
        return ''
    cell = f"{badge} — {_MATURITY[maturity['level']]['description']}"
    validation = maturity.get('validation') or []
    if validation:
        cell += ' Validated in ' + ', '.join(f"{{cite:t}}`{k}`" for k in validation) + '.'
    reuse = maturity.get('reuse') or []
    if reuse:
        cell += f" Reused in {len(reuse)} paper{'s' if len(reuse) != 1 else ''}."
    note = (maturity.get('note') or '').strip()
    if note:
        cell += f" _{note[0].upper() + note[1:]}{'' if note[-1] in '.!?' else '.'}_"
    return cell


def _render_key_facts(info_path, name=None):
    with open(info_path, encoding='utf-8') as f:
        data = yaml.safe_load(f)

    stats = data.get('stats', {})
    rows = []

    subjects = data.get('subjects', [])
    if subjects:
        def _subject_cell(s):
            icon = _STATUS_ICON.get(s.get('status', ''), '')
            note = s.get('note', '')
            base = f"`{s['id']}` {icon}"
            return f"{base} _({note})_" if note else base
        cells = ' · '.join(_subject_cell(s) for s in subjects)
        subjects_n = stats.get('subjects_n')
        if subjects_n is not None:
            cells = f"{subjects_n} — {cells}"
        rows.append(('**Subjects**', cells))

    maturity = data.get('maturity')
    if isinstance(maturity, dict):
        cell = _render_maturity_cell(maturity)
        if cell:
            rows.append(('**Maturity**', cell))

    tasks = data.get('tasks', [])
    for i, task in enumerate(tasks):
        emoji = task.get('emoji', '')
        label = task.get('label', '')
        note = task.get('note', '')
        cell = f"{emoji} {label}"
        if note:
            cell += f" — {note}"
        field = '**Tasks**' if i == 0 else ''
        rows.append((field, cell))

    modalities = data.get('modalities', [])
    override_map = {}
    manual_mods = []
    for mod in modalities:
        sk = mod.get('stats_key')
        if sk:
            override_map[sk] = mod
        else:
            manual_mods.append(mod)

    resolved_mods = []
    for stats_key in _STATS_EMOJI:
        stats_val = _resolve_stats_key(stats, stats_key)
        if stats_val:
            resolved_mods.append(override_map.get(stats_key, {'stats_key': stats_key}))
    resolved_mods.extend(manual_mods)

    first_mod = True
    for mod in resolved_mods:
        stats_key = mod.get('stats_key')
        emoji = mod.get('emoji') or (stats_key and _STATS_EMOJI.get(stats_key)) or ''
        label = mod.get('label') or (stats_key and _STATS_LABEL.get(stats_key)) or ''
        mod_components = mod.get('components', [])

        if stats_key:
            stats_val = _resolve_stats_key(stats, stats_key)
            unit = mod.get('unit') or _STATS_UNIT.get(stats_key, '')
            parts = []
            if isinstance(stats_val, int):
                unit_label = unit if unit else 'contrasts'
                parts.append(f"{stats_val} {unit_label}")
            elif 'per_subject_h' in stats_val:
                parts.append(f"{stats_val['per_subject_h']} h/subject")
            elif 'per_subject_unique' in stats_val:
                unit_label = 'h/subject' if unit == 'h' else (unit if unit else 'unique/subject')
                parts.append(f"{stats_val['per_subject_unique']} {unit_label}")
            if parts:
                cell = f"{emoji} {label} — {' · '.join(parts)}"
            else:
                status_icon = _STATUS_ICON.get(mod.get('status', ''), '')
                cell = f"{emoji} {label} {status_icon}"
        elif mod_components:
            comp_str = ', '.join(
                f"{c['label']} {_STATUS_ICON.get(c.get('status', ''), '')}"
                for c in mod_components
            )
            cell = f"{emoji} {label} ({comp_str})"
        else:
            status_icon = _STATUS_ICON.get(mod.get('status', ''), '')
            cell = f"{emoji} {label} {status_icon}"
        field = '**Data**' if first_mod else ''
        first_mod = False
        rows.append((field, cell))

    if not rows:
        return ''

    lines = ['', '']
    img = name and _gallery_image(name)
    if img:
        credit = _gallery_image_license_note(img)
        lines += [
            '```{raw} html',
            f'<div class="ds-hero"><img src="../{img}" alt=""></div>',
            credit,
            '```',
            '',
        ]
    lines += ['| | |', '|---|---|']
    for field, cell in rows:
        lines.append(f'| {field} | {cell} |')
    lines.append('')

    return '\n'.join(lines)


def _extract_component_title(content):
    for i, line in enumerate(content.split('\n')):
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', m.group(2).strip())
            rest = '\n'.join(content.split('\n')[i + 1:]).lstrip('\n')
            return level, title, rest
    return None, None, content


def _shift_headings(text, shift):
    if shift <= 0:
        return text
    return re.sub(r'^(#{1,6})(?= )', lambda m: '#' * (len(m.group(1)) + shift), text, flags=re.MULTILINE)


def _asset_url(dataset_name, stem):
    """Where a dataset's asset lives: the live dashboard for `dash`, else its GitHub repo."""
    if stem.lower() == 'dash':
        return f'{_DASH_BASE_URL}/{dataset_name}/'
    repo_suffix = '' if stem.lower() == 'bids' else f'.{stem.lower()}'
    return f'https://github.com/courtois-neuromod/{dataset_name}{repo_suffix}'


def _render_components_row(components, dataset_name=None):
    """Single table row listing all components with appropriate links.

    The `dash` asset also gets a direct link to the dataset's live dashboard.
    """
    parts = []
    for stem, path, kind in components:
        content = path.read_text(encoding='utf-8')
        _, title, _ = _extract_component_title(content)
        display = title if title else stem.title()
        icon = _COMPONENT_ICON.get(stem.lower(), '')
        prefix = f'{icon} ' if icon else ''
        if kind == 'page':
            part = f'{prefix}[{display}](../contents/{stem.lower()})'
            if stem.lower() == 'dash' and dataset_name:
                part += f' ([open]({_asset_url(dataset_name, stem)}))'
            parts.append(part)
        else:
            anchor = re.sub(r'[^a-z0-9]+', '-', display.lower()).strip('-')
            parts.append(f'{prefix}[{display}](#{anchor})')
    return '| **Assets** | ' + ' · '.join(parts) + ' |'


def _render_components_table(global_components, dataset_components, local_components=None):
    rows = []
    for stem, path in global_components:
        content = path.read_text(encoding='utf-8')
        _, title, _ = _extract_component_title(content)
        display = title if title else stem.title()
        icon = _COMPONENT_ICON.get(stem.lower(), '')
        prefix = f'{icon} ' if icon else ''
        asset_link = f'`{prefix}{display} <{stem.lower()}.html>`__'
        datasets = [
            name for name, comps in sorted(dataset_components.items())
            if any(s.lower() == stem.lower() and kind == 'page' for s, _, kind in comps)
        ]
        if not datasets:
            continue
        cell = ' · '.join(
            f'`{_DATASET_EMOJI[name]} {name} <{_asset_url(name, stem)}>`__' if name in _DATASET_EMOJI
            else f'`{name} <{_asset_url(name, stem)}>`__'
            for name in datasets
        )
        rows.append({'Asset': asset_link, 'Datasets': cell})
    for stem, path, dataset_name in sorted(local_components or [], key=lambda x: x[0]):
        content = path.read_text(encoding='utf-8')
        _, title, _ = _extract_component_title(content)
        display = title if title else stem.title()
        icon = _COMPONENT_ICON.get(stem.lower(), '')
        prefix = f'{icon} ' if icon else ''
        asset_link = f'`{prefix}{display} <{stem.lower()}.html>`__'
        repo_suffix = f'.{stem.lower()}'
        cell = (
            f'`{_DATASET_EMOJI[dataset_name]} {dataset_name} <https://github.com/courtois-neuromod/{dataset_name}{repo_suffix}>`__'
            if dataset_name in _DATASET_EMOJI
            else f'`{dataset_name} <https://github.com/courtois-neuromod/{dataset_name}{repo_suffix}>`__'
        )
        rows.append({'Asset': asset_link, 'Datasets': cell})
    return rows


def _render_component_sections(components):
    """Embedded ## Components section for local (section-kind) components only."""
    section_comps = [(s, p) for s, p, k in components if k == 'section']
    if not section_comps:
        return ''
    lines = ['\n\n## Specific assets\n']
    for stem, path in section_comps:
        content = path.read_text(encoding='utf-8')
        level, title, rest = _extract_component_title(content)
        display = title if title else stem.title()
        shift = (3 - level) if level else 0
        body = _shift_headings(rest, shift)
        lines.append(f'\n### {display}\n')
        lines.append(body)
    return '\n'.join(lines)


def _table_asset_url(dataset_name, stem):
    """Assets-table link: the live dashboard for `dash`, else the asset's GitHub repo."""
    if stem.lower() == 'dash':
        return f'{_DASH_BASE_URL}/{dataset_name}/'
    return f"https://github.com/courtois-neuromod/{dataset_name}.{stem.lower().replace('bids', 'git')}"


def _render_dataset_table(discovery):
    df = []
    for name, info_path in discovery._dataset_info.items():
        components = discovery._dataset_components.get(name, [])
        with open(info_path, encoding='utf-8') as f:
            data = yaml.safe_load(f)
            df.append({
                "dataset": f"`{_DATASET_EMOJI[name]} {name} <../datasets/{name}.html>`__",
            } | {cpnt[0]: f"`{_COMPONENT_ICON.get(cpnt[0].lower(), _DATASET_EMOJI.get(name, '📦'))} <{_table_asset_url(name, cpnt[0])}>`__" for cpnt in components})

    all_cols = [k for k in dict.fromkeys(k for row in df for k in row) if k != 'dataset']
    single_cols = [col for col in all_cols if sum(1 for row in df if row.get(col)) == 1]
    multi_cols = [col for col in all_cols if col not in single_cols]

    merged = []
    for row in df:
        new_row = {'dataset': row['dataset']}
        for col in multi_cols:
            new_row[col] = row.get(col, '')
        other_parts = [row[col] for col in single_cols if row.get(col)]
        new_row['other'] = ' · '.join(other_parts)
        merged.append(new_row)
    return merged


def _render_dataset_stats_table(discovery):
    stream_keys = [k for k in _STATS_EMOJI if not k.startswith('physiology.')]
    df = []
    for name, info_path in discovery._dataset_info.items():
        with open(info_path, encoding='utf-8') as f:
            data = yaml.safe_load(f)
        stats = data.get('stats', {})
        row = {'Dataset': f"`{_DATASET_EMOJI.get(name, '')} {name} <../datasets/{name}.html>`__"}
        row['Maturity'] = _MATURITY.get((data.get('maturity') or {}).get('level'), {}).get('emoji', '')
        for key in stream_keys:
            val = _resolve_stats_key(stats, key)
            if key == 'neuroimaging.fmri':
                col = 'fMRI (h/sub)'
                row[col] = str(val['per_subject_h']) if isinstance(val, dict) and 'per_subject_h' in val else ('—' if val else '')
            else:
                row[_STATS_LABEL[key]] = _STATS_EMOJI[key] if val else ''
        df.append(row)
    return df


# Directory holding per-dataset gallery artwork; a dataset without a file here
# falls back to its _DATASET_EMOJI tile.
_GALLERY_IMG_DIR = Path(__file__).parent.parent / '_static' / 'datasets'
_GALLERY_IMG_EXT = ('.jpg', '.png')


def _gallery_image(name):
    """Return the _static-relative path of a dataset's artwork, or None."""
    for ext in _GALLERY_IMG_EXT:
        if (_GALLERY_IMG_DIR / f'{name}{ext}').is_file():
            return f'_static/datasets/{name}{ext}'
    return None


_LICENSES_PATH = Path(__file__).parent.parent.parent / 'unpublished' / 'image_licenses.md'
# The detailed per-image license list is kept out of the published docs until the
# licenses have been checked. Flip to True to embed it in contents/license.md again
# (and restore the credit links on the dataset pages). The file lives in docs/unpublished/,
# outside the Sphinx source tree, so it is not copied into the built site.
_PUBLISH_IMAGE_LICENSES = False


def _license_anchor(filename):
    """Anchor id for a `## <filename>` entry, mirrored onto its embedded heading in contents/license.md."""
    return 'img-' + re.sub(r'[^a-z0-9\- ]', '', filename.lower()).replace(' ', '-')


def _gallery_image_license_note(img):
    """Markdown credit line for a gallery image, if LICENSES.md documents it."""
    if not img or not _PUBLISH_IMAGE_LICENSES:
        return ''
    filename = img.rsplit('/', 1)[-1]
    if not _LICENSES_PATH.is_file():
        return ''
    content = _LICENSES_PATH.read_text(encoding='utf-8')
    if not re.search(rf'^##\s+{re.escape(filename)}\s*$', content, flags=re.MULTILINE):
        return ''
    anchor = _license_anchor(filename)
    return f'<p class="ds-hero-credit">Image license & credit: <a href="../contents/license.html#{anchor}">License page</a></p>'


def _render_image_licenses():
    """Embed LICENSES.md's per-image entries into contents/license.md, headings demoted to h3 and anchored to match `_license_anchor`."""
    if not _PUBLISH_IMAGE_LICENSES or not _LICENSES_PATH.is_file():
        return ''
    content = _LICENSES_PATH.read_text(encoding='utf-8')
    parts = re.split(r'(?m)^##\s+(.+?)\s*$', content)
    lines = []
    for i in range(1, len(parts), 2):
        filename = parts[i].strip()
        body = parts[i + 1].strip('\n')
        anchor = _license_anchor(filename)
        lines.append(f'\n({anchor})=\n### {filename}\n\n{body}\n')
    return '\n'.join(lines)


def _gallery_blurb(data):
    """One-line dataset description: explicit `description`, else the first task label."""
    description = data.get('description')
    if description:
        return description.strip()
    for task in data.get('tasks', []) or []:
        label = task.get('label')
        if label:
            return label.strip()
    return ''


def _render_dataset_gallery(discovery):
    """Render the landing-page dataset gallery as a sphinx-design grid.

    Every discovered dataset gets one card: an artwork tile when
    `_static/datasets/<name>.{jpg,png}` exists, a big-emoji tile otherwise. Tiles are
    emitted as raw HTML rather than `:img-top:` so both kinds share the same markup and
    the same `.ds-tile` sizing rules in custom.css.
    """
    cards = []
    for name in sorted(discovery._dataset_info):
        with open(discovery._dataset_info[name], encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}

        img = _gallery_image(name)
        if img:
            tile = f'<div class="ds-tile"><img src="{img}" alt=""></div>'
        else:
            emoji = _DATASET_EMOJI.get(name, '📦')
            tile = f'<div class="ds-tile ds-tile--emoji">{emoji}</div>'

        pill = _maturity_pill((data.get('maturity') or {}).get('level'))
        card = [
            '   .. grid-item-card::',
            f'      :link: datasets/{name}.html',
            '      :link-type: url',
            '      :class-card: ds-card',
            '',
            '      .. raw:: html',
            '',
            f'         {tile}',
            '',
            '      .. raw:: html',
            '',
            f'         <p class="ds-card-title"><strong>{name}</strong> {pill}</p>',
        ]
        blurb = _gallery_blurb(data)
        if blurb:
            card += ['', f'      {blurb}']
        cards.append('\n'.join(card))

    if not cards:
        return ''

    header = [
        '.. grid:: 2 2 3 4',
        '   :gutter: 3',
        '   :class-container: ds-gallery',
        '',
    ]
    return '\n'.join(header) + '\n' + '\n\n'.join(cards) + '\n'
