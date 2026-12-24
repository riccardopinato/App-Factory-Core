#!/usr/bin/env python3
"""Phase 2 local review validator/renderer. No publication or deployment authority."""
from __future__ import annotations

import argparse
import ctypes
import errno
from datetime import date
import hashlib
import html
import ipaddress
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PORTAL = HERE.parent
REPO_ROOT = HERE.parents[2]
MAX_BYTES = 256 * 1024
DRAFT_STATE = "DRAFT_NOT_PUBLISHABLE"
REVIEW_STATE = "APPROVED_FOR_LOCAL_PREVIEW"
PREVIEW_STATE = "PRIVATE_REVIEW_ONLY_NOT_PUBLISHABLE"
DRAFT_FIELDS = {
    "slug", "name", "repository", "source_sha", "apk_sha256", "aab_sha256",
    "package_id", "version_name", "version_code", "candidate_evidence_url",
    "signing_scope", "legal_operator", "privacy_contact", "effective_date",
    "review_reference", "publication_url", "open_gates", "policy",
}
APPROVAL_FIELDS = {
    "slug", "state", "draft_sha256", "policy_sha256", "source_sha", "apk_sha256",
    "aab_sha256", "legal_operator", "privacy_contact", "effective_date",
    "review_reference", "publication_url", "gate_reviews", "approval_sha256",
}

# Verified INTERNAL candidates from the release evidence of 2026-12-24.
# These pins identify the reviewed bytes only; they do not certify legal/Store
# approval, backup/physical QA, or an eventual Play-signed artifact.
CANDIDATES = {
    "tabletop-motion-alarm": {
        "name": "Tabletop Motion Alarm",
        "repository": "riccardopinato/Tabletop-Motion-Alarm",
        "source_sha": "ff6987f83463ff1a506d503edcaf01aa4d0afa89",
        "apk_sha256": "110b996334c65bc78a699a8af7dd188e78750af771265556671b5107633f1399",
        "aab_sha256": "efd9b4bad65cb39a437c8cd0671dd0f396ce8edaf2d69de6c619287bd87c035c",
        "package_id": "com.riccardopinato.tabletopalarm",
        "version_name": "1.0.0",
        "version_code": 6,
        "candidate_evidence_url": "https://github.com/riccardopinato/Tabletop-Motion-Alarm/actions/runs/51571714670",
        "signing_scope": "INTERNAL",
    },
    "rotate-180": {
        "name": "Rotate 180°",
        "repository": "riccardopinato/180FlipCharge",
        "source_sha": "f24811273af09c8dffe596480f9b0ac4e8be43e6",
        "apk_sha256": "76530ae3a2b302d82b237ebf29c13f272633fd1a43ecda9de4c5d2ad0a8215d5",
        "aab_sha256": "c6cbed680271b89e0b49136d74d0b525cd83682ad80e42f5370fda6802ea54cb",
        "package_id": "com.flipcharge.app",
        "version_name": "0.8.4",
        "version_code": 14,
        "candidate_evidence_url": "https://github.com/riccardopinato/180FlipCharge/actions/runs/51565866838",
        "signing_scope": "INTERNAL",
    },
}
LOCALES = ("it", "en")


class Invalid(ValueError):
    """Malformed or inconsistent review inputs."""


