# RevenueBench Twins website

A dependency-free, responsive site presenting the benchmark's task pairs, method, early measurements, limitations, and next steps. All numbers come from the approved brief and the repository's results notes. Only the two shared tasks appear in a cross-model comparison; missing measurements remain `null` and render as “not measured”.

## Build and serve

Requires Python 3.10+; no packages, keys, model access, or benchmark execution are needed.

```sh
python3 website/build.py
python3 -m http.server 3001 --bind 0.0.0.0 --directory website/dist
```

Open http://localhost:3001. Only the built website directory is served, not the benchmark source or agent.

## Edit

- `index.template.html`: page content and the nine-section order.
- `data.json`: per-task measurements, run IDs, and task-pair descriptions. Use JSON `null`, never 0, for unmeasured model/task combinations.
- `assets/style.css`: layout, local fonts, light and dark themes, and mobile styles.
- `assets/app.js`: coverage inspector, theme control, and active navigation.
- `build.py`: renders tables/cards into static HTML, so all benchmark content works without JavaScript. JavaScript only enhances the coverage selector, theme toggle, and navigation state.

```sh
python3 -m unittest discover -s website/tests -v
```

The briefing cards are a condensed illustration grounded in the task README, not literal quoted emails. Results are a fixed snapshot. A model ranking, model-wide averages for incomplete runs, and comparisons to upstream partial scores are intentionally not presented.

Fonts: Geist and Geist Mono by Vercel, distributed under the SIL Open Font License; see `assets/OFL-Geist.txt` and `assets/OFL-Geist-Mono.txt`.
