"""Build the static benchmark site with no third-party dependencies."""
from html import escape
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
REPO = 'https://github.com/LECODER2FOU/revenue-bench-twin'


def task_link(slug, label=None):
    return f'<a href="{REPO}/tree/main/tasks/{escape(slug)}" target="_blank" rel="noopener">{escape(label or slug)} <span aria-hidden="true">↗</span></a>'


def render(data):
    cards = []
    for i, pair in enumerate(data['pairs'], 1):
        cards.append(f'''<article class="pair-card">
          <div class="card-top"><span class="mono">PAIR 0{i}</span><span class="tag">{escape(pair['category'])}</span></div>
          <h3>{escape(pair['name'])}</h3><p class="pair-fact">{escape(pair['fact'])}</p>
          <div class="pair-versions"><p><span class="twin-label">A</span>{escape(pair['aAction'])}</p><p><span class="twin-label alt">B</span>{escape(pair['bAction'])}</p></div>
          <details><summary>Explore {escape(pair['name'])} <span aria-hidden="true">+</span></summary><div class="task-links">{task_link(pair['a'])}{task_link(pair['b'])}</div></details>
        </article>''')
    rows = []
    pair_names = {pair[member]: pair['name'] for pair in data['pairs'] for member in ['a', 'b']}
    passed_tasks = set(data['glm_passed_tasks'])
    pair_passes = {pair['name']: all(pair[member] in passed_tasks for member in ['a', 'b']) for pair in data['pairs']}
    previous_group = None
    for task in data['tasks']:
        group = pair_names.get(task['slug'], 'Single tasks · upstream twins not included')
        if group != previous_group:
            if previous_group is not None:
                rows.append('</tbody>')
            pair_note = ''
            if group in pair_passes:
                pair_note = f'<span class="pair-result">Pair pass: {"passed" if pair_passes[group] else "not passed"}</span>'
            rows.append(f'<tbody aria-label="{escape(group)}"><tr class="pair-heading"><th scope="rowgroup" colspan="4">{escape(group)}{pair_note}</th></tr>')
            previous_group = group
        score = f"{task['glm']:.2f}"
        passed = task['slug'] in passed_tasks
        rows.append(f'''<tr><th scope="row">{task_link(task['slug'])}</th><td class="score-cell" data-label="Partial score"><span class="bar-track" aria-hidden="true"><span style="width:{task['glm'] * 100:g}%"></span></span><span class="mono">{score}</span></td><td data-label="Pass bar"><span class="status {"passed" if passed else ""}">{"Passed" if passed else "Not passed"}</span></td><td data-label="Published run note"><span class="status {escape(task['status'])}">{escape(task['note'])}</span></td></tr>''')
    if previous_group is not None:
        rows.append('</tbody>')
    shared = []
    for task in data['tasks']:
        if all(task[key] is not None for key in ['glm', 'kimi', 'deepseek']):
            shared.append(f'''<tr><th scope="row">{task_link(task['slug'])}</th><td data-label="GLM 5.4">{task['glm']:.2f}</td><td data-label="Kimi K3.1 Pro">{task['kimi']:.2f}</td><td data-label="DeepSeek V4.1 Flash">{task['deepseek']:.2f}</td></tr>''')
    def coverage_rows(model):
        rows = []
        for task in data['tasks']:
            score = 'not measured' if task[model] is None else f"{task[model]:.2f}"
            rows.append(f'<li><span>{escape(task["id"])}</span><span class="{"unmeasured" if task[model] is None else ""}">{score}</span></li>')
        return ''.join(rows)
    source = (ROOT / 'index.template.html').read_text(encoding='utf-8')
    for key, value in {'TASK_CARDS': ''.join(cards), 'GLM_ROWS': ''.join(rows), 'SHARED_ROWS': ''.join(shared), 'COVERAGE_ROWS': coverage_rows('kimi'), 'DEEPSEEK_ROWS': coverage_rows('deepseek')}.items():
        source = source.replace('{{' + key + '}}', value)
    if '{{' in source:
        raise ValueError('Unfilled template placeholder')
    return source


def main():
    data = json.loads((ROOT / 'data.json').read_text(encoding='utf-8'))
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    (dist / 'index.html').write_text(render(data), encoding='utf-8')
    shutil.copytree(ROOT / 'assets', dist / 'assets', dirs_exist_ok=True)
    shutil.copyfile(ROOT / 'data.json', dist / 'data.json')
    print(f'Built RevenueBench Twins: {len(data["tasks"])} tasks, {len(data["pairs"])} complete pairs -> {dist}')


if __name__ == '__main__':
    main()
