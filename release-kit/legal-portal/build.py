#!/usr/bin/env python3
"""Offline draft portal validator and preview renderer. Never publishes policy pages."""
import argparse
import html
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
EXPECTED_SLUGS = {"rotate-180", "send-to-pc", "battery-guard",
                  "android-omni-cleaner", "tasteai", "pdf-unifier",
                  "tabletop-motion-alarm", "framelab", "gallerydrift",
                  "cooking-anime", "world-days",
                  "trailpath", "adaptive-landscape-android", "parentsai",
                  "focussense", "notification-control", "notes-ecosistema",
                  "corpo-umano", "pocket-guard", "phone-guard", "cashmate-ai",
                  "camperboss", "art-drift", "annas-diary", "wonderlog"}
LEGAL_NULL = ("legal_operator", "privacy_contact", "effective_date",
              "review_reference", "publication_url")
FIELDS = {"slug", "name", "repository", "commit", "source", "package_id",
          "state", "sections", "open_gates", *LEGAL_NULL}
CSS = """
:root { color-scheme: light; font-family: system-ui,-apple-system,Segoe UI,sans-serif;
  background: #f7f8fb; color: #17243c; line-height: 1.65; }
* { box-sizing: border-box; }
body { margin: 0; } a { color: #184eb5; }
a:focus-visible { outline: 3px solid #3475ff; outline-offset: 3px; }
.container { width: min(840px, calc(100% - 36px)); margin: 0 auto; }
header { background: #0e223c; color: #fff; padding: 22px 0; }
header a { color: #d7eaff; } header .brand { font-weight: 750; letter-spacing: -.025em; }
main { padding: 36px 0 64px; }
.status { border-left: 5px solid #aa5a04; padding: 14px 18px; background: #fff4e5;
  margin: 0 0 28px; border-radius: 0 10px 10px 0; }
h1 { font-size: clamp(1.7rem, 5vw, 2.45rem); line-height: 1.15; letter-spacing: -.035em; }
h2 { font-size: 1.18rem; margin-top: 0; }
.card { border: 1px solid #dfe5ec; background: #fff; border-radius: 16px;
  padding: clamp(18px, 4vw, 28px); margin: 16px 0; }
.card p:last-child { margin-bottom: 0; }
ul { padding-left: 1.2rem; }
.muted { color: #506075; }
.note { font-size: .9rem; }
footer { border-top: 1px solid #d7e0e9; padding: 28px 0 50px; color: #506075; }
@media print { header { color: #17243c; background: white; }
  .status { border: 2px solid #ae6600; } .card { break-inside: avoid; } }
"""

def check_catalog(data):
    problems = []
    if not isinstance(data, dict):
        return ["catalog must be an object"]
    if set(data) != {"schema_version", "portal", "release_status",
                     "factory_baseline", "apps"}:
        problems.append("catalog keys invalid")
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        problems.append("schema_version must equal 1")
    if data.get("release_status") != "STAGING_ONLY":
        problems.append("portal release_status must remain STAGING_ONLY")
    if not isinstance(data.get("portal"), str) or not data["portal"].strip():
        problems.append("portal name missing")
    if not re.fullmatch(r"[a-f0-9]{40}", str(data.get("factory_baseline", ""))):
        problems.append("factory baseline SHA invalid")
    apps = data.get("apps")
    if not isinstance(apps, list):
        return problems + ["apps must be an array"]
    seen = set()
    for i, app in enumerate(apps):
        tag = f"apps[{i}]"
        if not isinstance(app, dict):
            problems.append(f"{tag} must be an object")
            continue
        if set(app) != FIELDS:
            problems.append(f"{tag} fields invalid")
        slug = app.get("slug")
        if not isinstance(slug, str) or slug not in EXPECTED_SLUGS:
            problems.append(f"{tag}.slug invalid")
        elif slug in seen:
            problems.append(f"duplicate slug {slug}")
        else:
            seen.add(slug)
        for key in ("name", "repository", "source", "package_id"):
            if not isinstance(app.get(key), str) or not app[key].strip():
                problems.append(f"{tag}.{key} missing")
        if not re.fullmatch(r"[a-f0-9]{40}", str(app.get("commit", ""))):
            problems.append(f"{tag}.commit must be a full Git SHA")
        if app.get("state") != "DRAFT_NOT_PUBLISHABLE":
            problems.append(f"{tag} must remain DRAFT_NOT_PUBLISHABLE")
        for key in LEGAL_NULL:
            if app.get(key, object()) is not None:
                problems.append(f"{tag}.{key} must remain null in Phase 1")
        sections = app.get("sections")
        if not isinstance(sections, list) or len(sections) < 3:
            problems.append(f"{tag}.sections requires at least three sections")
        else:
            for n, section in enumerate(sections):
                if not isinstance(section, dict) or set(section) != {"heading", "paragraphs"}:
                    problems.append(f"{tag}.sections[{n}] invalid")
                    continue
                if not isinstance(section["heading"], str) or not section["heading"].strip():
                    problems.append(f"{tag}.sections[{n}].heading invalid")
                paragraphs = section["paragraphs"]
                if not isinstance(paragraphs, list) or not paragraphs or not all(
                    isinstance(p, str) and p.strip() for p in paragraphs
                ):
                    problems.append(f"{tag}.sections[{n}].paragraphs invalid")
        gates = app.get("open_gates")
        if not isinstance(gates, list) or not gates or not all(
            isinstance(g, str) and g.strip() for g in gates
        ):
            problems.append(f"{tag}.open_gates invalid")
        repo = app.get("repository")
        if isinstance(repo, str) and not re.fullmatch(r"riccardopinato/[A-Za-z0-9._-]+", repo):
            problems.append(f"{tag}.repository invalid")
        source = app.get("source")
        if isinstance(source, str) and (
            source.startswith("/") or ".." in Path(source).parts or
            not source.endswith((".md", ".kt"))
        ):
            problems.append(f"{tag}.source unsafe")
    if seen != EXPECTED_SLUGS:
        problems.append("exactly the twenty-five staging app slugs are required")
    return problems

