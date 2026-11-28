"""ae_manifest · ae.io/v1alpha1 — declarative, human-root-first manifests for the Asimov walker.

Five kinds, one bundle:

    Robot     what body acts, which robot://asimov/<verb> it may use, in which mode (screen only here)
    Gateway   what the run may reach on the network (default: deny; same-origin GET only) and
              which credentials exist, by reference only (the agent never sees a value)
    Plan      a sealed ae.walk/0.1 walk for one page (url + DOM digest), with a budget
    Approval  the human's decision: who = HUMAN://ROOT, method = hold >= 900 ms, scope = one plan seal
    Receipt   what actually ran, chained by sha-256 (prev) to the receipt before it

Our own design (inspired by the shape of google/ax manifests, no AX code). JSON is canonical;
a minimal YAML subset is accepted here (block maps, lists, plain/quoted scalars). stdlib only.

Every tool in this repo REFUSES mode sim and physical: screen only. A physical Robot must also
declare spec.root.deadman: true to be well formed at all. No tool here ever creates an APPROVED
Approval: only a human hold on the page does.

El agente propone. El humano comprueba y decide.
"""
import copy, json, re
from datetime import datetime, timedelta, timezone

try:
    from . import walk_plan as wp
except ImportError:  # loaded as a top-level module (tests, scripts)
    import walk_plan as wp

API = "ae.io/v1alpha1"
KINDS = ("Robot", "Plan", "Approval", "Gateway", "Receipt")
AUTHORITY = wp.AUTHORITY
VERB_URI = "robot://asimov/"
BODIES = ("asimov-walker-sprite", "asimov-pet-atlas", "sim", "physical")
MODES = ("screen", "sim", "physical")
HOLD_MIN_MS = 900
MAX_STEPS = 8
MAX_TIMEOUT = 600
SEAL_ALG = "sha256/canon-json"
NAME_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]{0,61}[a-z0-9])?$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REF_RE = re.compile(r"^(vault|env|secret)://[A-Za-z0-9._/-]{1,200}$")
SECRET_KEYS = {"value", "secret", "token", "password", "apikey", "api_key", "key", "privatekey", "private_key"}


# ---------------------------------------------------------------- seal

def seal_body(doc):
    """What a seal covers: the whole document, with seal.sha256 removed (other seal fields stay)."""
    b = {k: v for k, v in doc.items() if k != "seal"}
    s = doc.get("seal")
    if isinstance(s, dict):
        b["seal"] = {k: v for k, v in s.items() if k != "sha256"}
    return b


def seal_sha256(doc):
    return wp.sha256(wp.canon(seal_body(doc)))


def seal(doc, **fields):
    doc = copy.deepcopy(doc)
    doc["seal"] = {"algorithm": SEAL_ALG, "authority": AUTHORITY, **fields}
    doc["seal"]["sha256"] = seal_sha256(doc)
    return doc


# ---------------------------------------------------------------- loading (JSON canonical, YAML subset)

def _scalar(s):
    s = s.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if s[0] in "[{\"":
        return json.loads(s)  # flow collections must be JSON-style
    if s[0] == "'":
        if len(s) < 2 or s[-1] != "'":
            raise ValueError(f"unterminated quote: {s}")
        return s[1:-1].replace("''", "'")
    if s[0] in "&*!|>%@`":
        raise ValueError(f"YAML feature not in the ae subset: {s[:20]}")
    if " #" in s:
        s = s.split(" #", 1)[0].rstrip()
    if re.fullmatch(r"[-+]?\d+", s):
        return int(s)
    if re.fullmatch(r"[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?", s):
        return float(s)
    return s


def _split_kv(text):
    """'key: value' → (key, value) ; key may be quoted."""
    if text[0] in "\"'":
        q = text[0]
        end = text.index(q, 1)
        key, rest = text[1:end], text[end + 1:]
    else:
        m = re.match(r"([^:#]+?):(\s|$)", text + " ")
        if not m:
            return None
        key, rest = m.group(1), text[m.end(1):]
    if not rest.startswith(":"):
        return None
    return key.strip(), rest[1:].strip()