class Blocked(ValueError):
    """Safety boundary (no deployment/overwrite/in-repository output)."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def no_constant(value):
    raise Invalid("nonfinite JSON value: " + value)


def read_json(path):
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "input exceeds 256 KiB")
    return json.loads(
        data.decode("utf-8"),
        object_pairs_hook=strict_object,
        parse_constant=no_constant,
    )


def canonical_sha256(value):
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def keys(value, expected, label):
    require(isinstance(value, dict) and set(value) == expected, label + ": unexpected/missing fields")


def plain(value, label, max_len=8000):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= max_len,
            label + ": invalid/nonblank text required")
    require(not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value),
            label + ": control or invalid Unicode characters")
    require(value == value.strip(), label + ": leading/trailing whitespace")
    return value


def text_list(value, label, max_items=30):
    require(isinstance(value, list) and 1 <= len(value) <= max_items, label + ": invalid text list")
    for item in value:
        plain(item, label)


def valid_email(value, label):
    plain(value, label, 254)
    require(bool(re.fullmatch(r"[A-Za-z0-9._%+!-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", value)),
            label + ": expected an email address")


def valid_date(value):
    plain(value, "effective_date", 10)
    require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)), "effective_date must be YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise Invalid("effective_date is not a real calendar date") from exc


def https_url(value, label, allow_fragment=False):
    plain(value, label, 512)
    require(value.startswith("https://") and all(32 < ord(c) < 127 for c in value),
            label + ": exact HTTPS URL required")
    require(not any(c in value for c in ("\\", "%", "?")), label + ": unsafe URL")
    require(allow_fragment or "#" not in value, label + ": fragments forbidden")
    try:
        url = urlsplit(value)
        host = url.hostname
        port = url.port
    except ValueError as exc:
        raise Invalid(label + ": malformed URL") from exc
    require(bool(host) and url.netloc == host and port is None and not url.username
            and not url.password and not url.query
            and (not url.fragment or allow_fragment and bool(re.fullmatch(r"[a-zA-Z0-9._-]+", url.fragment))),
            label + ": credentials, alternate ports, fragments and query forbidden")
    require(bool(re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", host))
            and not host.endswith((".localhost", ".local", ".internal", ".invalid", ".test", ".onion")),
            label + ": a public-style DNS name is required")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise Invalid(label + ": literal IP addresses forbidden")
    require("//" not in url.path and all(piece not in (".", "..") for piece in url.path.split("/")),
            label + ": unsafe path")
    return url


def validate_publication_url(value, slug):
    url = https_url(value, "publication_url")
    require(url.path in (f"/{slug}.html", f"/privacy/{slug}.html"),
            "publication_url must use that app's stable HTML path")
    return value


def validate_review_reference(value):
    # This syntax gate is not proof of authenticity. A human must still verify
    # the referenced approval and its authority out of band.
    url = https_url(value, "review_reference", allow_fragment=True)
    require(bool(url.path.strip("/")), "review_reference must identify specific evidence")


def validate_policy(policy):
    keys(policy, set(LOCALES), "policy languages")
    for lang in LOCALES:
        doc = policy[lang]
        keys(doc, {"title", "sections"}, "policy." + lang)
        plain(doc["title"], lang + " title", 160)
        sections = doc["sections"]
        require(isinstance(sections, list) and 3 <= len(sections) <= 25,
                lang + ": at least three, at most 25 sections required")
        seen = set()
        for section in sections:
            keys(section, {"heading", "paragraphs"}, lang + " section")
            heading = plain(section["heading"], "heading", 160)
            require(heading.casefold() not in seen, "duplicate section heading")
            seen.add(heading.casefold())
            text_list(section["paragraphs"], "paragraphs")


def phase1_globals():
    # Reuse the canonical helper without modifying the Phase 1 implementation
    # or importing it under a name that creates bytecode in the repository.
    return runpy.run_path(str(PORTAL / "build.py"), run_name="phase1_readonly")


def validate_drafts(payload, phase1_catalog):
    phase1 = phase1_globals()
    errors = phase1["check_catalog"](phase1_catalog)
    require(not errors, "Phase 1 staging contract invalid: " + "; ".join(errors))
    staged = {app["slug"]: app for app in phase1_catalog["apps"]}
    keys(payload, {"schema_version", "state", "apps"}, "draft packet")
    require(type(payload["schema_version"]) is int and payload["schema_version"] == 2,
            "draft schema_version must be 2")
    require(payload["state"] == DRAFT_STATE, "draft packet must remain non-publishable")
    apps = payload["apps"]
    require(isinstance(apps, list) and len(apps) == len(CANDIDATES), "exactly two draft slots required")
    by_slug = {}
    for record in apps:
        keys(record, DRAFT_FIELDS, "draft app")
        slug = plain(record["slug"], "slug", 80)
        require(slug in CANDIDATES and slug not in by_slug, "unknown or duplicate draft app")
        pin = CANDIDATES[slug]
        require(type(record["version_code"]) is int, "version_code must be an integer")
        require(all(record[key] == expected for key, expected in pin.items()),
                slug + ": candidate evidence/identity mismatch")
        require(all(staged[slug][key] == record[key] for key in ("name", "repository", "package_id")),
                slug + ": Phase 1 identity mismatch")
        plain(record["legal_operator"], "legal_operator", 160)
        valid_email(record["privacy_contact"], "privacy_contact")
        require(all(record[field] is None for field in ("effective_date", "review_reference", "publication_url")),
                "staging must not contain a claimed review, effective date or public URL")
        text_list(record["open_gates"], "open_gates")
        require(len(set(record["open_gates"])) == len(record["open_gates"]), "duplicate open gate")
        validate_policy(record["policy"])
        by_slug[slug] = record
    require(set(by_slug) == set(CANDIDATES), "missing initial app slot")
    return by_slug


def validate_approvals(packet, drafts):
    keys(packet, {"schema_version", "state", "records"}, "approval packet")
    require(type(packet["schema_version"]) is int and packet["schema_version"] == 2,
            "approval schema_version must be 2")
    require(packet["state"] == REVIEW_STATE, "approval packet is DRAFT/HOLD or not explicitly local-review approved")
    records = packet["records"]
    require(isinstance(records, list) and 1 <= len(records) <= len(CANDIDATES),
            "approval packet must select one or both initial slots")
    seen = set()
    urls = set()
    approved = []
    for record in records:
        keys(record, APPROVAL_FIELDS, "approval record")
        slug = plain(record["slug"], "slug", 80)
        require(slug in drafts and slug not in seen, "unknown or duplicate approved app")
        require(record["state"] == REVIEW_STATE, "record is DRAFT/HOLD or not explicitly local-review approved")
        draft = drafts[slug]
        require(record["draft_sha256"] == canonical_sha256(draft), slug + ": draft digest mismatch")
        require(record["policy_sha256"] == canonical_sha256(draft["policy"]), slug + ": policy text digest mismatch")
        for field in ("source_sha", "apk_sha256", "aab_sha256", "legal_operator", "privacy_contact"):
            require(record[field] == draft[field], slug + ": mismatch in " + field)
        valid_date(record["effective_date"])
        validate_review_reference(record["review_reference"])
        gate_reviews = record["gate_reviews"]
        require(isinstance(gate_reviews, list) and len(gate_reviews) == len(draft["open_gates"]),
                slug + ": review disposition required for each open gate")
        for gate, disposition in zip(draft["open_gates"], gate_reviews):
            keys(disposition, {"gate", "disposition", "review_reference"}, "gate review")
            require(disposition["gate"] == gate, "gate review does not match draft gate")
            require(disposition["disposition"] in ("REVIEWED_FOR_LOCAL_PREVIEW", "OPEN_PUBLICATION_BLOCKER"),
                    "invalid gate disposition")
            validate_review_reference(disposition["review_reference"])
        url = validate_publication_url(record["publication_url"], slug)
        require(url not in urls, "duplicate intended publication URL")
        sealed_fields = {k: v for k, v in record.items() if k != "approval_sha256"}
        require(record["approval_sha256"] == canonical_sha256(sealed_fields),
                slug + ": approval record digest mismatch")
        seen.add(slug)
        urls.add(url)
        approved.append((draft, record))
    return sorted(approved, key=lambda pair: pair[0]["slug"])


def esc(value):
    return html.escape(str(value), quote=True)


def document(title, contents):
    return f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="stylesheet" href="style.css">
<title>{esc(title)} — PRIVATE REVIEW ONLY</title></head>
<body><header><div class="container"><span class="brand">App Factory · Revisione privata</span></div></header>
<main class="container">
<div class="status" role="note"><strong>SOLO REVISIONE PRIVATA — NON PUBBLICARE</strong>
<p>Non è un'informativa pubblicata né una prova di conformità o approvazione Google Play. Approvazione e riferimenti sono dichiarati dal revisore, non autenticati da questo programma.</p>
<p lang="en">PRIVATE REVIEW ONLY — DO NOT PUBLISH. Approval references are supplied by the reviewer, not authenticated by this program.</p></div>
{contents}
</main><footer><div class="container">Anteprima offline · Nessun tracker, script, cookie o account · Non distribuire</div></footer></body></html>
"""


