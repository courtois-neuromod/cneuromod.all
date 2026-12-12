import sys
from pathlib import Path

# Allow importing _ext without a Sphinx build
sys.path.insert(0, str(Path(__file__).parent.parent / 'source'))

from _ext.renderers import (
    _extract_component_title,
    _gallery_blurb,
    _maturity_badge,
    _maturity_pill,
    _render_dataset_stats_table,
    _render_maturity_cell,
    _render_dataset_gallery,
    _render_citation,
    _render_components_row,
    _render_components_table,
    _render_dataset_table,
    _render_contributors,
    _render_key_facts,
    _render_unreleased_warning,
    _shift_headings,
)


class TestRenderCitation:
    def test_few_authors(self, citation_cff):
        result = _render_citation(citation_cff)
        assert 'Smith, Alice' in result
        assert 'Jones, Bob' in result
        assert 'A great paper' in result
        assert '**NeuroImage**' in result
        assert '10.1234/test' in result
        assert ':class: tip' in result

    def test_many_authors_et_al(self, citation_cff_many_authors):
        result = _render_citation(citation_cff_many_authors)
        assert 'et al.' in result
        assert 'Author0' in result
        assert 'Author5' not in result  # beyond the 5-author cutoff

    def test_no_preferred_citation(self, citation_cff_no_preferred):
        assert _render_citation(citation_cff_no_preferred) == ''


class TestRenderContributors:
    def test_grouped_by_role_in_credit_order(self, contributorsrc, authors_index):
        result = _render_contributors(contributorsrc, authors_index)
        assert 'Contributors' in result
        assert '**Investigation:** [Alice Smith]' in result
        assert '**Software:** [Alice Smith](https://orcid.org/0000-0001-2345-6789) · [Bob Jones](https://github.com/bjones)' in result
        order = [result.index(f'**{r}:**') for r in ('Investigation', 'Software', 'Validation', 'Writing – review & editing')]
        assert order == sorted(order)

    def test_link_fallback(self, contributorsrc, authors_index):
        result = _render_contributors(contributorsrc, authors_index)
        assert '[Alice Smith](https://orcid.org/0000-0001-2345-6789)' in result   # ORCID
        assert '[Bob Jones](https://github.com/bjones)' in result                 # GitHub
        assert '[Carol Lee](https://carol.example.org)' in result                 # profile
        assert 'Dan Roe' in result and '[Dan Roe]' not in result                   # plain name

    def test_funding_line_last(self, contributorsrc, authors_index):
        result = _render_contributors(contributorsrc, authors_index)
        assert '**Funding:** Courtois Foundation' in result
        assert result.index('**Funding:**') > result.index('**Validation:**')

    def test_unresolved_id_falls_back_to_raw_id(self, contributorsrc):
        result = _render_contributors(contributorsrc, {})
        assert 'bjones' in result

    def test_empty_contributors(self, contributorsrc_empty):
        assert _render_contributors(contributorsrc_empty) == ''