def _yaml(lines):
    """Minimal YAML subset → python. lines: [(indent, text)] without blanks/comments."""
    pos = [0]

    def block(indent):
        if pos[0] >= len(lines):
            return None
        ind, text = lines[pos[0]]
        if ind < indent:
            return None
        return seq(ind) if text == "-" or text.startswith("- ") else mapping(ind)

    def mapping(indent, first=None):
        out = {}
        while pos[0] < len(lines):
            ind, text = lines[pos[0]]
            if first is not None:
                ind, text, first = indent, first, None
            elif ind != indent:
                if ind > indent:
                    raise ValueError(f"bad indentation at: {text}")
                break
            if text.startswith("- "):
                break
            kv = _split_kv(text)
            if kv is None:
                raise ValueError(f"expected 'key: value' at: {text}")
            k, v = kv
            pos[0] += 1
            if k in out:
                raise ValueError(f"duplicate key: {k}")
            if v == "":
                nxt = lines[pos[0]] if pos[0] < len(lines) else None
                if nxt and (nxt[0] > indent or (nxt[0] == indent and (nxt[1] == "-" or nxt[1].startswith("- ")))):
                    out[k] = block(nxt[0])
                else:
                    out[k] = None
            else:
                out[k] = _scalar(v)
        return out

    def seq(indent):
        out = []
        while pos[0] < len(lines):
            ind, text = lines[pos[0]]
            if ind != indent or not (text == "-" or text.startswith("- ")):
                if ind > indent:
                    raise ValueError(f"bad indentation at: {text}")
                break
            item = text[1:].strip()
            if item == "":
                pos[0] += 1
                out.append(block(indent + 1))
            elif _split_kv(item) is not None and item[0] not in "[{":
                lines[pos[0]] = (indent + 2, item)  # '- key: v' opens a map at indent+2
                out.append(mapping(indent + 2))
            else:
                pos[0] += 1
                out.append(_scalar(item))
        return out

    v = block(lines[0][0]) if lines else None
    if pos[0] != len(lines):
        raise ValueError(f"unparsed YAML at: {lines[pos[0]][1]}")
    return v


def loads_yaml_subset(text):
    lines = []
    for raw in text.splitlines():
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise ValueError("tabs are not allowed for indentation")
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        lines.append((len(raw) - len(raw.lstrip(" ")), s))
    return _yaml(lines)


def load_documents(src):
    """Bundle in any accepted form → list of documents.

    Accepts: a dict (one document, or kind List with items), a list of documents, or text:
    JSON (object/array) or multi-document text separated by '---' lines, each JSON or YAML subset."""
    if isinstance(src, (bytes, bytearray)):
        src = src.decode("utf-8")
    if isinstance(src, str):
        t = src.strip().lstrip("\ufeff")
        try:
            return load_documents(json.loads(t))
        except json.JSONDecodeError:
            pass
        docs = []
        for chunk in re.split(r"(?m)^---[ \t]*$", t):
            c = chunk.strip()
            if not c or c == "...":
                continue
            docs.extend(load_documents(json.loads(c) if c[0] in "{[" else loads_yaml_subset(c)))
        return docs
    if isinstance(src, list):
        out = []
        for d in src:
            out.extend(load_documents(d))
        return out
    if isinstance(src, dict):
        if src.get("kind") == "List" and isinstance(src.get("items"), list):
            return load_documents(src["items"])
        return [src]
    raise ValueError("bundle must be JSON/YAML text, an object, or a list of objects")


def is_bundle(obj):
    if isinstance(obj, list):
        return bool(obj) and all(isinstance(d, dict) and d.get("apiVersion") == API for d in obj)
    return isinstance(obj, dict) and obj.get("apiVersion") == API


# ---------------------------------------------------------------- validation

def _name(d):
    return ((d.get("metadata") or {}).get("name")) if isinstance(d.get("metadata"), dict) else None