def app_page(draft, review):
    parts = [
        '<nav><a href="index.html">Indice revisione privata</a></nav>',
        f'<h1>{esc(draft["name"])}</h1>',
        f'<p class="muted">{esc(draft["package_id"])} · {esc(draft["version_name"])} ({draft["version_code"]}) · INTERNAL</p>',
        '<section class="card"><h2>Dati indicati dal revisore</h2>'
        f'<p>Titolare / Operator: {esc(review["legal_operator"])}</p>'
        f'<p>Contatto / Contact: {esc(review["privacy_contact"])}</p>'
        f'<p>Data proposta / Intended effective date: {esc(review["effective_date"])}</p>'
        f'<p>URL previsto (non verificato): {esc(review["publication_url"])}</p></section>',
    ]
    for lang in LOCALES:
        policy = draft["policy"][lang]
        parts.append(f'<section lang="{lang}"><h2>{esc(policy["title"])}</h2>')
        for section in policy["sections"]:
            paragraphs = "".join(f"<p>{esc(p)}</p>" for p in section["paragraphs"])
            parts.append(f'<section class="card"><h3>{esc(section["heading"])}</h3>{paragraphs}</section>')
        parts.append("</section>")
    gates = "".join(
        f'<li>{esc(gate["gate"])} — {esc(gate["disposition"])}</li>'
        for gate in review["gate_reviews"]
    )
    parts.append(f'<section class="card"><h2>Gate non chiusi da questa revisione</h2><ul>{gates}</ul></section>')
    return document(draft["name"], "\n".join(parts))