class TestRenderKeyFacts:
    def test_subjects(self, dataset_info_yaml):
        result = _render_key_facts(dataset_info_yaml)
        assert '`sub-01`' in result
        assert '✅' in result  # available
        assert '⬜' in result  # pending

    def test_tasks(self, dataset_info_yaml):
        result = _render_key_facts(dataset_info_yaml)
        assert 'Movie watching' in result
        assert 'natural stimuli' in result

    def test_modalities_with_components(self, dataset_info_yaml):
        result = _render_key_facts(dataset_info_yaml)
        assert 'fMRI' in result
        assert 'BOLD' in result

    def test_empty_yaml(self, dataset_info_yaml_empty):
        assert _render_key_facts(dataset_info_yaml_empty) == ''

    def test_key_facts_is_a_table(self, dataset_info_yaml):
        result = _render_key_facts(dataset_info_yaml)
        assert '| | |' in result and '|---|---|' in result

    def test_stats_subjects_count(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        assert '6 —' in result
        assert '`sub-01`' in result

    def test_stats_fmri_hours(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        assert '8 h/subject' in result
        assert '48 h total' not in result  # totals are dropped; per-subject only

    def test_stats_fmri_no_status_icon(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        lines = [l for l in result.splitlines() if 'fMRI' in l]
        assert lines, "No fMRI row found"
        assert '✅' not in lines[0]

    def test_stats_controlled_hours(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        lines = [l for l in result.splitlines() if 'Controlled' in l]
        assert lines, "No Controlled row found"
        assert '7.85 h/subject' in lines[0]

    def test_stats_contrasts_count(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        lines = [l for l in result.splitlines() if 'Contrasts' in l]
        assert lines, "No Contrasts row found"
        assert '23 contrasts' in lines[0]

    def test_stats_resting_state_unit_h(self, dataset_info_yaml_with_stats):
        result = _render_key_facts(dataset_info_yaml_with_stats)
        lines = [l for l in result.splitlines() if 'Resting state' in l]
        assert lines, "No Resting state row found"
        assert 'h/subject' in lines[0]
        assert 'unique/subject' not in lines[0]


class TestExtractComponentTitle:
    def test_basic_heading(self):
        content = '# My Title\n\nSome content.'
        level, title, rest = _extract_component_title(content)
        assert level == 1
        assert title == 'My Title'
        assert 'Some content.' in rest

    def test_h2_heading(self):
        content = '## Section\n\nBody.'
        level, title, _ = _extract_component_title(content)
        assert level == 2
        assert title == 'Section'

    def test_link_stripped_from_title(self):
        content = '# [My Link Title](http://example.com)\n\nBody.'
        _, title, _ = _extract_component_title(content)
        assert title == 'My Link Title'
        assert 'http' not in title

    def test_no_heading_returns_none(self):
        content = 'Just plain text\nno headings here.'
        level, title, rest = _extract_component_title(content)
        assert level is None
        assert title is None


class TestShiftHeadings:
    def test_shift_by_one(self):
        text = '# Title\n## Sub\n### Deep'
        result = _shift_headings(text, 1)
        assert result == '## Title\n### Sub\n#### Deep'

    def test_shift_by_two(self):
        text = '# H1'
        result = _shift_headings(text, 2)
        assert result.startswith('### ')

    def test_zero_shift_is_noop(self):
        text = '# Title'
        assert _shift_headings(text, 0) == text

    def test_negative_shift_is_noop(self):
        text = '# Title'
        assert _shift_headings(text, -1) == text


class TestRenderUnreleasedWarning:
    def test_is_warning_admonition(self):
        result = _render_unreleased_warning()
        assert ':::{warning}' in result
        assert ':::' in result

    def test_contains_key_message(self):
        result = _render_unreleased_warning()
        assert 'not yet been finalized' in result
        assert 'publicly released' in result


class _FakeDiscovery:
    def __init__(self, dataset_info):
        self._dataset_info = dataset_info


class TestGalleryBlurb:
    def test_prefers_description(self):
        data = {'description': '  A one-liner.  ', 'tasks': [{'label': 'Task label'}]}
        assert _gallery_blurb(data) == 'A one-liner.'

    def test_falls_back_to_first_task_label(self):
        data = {'tasks': [{'label': 'Task label'}, {'label': 'Second'}]}
        assert _gallery_blurb(data) == 'Task label'

    def test_empty_when_nothing_available(self):
        assert _gallery_blurb({}) == ''
        assert _gallery_blurb({'tasks': None}) == ''


class TestRenderDatasetGallery:
    @staticmethod
    def _discovery(tmp_path, names):
        info = {}
        for name in names:
            path = tmp_path / f'{name}.yaml'
            path.write_text(f'description: blurb for {name}\n', encoding='utf-8')
            info[name] = path
        return _FakeDiscovery(info)

    def test_empty_when_no_datasets(self):
        assert _render_dataset_gallery(_FakeDiscovery({})) == ''

    def test_one_card_per_dataset_sorted(self, tmp_path):
        result = _render_dataset_gallery(self._discovery(tmp_path, ['zzz', 'aaa']))
        assert result.count('.. grid-item-card::') == 2
        assert result.index('<strong>aaa</strong>') < result.index('<strong>zzz</strong>')

    def test_blank_line_after_grid_options(self, tmp_path):
        # docutils rejects the directive if the option block runs into the content
        result = _render_dataset_gallery(self._discovery(tmp_path, ['aaa']))
        assert ':class-container: ds-gallery\n\n   .. grid-item-card::' in result

    def test_links_and_blurb(self, tmp_path):
        result = _render_dataset_gallery(self._discovery(tmp_path, ['aaa']))
        assert ':link: datasets/aaa.html' in result
        assert 'blurb for aaa' in result

    def test_image_tile_for_dataset_with_artwork(self, tmp_path):
        # `friends` ships artwork under _static/datasets/
        result = _render_dataset_gallery(self._discovery(tmp_path, ['friends']))
        assert '<img src="_static/datasets/friends.jpg" alt="">' in result
        assert 'ds-tile--emoji' not in result

    def test_emoji_tile_for_dataset_without_artwork(self, tmp_path):
        # `triplets` has no artwork, so it falls back to its _DATASET_EMOJI
        result = _render_dataset_gallery(self._discovery(tmp_path, ['triplets']))
        assert '<div class="ds-tile ds-tile--emoji">🔺</div>' in result
        assert '<img' not in result


class TestMaturity:
    def test_badge(self):
        assert _maturity_badge('stable') == '🟢 Stable'
        assert _maturity_badge('bogus') == ''

    def test_cell(self):
        cell = _render_maturity_cell({'level': 'stable', 'validation': ['A1'], 'reuse': ['B', 'C'], 'note': 'n'})
        assert 'Stable' in cell and '{cite:t}`A1`' in cell and 'Reused in 2 papers' in cell and '_N._' in cell

    def test_cell_unknown_level_empty(self):
        assert _render_maturity_cell({'level': 'bogus'}) == ''


class TestMaturityPill:
    def test_known_level(self):
        pill = _maturity_pill('stable', 'ds-maturity--title')
        assert 'ds-maturity--stable' in pill and 'ds-maturity--title' in pill and 'Stable' in pill

    def test_unknown_level(self):
        assert _maturity_pill('bogus') == ''
        assert _maturity_pill(None) == ''

    def test_gallery_card_title_with_pill(self, tmp_path):
        path = tmp_path / 'aaa.yaml'
        path.write_text('description: d\nmaturity: {level: beta}\n', encoding='utf-8')
        result = _render_dataset_gallery(_FakeDiscovery({'aaa': path}))
        line = next(l for l in result.splitlines() if 'ds-card-title' in l)
        assert '<strong>aaa</strong>' in line and 'ds-maturity--beta' in line

    def test_gallery_card_without_maturity(self, tmp_path):
        path = tmp_path / 'aaa.yaml'
        path.write_text('description: d\n', encoding='utf-8')
        result = _render_dataset_gallery(_FakeDiscovery({'aaa': path}))
        assert 'ds-card-title' in result and 'ds-maturity' not in result

    def test_stats_table_maturity_column(self, tmp_path):
        path = tmp_path / 'aaa.yaml'
        path.write_text('maturity: {level: stable}\n', encoding='utf-8')
        rows = _render_dataset_stats_table(_FakeDiscovery({'aaa': path}))
        assert list(rows[0])[:2] == ['Dataset', 'Maturity']
        assert rows[0]['Maturity'] == '🟢'


class TestTitleHandler:
    @staticmethod
    def _tree():
        from docutils import nodes
        title = nodes.title('', 'x')
        root = nodes.container()
        root += nodes.section('', title)
        return root, title

    def test_appends_only_for_dataset_pages(self, tmp_path):
        from _ext import discovery, handlers
        path = tmp_path / 'x.yaml'
        path.write_text('maturity: {level: beta}\n', encoding='utf-8')
        discovery._dataset_info['x'] = path
        try:
            tree, title = self._tree()
            handlers._add_title_maturity_badge(None, tree, 'datasets/x')
            assert 'ds-maturity--beta' in title.children[-1].astext()
            tree2, title2 = self._tree()
            handlers._add_title_maturity_badge(None, tree2, 'contents/x')
            assert len(title2.children) == 1
        finally:
            discovery._dataset_info.pop('x', None)


class TestDashAsset:
    """The `dash` asset links to the live dashboard, derived from the dataset name."""

    def _page(self, tmp_path, stem, title):
        path = tmp_path / f'{stem.upper()}.md'
        path.write_text(f'# {title}\n\nBody.')
        return path

    def test_row_has_live_link_for_dash(self, tmp_path):
        comps = [('DASH', self._page(tmp_path, 'dash', 'Dashboards'), 'page')]
        row = _render_components_row(comps, 'friends')
        assert '[Dashboards](../contents/dash)' in row
        assert '([demo](https://dash.cneuromod.ca/friends/))' in row

    def test_row_has_no_live_link_for_other_assets(self, tmp_path):
        comps = [('FMRIPREP', self._page(tmp_path, 'fmriprep', 'fMRIPrep'), 'page')]
        row = _render_components_row(comps, 'friends')
        assert '[fMRIPrep](../contents/fmriprep)' in row
        assert 'dash.cneuromod.ca' not in row
        assert '[demo]' not in row

    def test_row_without_dataset_name_has_no_live_link(self, tmp_path):
        comps = [('DASH', self._page(tmp_path, 'dash', 'Dashboards'), 'page')]
        assert 'dash.cneuromod.ca' not in _render_components_row(comps)

    def test_table_links_dash_to_live_site_and_others_to_github(self, tmp_path):
        dash = self._page(tmp_path, 'dash', 'Dashboards')
        fmriprep = self._page(tmp_path, 'fmriprep', 'fMRIPrep')
        bids = self._page(tmp_path, 'bids', 'BIDS')
        global_comps = [('BIDS', bids), ('DASH', dash), ('FMRIPREP', fmriprep)]
        dataset_comps = {
            'friends': [('BIDS', bids, 'page'), ('DASH', dash, 'page'), ('FMRIPREP', fmriprep, 'page')],
            'hcptrt': [('BIDS', bids, 'page'), ('FMRIPREP', fmriprep, 'page')],
        }
        rows = {r['Asset']: r['Datasets'] for r in _render_components_table(global_comps, dataset_comps)}
        dash_cell = next(v for k, v in rows.items() if 'Dashboards' in k)
        assert '<https://dash.cneuromod.ca/friends/>' in dash_cell
        assert 'hcptrt' not in dash_cell
        fmriprep_cell = next(v for k, v in rows.items() if 'fMRIPrep' in k)
        assert '<https://github.com/courtois-neuromod/friends.fmriprep>' in fmriprep_cell
        bids_cell = next(v for k, v in rows.items() if 'BIDS' in k)
        assert '<https://github.com/courtois-neuromod/hcptrt>' in bids_cell

    def test_assets_table_links_dash_to_live_site(self, tmp_path):
        from types import SimpleNamespace
        dash = self._page(tmp_path, 'dash', 'Dashboards')
        fmriprep = self._page(tmp_path, 'fmriprep', 'fMRIPrep')
        info = tmp_path / 'dataset_info.yaml'
        info.write_text('{}')
        discovery = SimpleNamespace(
            _dataset_info={'friends': info, 'hcptrt': info, 'floc': info},
            _dataset_components={
                'friends': [('DASH', dash, 'page'), ('FMRIPREP', fmriprep, 'page')],
                'floc': [('DASH', dash, 'page'), ('FMRIPREP', fmriprep, 'page')],
                'hcptrt': [('FMRIPREP', fmriprep, 'page')],
            },
        )
        rows = {r['dataset']: r for r in _render_dataset_table(discovery)}
        friends = next(v for k, v in rows.items() if 'friends' in k)
        hcptrt = next(v for k, v in rows.items() if 'hcptrt' in k)
        assert '<https://dash.cneuromod.ca/friends/>' in friends['DASH']
        assert '<https://github.com/courtois-neuromod/friends.fmriprep>' in friends['FMRIPREP']
        assert hcptrt['DASH'] == ''
