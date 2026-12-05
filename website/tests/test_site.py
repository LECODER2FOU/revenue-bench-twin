"""Guard section order, source-linked evidence, and missing-measurement semantics."""
import importlib.util
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('website_build', ROOT / 'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sections = []
        self.assets = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ['section', 'footer'] and 'id' in attrs:
            self.sections.append(attrs['id'])
        if tag in ['link', 'script']:
            ref = attrs.get('src') or attrs.get('href')
            if ref:
                self.assets.append(ref)
        if tag == 'a':
            self.links.append(attrs.get('href', ''))


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data.json').read_text(encoding='utf-8'))
        cls.html = build.render(cls.data)
        cls.page = Page()
        cls.page.feed(cls.html)

    def test_approved_section_order(self):
        self.assertEqual(self.page.sections, ['hero', 'problem', 'twins', 'tasks', 'method', 'results', 'limitations', 'next', 'credit'])

    def test_all_assets_are_local_and_present(self):
        for asset in self.page.assets:
            with self.subTest(asset=asset):
                self.assertNotIn('://', asset)
                self.assertTrue((ROOT / asset).is_file())

    def test_task_links_resolve_to_published_source(self):
        for task in self.data['tasks']:
            self.assertTrue((ROOT.parent / 'tasks' / task['slug'] / 'README.md').is_file())
            self.assertIn(f'/tasks/{task["slug"]}', self.html)

    def test_unmeasured_tasks_are_null_not_zeros(self):
        measured = {key: [task for task in self.data['tasks'] if task[key] is not None]
                    for key in ['glm', 'kimi', 'deepseek']}
        self.assertEqual([len(measured[key]) for key in measured], [10, 3, 2])
        self.assertTrue(all(task['kimi'] > 0 for task in measured['kimi']))
        self.assertTrue(all(task['deepseek'] > 0 for task in measured['deepseek']))
        kimi = re.search(r'<ul id="coverage-list".*?>(.*?)</ul>', self.html, re.S).group(1)
        self.assertEqual(kimi.count('class="unmeasured">not measured'), 7)

    def test_no_javascript_coverage_is_model_specific(self):
        self.assertIn('<select id="coverage-model" disabled>', self.html)
        deepseek = re.search(r'<ul id="deepseek-coverage".*?>(.*?)</ul>', self.html, re.S).group(1)
        self.assertEqual(deepseek.count('class="unmeasured">not measured'), 8)
        self.assertIn('<span>halden-agreed</span><span class="">0.44</span>', deepseek)
        self.assertIn('<span>veda-cancelled</span><span class="">0.42</span>', deepseek)

    def test_only_two_shared_tasks_are_compared(self):
        shared = [task['id'] for task in self.data['tasks']
                  if all(task[key] is not None for key in ['glm', 'kimi', 'deepseek'])]
        self.assertEqual(shared, ['halden-agreed', 'veda-cancelled'])
        table = re.search(r'<table class="shared-table".*?>(.*?)</table>', self.html, re.S).group(1)
        self.assertEqual(table.count('<tr>'), 3)
        for task in shared:
            self.assertIn(task, table)

    def test_glm_partial_scores_match_source_results(self):
        source = (ROOT.parent / 'RESULTS.md').read_text(encoding='utf-8')
        for task in self.data['tasks']:
            row = next(line for line in source.splitlines() if line.startswith('| ' + task['slug'] + ' |'))
            partial = float(row.split('|')[2].strip())
            self.assertEqual(task['glm'], partial)

    def test_briefing_interpretation_remains_qualified(self):
        self.assertIn('consistent with missing the fact that flips the action', self.html)
        self.assertIn('the specific cause is not confirmed', self.html)
        self.assertIn('inferred, not confirmed', self.html)

    def test_task_and_pair_passes_are_not_inferred_from_partial_credit(self):
        passed = set(self.data['glm_passed_tasks'])
        self.assertEqual(passed, {'plan-ai-downsizing-renewal-briefing-done'})
        self.assertEqual(sum(all(pair[member] in passed for member in ['a', 'b'])
                             for pair in self.data['pairs']), 0)
        self.assertTrue(any(task['glm'] > 0 and task['slug'] not in passed
                            for task in self.data['tasks']))
        self.assertIn('every critical item on the CRM tasks', self.html)
        self.assertIn('every rubric item on the file-only tasks', self.html)

    def test_build_succeeds_under_ascii_locale(self):
        environment = dict(os.environ, LC_ALL='C', PYTHONUTF8='0', PYTHONCOERCECLOCALE='0')
        result = subprocess.run([sys.executable, str(ROOT / 'build.py')],
                                env=environment, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', errors='replace'))
        rendered = (ROOT / 'dist' / 'index.html').read_text(encoding='utf-8')
        self.assertIn('A critical item failed · reward 0', rendered)


if __name__ == '__main__':
    unittest.main()