def make_files(approved):
    parts = ["<h1>Indice revisione privata</h1>",
             "<p>Solo i record esplicitamente selezionati nel pacchetto di revisione. La pubblicazione è disabilitata.</p>"]
    files = {"style.css": phase1_globals()["CSS"], "robots.txt": "User-agent: *\nDisallow: /\n"}
    records = []
    for draft, review in approved:
        slug = draft["slug"]
        files[f"{slug}.html"] = app_page(draft, review)
        parts.append(f'<section class="card"><h2><a href="{slug}.html">{esc(draft["name"])}</a></h2></section>')
        records.append({
            "slug": slug,
            "source_sha": review["source_sha"],
            "apk_sha256": review["apk_sha256"],
            "aab_sha256": review["aab_sha256"],
            "draft_sha256": review["draft_sha256"],
            "policy_sha256": review["policy_sha256"],
            "approval_sha256": review["approval_sha256"],
            "preview_html_sha256": hashlib.sha256(files[f"{slug}.html"].encode("utf-8")).hexdigest(),
        })
    files["index.html"] = document("Indice", "\n".join(parts))
    files["review-manifest.json"] = json.dumps(
        {"state": PREVIEW_STATE, "records": records, "publication_authorized": False,
         "approval_authenticity_verified": False}, indent=2, ensure_ascii=False
    ) + "\n"
    return files


def outside_repo(path, label):
    resolved = path.resolve()
    if resolved == REPO_ROOT or REPO_ROOT in resolved.parents:
        raise Blocked(label + " must be outside the Git repository")
    return resolved