def _iso(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None


def _secret_values(obj, path="credentials"):
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower().replace("-", "_") in SECRET_KEYS or str(k).lower() in SECRET_KEYS:
                hits.append(f"{path}.{k}")
            hits += _secret_values(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += _secret_values(v, f"{path}[{i}]")
    return hits


def _check_robot(d, e, r):
    s = d["spec"]
    body = s.get("body") if isinstance(s.get("body"), dict) else {}
    if body.get("kind") not in BODIES:
        e.append(f"spec.body.kind must be one of {BODIES}")
    mode = s.get("mode")
    if mode not in MODES:
        e.append(f"spec.mode must be one of {MODES}")
    verbs = s.get("verbs")
    if not isinstance(verbs, list) or not verbs:
        e.append("spec.verbs must be a non-empty list of robot://asimov/<verb>")
    else:
        for v in verbs:
            if not (isinstance(v, str) and v.startswith(VERB_URI) and v[len(VERB_URI):] in wp.VERBS):
                e.append(f"spec.verbs: {v!r} is not robot://asimov/<{'|'.join(wp.VERBS)}>")
    root = s.get("root") if isinstance(s.get("root"), dict) else {}
    if root.get("authority", AUTHORITY) != AUTHORITY:
        e.append("spec.root.authority must be HUMAN://ROOT")
    if mode == "physical" and root.get("deadman") is not True:
        e.append("mode physical requires spec.root.deadman: true")
    if body.get("kind") in ("sim", "physical") and mode != body.get("kind"):
        e.append(f"body {body.get('kind')} requires mode {body.get('kind')}")
    if mode in ("sim", "physical"):
        r.append(f"REFUSED: mode {mode}. Every tool in asimov-walker is screen only.")


def _check_gateway(d, e, r):
    s = d["spec"]
    eg = s.get("egress") if isinstance(s.get("egress"), dict) else None
    if eg is None:
        e.append("spec.egress is required")
        return
    if eg.get("default", "deny") != "deny":
        e.append("spec.egress.default must be deny")
    allow = eg.get("allow", [{"host": "same-origin", "methods": ["GET"]}])
    if not isinstance(allow, list):
        e.append("spec.egress.allow must be a list")
        allow = []
    for i, a in enumerate(allow):
        if not isinstance(a, dict) or not isinstance(a.get("host"), str) or not a["host"]:
            e.append(f"spec.egress.allow[{i}].host required ('same-origin' or a hostname)")
            continue
        h = a["host"]
        if h != "same-origin" and not re.fullmatch(r"[a-z0-9.-]+(:\d+)?", h):
            e.append(f"spec.egress.allow[{i}].host {h!r} is not a hostname (no schemes, paths or wildcards)")
        ms = a.get("methods", ["GET"])
        if not isinstance(ms, list) or not ms:
            e.append(f"spec.egress.allow[{i}].methods must be a list")
        elif any(m != "GET" for m in ms):
            r.append(f"REFUSED: egress {h} methods {ms}. This repo reads only (GET).")
    creds = s.get("credentials", [])
    if not isinstance(creds, list):
        e.append("spec.credentials must be a list of {name, ref}")
        creds = []
    for i, c in enumerate(creds):
        hits = _secret_values(c, f"spec.credentials[{i}]")
        if hits:
            e.append(f"credential values are never allowed in a manifest (refs only): {', '.join(hits)}")
        if not isinstance(c, dict) or not isinstance(c.get("ref"), str) or not REF_RE.match(c["ref"]):
            e.append(f"spec.credentials[{i}].ref must be vault://, env:// or secret:// (a reference, never a value)")
        if isinstance(c, dict) and set(c) - {"name", "ref", "scope"}:
            e.append(f"spec.credentials[{i}] unknown keys {sorted(set(c) - {'name', 'ref', 'scope'})}")


def _check_plan(d, e, r):
    s = d["spec"]
    for k in ("robotRef", "gatewayRef"):
        if not isinstance(s.get(k), str) or not s.get(k):
            e.append(f"spec.{k} must name a {k[:-3].capitalize()}")
    tg = s.get("target") if isinstance(s.get("target"), dict) else {}
    if not re.match(r"^https?://", str(tg.get("url", ""))):
        e.append("spec.target.url must be http(s)")
    if not HEX64.match(str(tg.get("domDigestSha256", ""))):
        e.append("spec.target.domDigestSha256 must be 64 hex")
    b = s.get("budget") if isinstance(s.get("budget"), dict) else {}
    ms, to = b.get("maxSteps"), b.get("timeoutSeconds")
    if not (isinstance(ms, int) and not isinstance(ms, bool) and 1 <= ms <= MAX_STEPS):
        e.append(f"spec.budget.maxSteps must be 1..{MAX_STEPS}")
    if not (isinstance(to, int) and not isinstance(to, bool) and 1 <= to <= MAX_TIMEOUT):
        e.append(f"spec.budget.timeoutSeconds must be 1..{MAX_TIMEOUT}")
    walk = s.get("walk")
    werr = wp.validate(walk) if isinstance(walk, dict) else ["spec.walk must be an ae.walk/0.1 plan"]
    e += [f"spec.walk: {x}" for x in werr]
    if not werr:
        if isinstance(ms, int) and len(walk["steps"]) > ms:
            e.append(f"spec.walk has {len(walk['steps'])} steps, over budget.maxSteps {ms}")
        if tg.get("url") and walk["page"].get("url") and tg["url"] != walk["page"]["url"]:
            e.append("spec.target.url differs from spec.walk.page.url")
        if tg.get("domDigestSha256") and tg["domDigestSha256"] != walk["dom_digest_sha256"]:
            e.append("spec.target.domDigestSha256 differs from spec.walk.dom_digest_sha256")
    sl = d.get("seal")
    if not isinstance(sl, dict) or not HEX64.match(str(sl.get("sha256", ""))):
        e.append("seal.sha256 missing (a Plan must be sealed)")
    elif sl.get("authority") != AUTHORITY or sl.get("algorithm") != SEAL_ALG:
        e.append(f"seal must be {{algorithm: {SEAL_ALG}, authority: HUMAN://ROOT}}")
    elif not e and sl["sha256"] != seal_sha256(d):
        e.append("seal.sha256 does not match the canonical Plan (edited? re-seal it)")


def _check_approval(d, e, r):
    s = d["spec"]
    if s.get("who") != AUTHORITY:
        e.append("spec.who must be HUMAN://ROOT")
    m = s.get("method") if isinstance(s.get("method"), dict) else {}
    if m.get("kind") != "hold" or not isinstance(m.get("minMs"), int) or m["minMs"] < HOLD_MIN_MS:
        e.append(f"spec.method must be {{kind: hold, minMs >= {HOLD_MIN_MS}}}")
    sc = s.get("scope") if isinstance(s.get("scope"), dict) else {}
    if not HEX64.match(str(sc.get("planSha256", ""))):
        e.append("spec.scope.planSha256 must be one Plan seal (64 hex)")
    exp = _iso(s.get("expiresAt"))
    if exp is None:
        e.append("spec.expiresAt must be ISO-8601")
    st = d.get("status") if isinstance(d.get("status"), dict) else {}
    if st.get("decision") not in ("APPROVED", "REFUSED"):
        e.append("status.decision must be APPROVED | REFUSED")
    dec = _iso(st.get("decidedAt"))
    if dec is None:
        e.append("status.decidedAt must be ISO-8601")
    elif exp and dec > exp:
        e.append("status.decidedAt is after spec.expiresAt")
    if st.get("decision") == "APPROVED" and isinstance(st.get("heldMs"), int) and isinstance(m.get("minMs"), int) \
            and st["heldMs"] < m["minMs"]:
        e.append("status.heldMs is shorter than spec.method.minMs")
    sl = d.get("seal")
    if not isinstance(sl, dict) or not HEX64.match(str(sl.get("sha256", ""))):
        e.append("seal.sha256 missing")
    elif not e and sl["sha256"] != seal_sha256(d):
        e.append("seal.sha256 does not match the canonical Approval")


def _check_receipt(d, e, r):
    s = d["spec"]
    if not (s.get("prev") == "GENESIS" or HEX64.match(str(s.get("prev", "")))):
        e.append("spec.prev must be GENESIS or the previous Receipt seal")
    for k in ("planSha256", "approvalSha256"):
        if not HEX64.match(str(s.get(k, ""))):
            e.append(f"spec.{k} must be 64 hex")
    steps = s.get("steps")
    if not isinstance(steps, list):
        e.append("spec.steps must be a list")
    else:
        for i, x in enumerate(steps):
            if not isinstance(x, dict) or x.get("result") not in ("done", "skipped", "stopped") or x.get("verb") not in wp.VERBS:
                e.append(f"spec.steps[{i}] must be {{i, verb, target?, result: done|skipped|stopped}}")
    sl = d.get("seal")
    if not isinstance(sl, dict) or not HEX64.match(str(sl.get("sha256", ""))):
        e.append("seal.sha256 missing")
    elif not e and sl["sha256"] != seal_sha256(d):
        e.append("seal.sha256 does not match the canonical Receipt")


CHECKS = {"Robot": _check_robot, "Gateway": _check_gateway, "Plan": _check_plan,
          "Approval": _check_approval, "Receipt": _check_receipt}


def validate_bundle(src, now=None):
    """Check a bundle. Returns {success, errors, refusals, documents, plan, runnable}.

    errors   = the bundle is malformed (schema, seals, cross-references)
    refusals = well formed but this repo will not run it (mode sim/physical, non-GET egress)
    runnable = no errors, no refusals, exactly one Plan with its Robot and Gateway. It still
               needs a fresh human hold on the page: an Approval inside a bundle authorizes nothing."""
    errors, refusals, summary = [], [], []
    try:
        docs = load_documents(src)
    except Exception as x:
        return {"success": False, "errors": [f"parse: {type(x).__name__}: {x}"], "refusals": [], "documents": [],
                "runnable": False}
    if not docs:
        errors.append("bundle is empty")
    names = {}
    for i, d in enumerate(docs):
        e, r = [], []
        kind = d.get("kind") if isinstance(d, dict) else None
        label = f"[{i}] {kind or '?'}/{_name(d) if isinstance(d, dict) else '?'}"
        if not isinstance(d, dict):
            errors.append(f"[{i}] document must be an object")
            continue
        if d.get("apiVersion") != API:
            e.append(f"apiVersion must be {API}")
        if kind not in KINDS:
            e.append(f"kind must be one of {KINDS}")
        n = _name(d)
        if not isinstance(n, str) or not NAME_RE.match(n):
            e.append("metadata.name must be a lowercase DNS-style name (a-z0-9.-, ≤63)")
        elif (kind, n) in names:
            e.append(f"duplicate {kind}/{n}")
        else:
            names[(kind, n)] = d
        extra = set(d) - {"apiVersion", "kind", "metadata", "spec", "status", "seal"}
        if extra:
            e.append(f"unknown top-level keys {sorted(extra)}")
        if not isinstance(d.get("spec"), dict):
            e.append("spec must be an object")
        elif kind in CHECKS:
            CHECKS[kind](d, e, r)
        errors += [f"{label}: {x}" for x in e]
        refusals += [f"{label}: {x}" for x in r]
        summary.append({"kind": kind, "name": n, "ok": not e, "refused": bool(r),
                        "seal": (d.get("seal") or {}).get("sha256") if isinstance(d.get("seal"), dict) else None})
    plans = [d for (k, _n), d in names.items() if k == "Plan"]
    plan_info = None
    for p in plans:
        s = p.get("spec") or {}
        robot = names.get(("Robot", s.get("robotRef")))
        gw = names.get(("Gateway", s.get("gatewayRef")))
        pl = f"Plan/{_name(p)}"
        if robot is None:
            errors.append(f"{pl}: robotRef {s.get('robotRef')!r} has no Robot in the bundle")
        if gw is None:
            errors.append(f"{pl}: gatewayRef {s.get('gatewayRef')!r} has no Gateway in the bundle")
        walk = s.get("walk") if isinstance(s.get("walk"), dict) else {}
        if robot and isinstance(robot.get("spec"), dict) and isinstance(robot["spec"].get("verbs"), list):
            allowed = set(robot["spec"]["verbs"])
            for i, st in enumerate(walk.get("steps") or []):
                if isinstance(st, dict) and VERB_URI + str(st.get("verb")) not in allowed:
                    errors.append(f"{pl}: step {i} verb {VERB_URI}{st.get('verb')} is not allowed by Robot/{_name(robot)}")
        plan_info = {"name": _name(p), "seal": (p.get("seal") or {}).get("sha256"),
                     "url": ((s.get("target") or {}).get("url")), "steps": len(walk.get("steps") or [])}
    for (k, n), a in names.items():
        if k == "Approval":
            sc = ((a.get("spec") or {}).get("scope") or {}).get("planSha256")
            if plans and sc not in [(p.get("seal") or {}).get("sha256") for p in plans]:
                errors.append(f"Approval/{n}: scope.planSha256 matches no Plan seal in this bundle")
    recs = [d for (k, _n), d in names.items() if k == "Receipt"]
    seals = {(d.get("seal") or {}).get("sha256") for d in recs}
    heads = [d for d in recs if (d.get("spec") or {}).get("prev") == "GENESIS" or (d.get("spec") or {}).get("prev") not in seals]
    if recs and len(heads) != 1:
        errors.append(f"Receipt chain: expected one chain start, found {len(heads)}")
    runnable = not errors and not refusals and len(plans) == 1
    return {"success": not errors, "errors": errors, "refusals": refusals, "documents": summary,
            "plan": plan_info, "runnable": runnable,
            "note": "An Approval in a bundle authorizes nothing: the page asks HUMAN://ROOT for a fresh hold every run."}


# ---------------------------------------------------------------- emit

def robot_doc(name="asimov-walker", verbs=None):
    return {"apiVersion": API, "kind": "Robot", "metadata": {"name": name},
            "spec": {"body": {"kind": "asimov-walker-sprite", "ref": "https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js"},
                     "mode": "screen",
                     "verbs": [VERB_URI + v for v in (verbs or wp.VERBS)],
                     "root": {"authority": AUTHORITY, "deadman": False}}}


def gateway_doc(name="same-origin-read"):
    return {"apiVersion": API, "kind": "Gateway", "metadata": {"name": name},
            "spec": {"egress": {"default": "deny", "allow": [{"host": "same-origin", "methods": ["GET"]}]},
                     "credentials": []}}


def plan_doc(walk, name, robot="asimov-walker", gateway="same-origin-read", timeout=120, prev="GENESIS"):
    d = {"apiVersion": API, "kind": "Plan", "metadata": {"name": name},
         "spec": {"robotRef": robot, "gatewayRef": gateway,
                  "target": {"url": walk["page"]["url"], "domDigestSha256": walk["dom_digest_sha256"]},
                  "budget": {"maxSteps": MAX_STEPS, "timeoutSeconds": int(timeout)},
                  "walk": walk}}
    return seal(d, prev=prev)


def _slug(s, fallback="walk"):
    s = re.sub(r"[^a-z0-9]+", "-", wp._fold(s or "")).strip("-")[:40].strip("-")
    return s or fallback


def make_manifest(digest=None, url=None, goal="", ledger=None, html=None, created=None, name=None,
                  timeout=120, robot="asimov-walker", gateway="same-origin-read"):
    """digest | url (+goal) → ae.io/v1alpha1 List {Robot, Gateway, Plan}. No Approval: only a human makes one."""
    out = wp.make_plan(digest=digest, url=url, goal=goal, ledger=ledger, html=html, created=created)
    walk = out["plan"]
    lp = ledger or wp.ledger_path()
    prev = wp.ledger_head(lp)
    plan = plan_doc(walk, name or _slug(goal or walk["page"].get("title")), robot, gateway, timeout, prev)
    entry = wp.append_receipt("AE://PLAN", {"plan_seal": plan["seal"]["sha256"], "walk_sha256": walk["receipt"]["sha256"],
                                            "url": walk["page"]["url"], "api": API, "state": "AWAITING_APPROVAL",
                                            "read_only": True}, lp)
    bundle = {"apiVersion": API, "kind": "List", "items": [robot_doc(robot), gateway_doc(gateway), plan]}
    chk = validate_bundle(bundle)
    return {"success": chk["success"], "bundle": bundle, "validation": chk, "warnings": out["warnings"],
            "ledger": {"path": str(lp), "hash": entry["hash"], "action": entry["action"]},
            "authority": AUTHORITY, "read_only": True,
            "next": "ASIMOV_WALKER.play(bundle) on the page. HUMAN://ROOT holds >= 900 ms; the page writes the Approval and Receipt."}


def approval_doc(plan_seal, decision, decided_at=None, held_ms=None, ttl_seconds=600, name=None):
    """Shape the page produces after a hold (used by tests and docs; tools never call it with APPROVED)."""
    t = _iso(decided_at) if decided_at else datetime.now(timezone.utc).replace(microsecond=0)
    d = {"apiVersion": API, "kind": "Approval", "metadata": {"name": name or "approval-" + plan_seal[:12]},
         "spec": {"who": AUTHORITY, "method": {"kind": "hold", "minMs": HOLD_MIN_MS}, "scope": {"planSha256": plan_seal},
                  "expiresAt": (t + timedelta(seconds=ttl_seconds)).isoformat().replace("+00:00", "Z")},
         "status": {"decision": decision, "decidedAt": t.isoformat().replace("+00:00", "Z")}}
    if held_ms is not None:
        d["status"]["heldMs"] = int(held_ms)
    return seal(d)


def receipt_doc(plan_seal, approval_seal, steps, prev="GENESIS", name=None):
    d = {"apiVersion": API, "kind": "Receipt", "metadata": {"name": name or "receipt-" + approval_seal[:12]},
         "spec": {"prev": prev, "planSha256": plan_seal, "approvalSha256": approval_seal, "steps": steps}}
    return seal(d)
