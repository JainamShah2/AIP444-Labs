from pathlib import Path

from jinja2 import Environment, select_autoescape

from src.agents.grader import Scorecard


_TEMPLATE = """\
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Interview report - {{ scorecard.target_role or "Interview" }}</title>
  <style>
    :root { color-scheme: light; --ink: #172033; --muted: #596579; --line: #dce2ea; --accent: #244b83; --good: #176b44; --bad: #a42a2a; }
    body { margin: 0; background: #f3f5f8; color: var(--ink); font: 16px/1.55 system-ui, sans-serif; }
    main { max-width: 1000px; margin: 32px auto; padding: 0 20px 48px; }
    h1, h2, h3 { line-height: 1.2; }
    h1 { margin-bottom: 4px; }
    h2 { margin-top: 0; }
    .subtitle, .muted { color: var(--muted); }
    .card { background: white; border: 1px solid var(--line); border-radius: 12px; padding: 22px; margin: 18px 0; box-shadow: 0 2px 8px #1720330b; }
    .summary-grid, .score-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
    .metric { background: #f7f9fc; border-radius: 8px; padding: 12px; }
    .metric strong { display: block; font-size: 1.15rem; }
    .stages { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 14px; }
    .stage, .badge { border-radius: 999px; padding: 3px 10px; font-size: .85rem; font-weight: 650; }
    .stage { background: #e9eff8; color: var(--accent); }
    .badge.valid { background: #e1f4e9; color: var(--good); }
    .badge.invalid { background: #fde7e7; color: var(--bad); }
    .question { border-top: 1px solid var(--line); padding-top: 18px; margin-top: 18px; }
    .question:first-of-type { border-top: 0; padding-top: 0; }
    .label { color: var(--muted); font-size: .9rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
    .answer, blockquote { white-space: pre-wrap; overflow-wrap: anywhere; }
    blockquote { margin: 8px 0; padding: 10px 14px; border-left: 3px solid var(--accent); background: #f7f9fc; }
    ul { padding-left: 22px; }
    @media print { body { background: white; } main { margin: 0 auto; } .card { box-shadow: none; break-inside: avoid; } }
  </style>
</head>
<body>
<main>
  <header>
    <p class="label">Interview practice report</p>
    <h1>{{ scorecard.target_role or "Target interview" }}</h1>
    <p class="subtitle">
      {% if scorecard.company %}{{ scorecard.company }} · {% endif %}
      {{ scorecard.session_date }} · Session {{ scorecard.session_id }}
    </p>
  </header>

  <section class="card">
    <h2>Session summary</h2>
    <div class="summary-grid">
      <div class="metric"><span class="muted">Target role</span><strong>{{ scorecard.target_role or "Not specified" }}</strong></div>
      <div class="metric"><span class="muted">Company</span><strong>{{ scorecard.company or "Not specified" }}</strong></div>
      <div class="metric"><span class="muted">Date</span><strong>{{ scorecard.session_date }}</strong></div>
      <div class="metric">
        <span class="muted">Total session cost{% if scorecard.session_cost_source == "estimated" %} (estimated){% endif %}</span>
        <strong>{% if scorecard.session_cost_usd is not none %}${{ "%.6f"|format(scorecard.session_cost_usd) }}{% else %}Unavailable{% endif %}</strong>
      </div>
    </div>
    <h3>Average score by dimension</h3>
    <div class="score-grid">
      {% for dimension, value in scorecard.average_scores.items() %}
      <div class="metric"><span class="muted">{{ dimension|replace("_", " ")|title }}</span><strong>{% if value is not none %}{{ "%.2f"|format(value) }} / 5{% else %}N/A{% endif %}</strong></div>
      {% endfor %}
    </div>
    <div class="stages">
      {% for stage in scorecard.stages %}<span class="stage">{{ stage|replace("_", " ")|title }}</span>{% endfor %}
    </div>
  </section>

  <section class="card">
    <h2>Question review</h2>
    {% for exchange in scorecard.exchanges %}
    <article class="question">
      <p class="label">{{ exchange.stage|replace("_", " ")|title }} · {{ exchange.qid }}</p>
      <h3>{{ exchange.main_question }}</h3>
      {% if exchange.followups %}
      <p class="label">Follow-ups</p>
      <ul>{% for followup in exchange.followups %}<li>{{ followup }}</li>{% endfor %}</ul>
      {% endif %}
      <p class="label">Candidate answers</p>
      {% for answer in exchange.answers %}<p class="answer">{{ answer }}</p>{% else %}<p class="muted">No answer recorded.</p>{% endfor %}
      {% if exchange.scores %}
      <div class="score-grid">
        {% for dimension, value in exchange.scores.items() %}
        <div class="metric"><span class="muted">{{ dimension|replace("_", " ")|title }}</span><strong>{% if value is not none %}{{ value }} / 5{% else %}N/A{% endif %}</strong></div>
        {% endfor %}
      </div>
      <p class="label">Evidence quote
        {% if exchange.quote_valid is sameas true %}<span class="badge valid">Valid</span>
        {% elif exchange.quote_valid is sameas false %}<span class="badge invalid">Invalid</span>
        {% else %}<span class="badge invalid">Not verified</span>{% endif %}
      </p>
      {% if exchange.verbatim_quote %}<blockquote>{{ exchange.verbatim_quote }}</blockquote>{% else %}<p class="muted">No quote provided.</p>{% endif %}
      <p class="label">Improvement suggestion</p>
      <p>{{ exchange.improvement_suggestion or "No suggestion provided." }}</p>
      {% endif %}
    </article>
    {% else %}
    <p class="muted">No interview questions were recorded.</p>
    {% endfor %}
  </section>

  <section class="card">
    <h2>What to practice</h2>
    <h3>Top strength</h3>
    <p>{{ scorecard.top_strength }}</p>
    <h3>Top weakness</h3>
    <p>{{ scorecard.top_weakness }}</p>
    <h3>Practice items</h3>
    <ul>
      {% for item in scorecard.practice_items %}
      <li><strong>{{ item.title }}</strong> — {{ item.action }}
        {% if item.probe_reference %}<span class="muted">Related probe: {{ item.probe_reference }}</span>{% endif %}
      </li>
      {% endfor %}
    </ul>
  </section>
</main>
</body>
</html>
"""

_ENVIRONMENT = Environment(
    autoescape=select_autoescape(default=True),
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_interview_report(
    scorecard: Scorecard,
    output_path: str | Path,
) -> Path:
    """Render a self-contained, autoescaped HTML interview report."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    rendered = _ENVIRONMENT.from_string(_TEMPLATE).render(
        scorecard=scorecard.model_dump(mode="python")
    )
    temporary_path = destination.with_suffix(destination.suffix + ".tmp")
    temporary_path.write_text(rendered, encoding="utf-8")
    temporary_path.replace(destination)
    return destination