def rename_no_replace(source, target):
    """Atomic directory move with an OS-enforced destination no-clobber gate."""
    if os.name == "nt":
        try:
            os.rename(source, target)  # Windows refuses an existing destination.
        except FileExistsError as exc:
            raise Blocked("output path occupied during preparation") from exc
        return
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        renameat2 = getattr(libc, "renameat2", None)
        if renameat2 is None:
            raise Blocked("atomic no-replace directory move is unavailable")
        renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                              ctypes.c_char_p, ctypes.c_uint]
        renameat2.restype = ctypes.c_int
        # Linux AT_FDCWD=-100, RENAME_NOREPLACE=1. Never silently fall back
        # to posix rename, which can replace an existing empty directory.
        if renameat2(-100, os.fsencode(source), -100, os.fsencode(target), 1) != 0:
            error = ctypes.get_errno()
            if error == errno.EEXIST:
                raise Blocked("output path occupied during preparation")
            if error in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
                raise Blocked("filesystem lacks atomic no-replace directory move")
            raise OSError(error, os.strerror(error), str(target))
        return
    raise Blocked("this platform has no qualified atomic no-replace directory move")


def write_preview(out, files):
    if os.path.lexists(out):
        raise Blocked("output path already exists")
    target = outside_repo(out, "output")
    if os.path.lexists(target):
        raise Blocked("output path already exists")
    if not target.parent.is_dir():
        raise Blocked("output parent must exist")
    # Use a private, already-existing parent controlled by the local reviewer.
    # No partial directory is exposed at the requested destination. A
    # filesystem or platform without no-clobber rename fails closed.
    stage = Path(tempfile.mkdtemp(prefix=".legal-phase2-", dir=target.parent))
    moved = False
    try:
        for name, value in sorted(files.items()):
            # Names come from fixed filenames and the pinned app allowlist.
            require(Path(name).name == name and "/" not in name and "\\" not in name,
                    "invalid generated filename")
            (stage / name).write_bytes(value.encode("utf-8"))
        outside_repo(target, "output")
        rename_no_replace(stage, target)
        moved = True
    finally:
        if not moved and stage.exists():
            shutil.rmtree(stage)
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-drafts", action="store_true")
    mode.add_argument("--check-approval", action="store_true")
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--publish", action="store_true", help="always blocked")
    parser.add_argument("--drafts", type=Path, default=HERE / "draft_policies.json")
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.publish:
        print("BLOCKED: Phase 2 preparation never publishes or deploys.", file=sys.stderr)
        return 3
    try:
        if args.check_drafts:
            require(args.approval is None and args.out is None, "--check-drafts takes no approval or output")
        else:
            require(args.approval is not None, "external approval packet required")
            require((args.out is not None) == args.preview, "only --preview takes required --out")
        drafts = validate_drafts(read_json(args.drafts), read_json(PORTAL / "catalog.json"))
        if args.check_drafts:
            for slug, draft in sorted(drafts.items()):
                print(f"{slug} DRAFT_SHA256={canonical_sha256(draft)} POLICY_SHA256={canonical_sha256(draft['policy'])}")
            print("PASS: two source/candidate-scoped drafts; PUBLICATION BLOCKED")
            return 0
        approval_path = outside_repo(args.approval, "approval input")
        approved = validate_approvals(read_json(approval_path), drafts)
        if args.check_approval:
            print(f"PASS: {len(approved)} consistent external local-review record(s); approval authenticity not verified")
            return 0
        target = write_preview(args.out, make_files(approved))
        print(f"PRIVATE REVIEW ONLY: {len(approved)} local app page(s) in {target}; PUBLICATION BLOCKED")
        return 0
    except Blocked as exc:
        print("BLOCKED:", exc, file=sys.stderr)
        return 3
    except (OSError, ValueError, UnicodeError) as exc:
        print("INVALID:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