def esc(value):
    return html.escape(str(value), quote=True)

def document(title, contents):
    return f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="stylesheet" href="style.css">
<title>{esc(title)} — BOZZA NON PUBBLICABILE</title></head>
<body><header><div class="container"><span class="brand">App Factory · Laboratorio legale</span></div></header>
<main class="container"><div class="status" role="note"><strong>BOZZA INTERNA — NON PUBBLICARE</strong>
<p>Questa anteprima riassume soltanto documenti del repository. Non è una Privacy Policy approvata, né una dichiarazione Data safety o un indirizzo valido per Google Play.</p></div>
{contents}</main><footer><div class="container">Anteprima offline · Nessun tracker, script, cookie o account · Non distribuire come documento legale</div></footer></body></html>
"""

def page(app):
    link = (f"https://github.com/{app['repository']}/blob/"
            f"{app['commit']}/{app['source']}")
    parts = [
        f'<nav><a href="index.html">Indice bozze</a></nav>',
        f'<h1>{esc(app["name"])}</h1>',
        f'<p class="muted">Scheda privacy preparatoria — {esc(app["package_id"])}</p>',
    ]
    for section in app["sections"]:
        paragraphs = "".join(f"<p>{esc(p)}</p>" for p in section["paragraphs"])
        parts.append(f'<section class="card"><h2>{esc(section["heading"])}</h2>{paragraphs}</section>')
    gates = "".join(f"<li>{esc(g)}</li>" for g in app["open_gates"])
    parts.append(f'<section class="card"><h2>Informazioni e prove ancora necessarie</h2><ul>{gates}</ul></section>')
    parts.append(
        '<section class="card note"><h2>Provenienza e limiti</h2>'
        f'<p>Fonte: <a href="{esc(link)}" target="_blank" rel="noopener noreferrer">'
        f'{esc(app["repository"])} · {esc(app["source"])} · {esc(app["commit"][:12])}</a>.</p>'
        "<p>Titolare, recapito privacy, data di efficacia, revisione finale e URL pubblico sono ancora non confermati. "
        "Verificare il comportamento della versione distribuita prima di utilizzare queste informazioni come policy.</p></section>"
    )
    return document(app["name"], "\n".join(parts))

def index(apps):
    blocks = [
        "<h1>Portale legale — anteprime interne</h1>",
        '<p class="muted">Venticinque bozze per verifica documentale. Nessuna è pronta per pubblicazione.</p>',
    ]
    for app in apps:
        blocks.append(
            f'<section class="card"><h2><a href="{esc(app["slug"])}.html">{esc(app["name"])}</a></h2>'
            f'<p class="muted">{esc(app["package_id"])} · DRAFT_NOT_PUBLISHABLE</p>'
            f'<p>{len(app["open_gates"])} aree di verifica aperte.</p></section>'
        )
    return document("Indice", "\n".join(blocks))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Validate staging content, no output")
    mode.add_argument("--preview", action="store_true", help="Build explicit internal preview")
    mode.add_argument("--publish", action="store_true", help="Always blocked in Phase 1")
    parser.add_argument("--catalog", type=Path, default=HERE / "catalog.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.publish:
        print("BLOCKED: Public legal policy deployment is disabled in Phase 1.", file=sys.stderr)
        return 3
    try:
        data = json.loads(args.catalog.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"INVALID: cannot read catalog: {err}", file=sys.stderr)
        return 2
    errors = check_catalog(data)
    if errors:
        for error in errors:
            print("INVALID:", error, file=sys.stderr)
        return 2
    if args.check:
        if args.out:
            print("INVALID: --check must not specify output", file=sys.stderr)
            return 2
        print("PASS: twenty-five source-scoped drafts; PUBLICATION BLOCKED; no legal compliance implied")
        return 0
    if not args.out:
        print("INVALID: --preview requires --out", file=sys.stderr)
        return 2
    target = args.out.resolve()
    if target == REPO_ROOT or REPO_ROOT in target.parents:
        print("BLOCKED: output must be outside the Git repository", file=sys.stderr)
        return 3
    if target.exists():
        print("BLOCKED: output directory must not already exist", file=sys.stderr)
        return 3
    target.mkdir(parents=True)
    (target / "style.css").write_text(CSS, encoding="utf-8")
    (target / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    (target / "index.html").write_text(index(data["apps"]), encoding="utf-8")
    for app in data["apps"]:
        (target / f'{app["slug"]}.html').write_text(page(app), encoding="utf-8")
    print(f"PREVIEW ONLY: generated {len(data['apps'])} app pages in {target}; not published.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
