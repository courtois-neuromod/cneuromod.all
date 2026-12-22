import json
import re
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent))

from make_zenodo import build_zenodo


def _repo(tmp_path, first=('b',), last=('z',)):
    authors = [
        {'id': i, 'first_name': i.upper(), 'last_name': n, 'orcid': o, 'affiliations': ['Lab'], 'verified': i != 'c'}
        for i, n, o in [
            ('a', 'Adams', '0000-0001-0000-0001'),
            ('b', 'Zed', '0000-0001-0000-0002'),
            ('c', 'Brown', '0000-0001-0000-0003'),
            ('z', 'Aaron', '0000-0001-0000-0004'),
            ('unused', 'Nobody', '0000-0001-0000-0005'),
        ]
    ]
    (tmp_path / 'AUTHORS.yaml').write_text(yaml.dump({'authors': authors}))
    ds = tmp_path / 'ds1'
    ds.mkdir()
    (ds / 'contributors.json').write_text(json.dumps(
        {'contributors': [{'id': i, 'roles': ['Software']} for i in 'abcz']}))
    (tmp_path / 'docs').mkdir()
    template = {'upload_type': 'dataset', 'title': 't', 'first_authors': list(first),
                'last_authors': list(last)}
    (tmp_path / 'docs' / 'zenodo_template.json').write_text(json.dumps(template))
    return tmp_path


def test_order_and_filtering(tmp_path):
    out = build_zenodo(_repo(tmp_path))
    assert [c['name'] for c in out['creators']] == [
        'Zed, B', 'Adams, A', 'Aaron, Z']  # 'c' unverified, 'unused' has no contribution
    assert 'first_authors' not in out and 'last_authors' not in out


def test_unknown_pinned_author_fails(tmp_path):
    with pytest.raises(SystemExit):
        build_zenodo(_repo(tmp_path, first=('nope',)))


def test_real_repo_output():
    out = build_zenodo()
    json.dumps(out)
    names = [c['name'] for c in out['creators']]
    assert names[:3] == ['Boyle, Julie A.', 'Pinsard, Basile', 'St-Laurent, Marie']
    assert names[-1] == 'Bellec, Lune'
    assert all(re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', c['orcid'])
               for c in out['creators'] if 'orcid' in c)
