"""hermes-asimov-walker 0.1.0 — tool `walk_plan` (ae.walk/0.1).

Hermes proposes a guided tour; the page shows it; a human holds to approve; Asimov walks.
Read-only and model-agnostic: the agent's own LLM may rewrite step texts and call
action=seal, but this tool never calls a model, never clicks, never types, never writes
to the network. stdlib only.

El agente propone. El humano comprueba y decide.
"""
import json

try:
    from . import walk_plan as wp
except ImportError:  # loaded as a top-level module (tests, scripts)
    import walk_plan as wp

VERSION = "0.1.0"

SCHEMA = {
    "name": "walk_plan",
    "description": (
        "Build an Asimov walker tour (ae.walk/0.1) for a web page, for the on-page <asimov-walker> "
        "guide to play after a human approves it by holding a button. Input: either `digest` (the JSON "
        "returned by hermes-ae ae({op:'viewport_dom'}), read-only CDP DOM digest) or `url` (the tool "
        "GETs the static HTML and projects the same bounded digest), plus an optional `goal`. Output: "
        "a deterministic plan (intro say → walkTo each primary heading/control in DOM order → nod, ≤8 "
        "steps, Spanish first) sealed with a sha-256 receipt (state AWAITING_APPROVAL) linked to a local "
        "HUMAN://ROOT chain. You may rewrite step texts ({es,en,pt}) and then call action='seal' to "
        "re-seal. action='check' validates a plan; action='record' stores the page's APPROVED/REFUSED "
        "receipt in the chain; action='chain' verifies the chain. Never clicks, types, or submits."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["plan", "seal", "check", "record", "chain"],
                       "description": "plan (default) | seal an edited plan | check a plan | record a page decision | chain verify"},
            "digest": {"type": "object", "description": "viewport_dom output (raw dom, {dom,digest}, or ae result)"},
            "url": {"type": "string", "description": "http(s) page to read once with GET when no digest is given"},
            "goal": {"type": "string", "description": "What the human wants to do on the page; ranks which elements Asimov visits"},
            "plan": {"type": "object", "description": "An ae.walk/0.1 plan (for seal / check / record)"},
            "decision": {"type": "object", "description": "The page's decision receipt from ASIMOV_WALKER.receipts() (for record)"},
        },
        "required": [],
    },
}


def walk_plan(args: dict, **kwargs) -> str:
    try:
        args = args or {}
        action = args.get("action") or "plan"
        if action == "plan":
            out = wp.make_plan(digest=args.get("digest"), url=args.get("url"), goal=args.get("goal") or "")
        elif action == "seal":
            out = wp.reseal(args.get("plan"))
        elif action == "check":
            plan = args.get("plan")
            plan = json.loads(plan) if isinstance(plan, str) else plan
            errs = wp.validate(plan)
            out = {"success": not errs, "errors": errs,
                   "sha256": wp.plan_sha256(plan) if isinstance(plan, dict) and not errs else None}
        elif action == "record":
            out = wp.record_decision(args.get("plan"), args.get("decision"))
        elif action == "chain":
            out = wp.verify_chain()
            out["path"] = str(wp.ledger_path())
        else:
            out = {"success": False, "error": f"unknown action {action!r}"}
    except Exception as e:  # never raise into the agent loop
        out = {"success": False, "error": f"{type(e).__name__}: {e}"}
    out.setdefault("authority", wp.AUTHORITY)
    out.setdefault("actor", "hermes-asimov-walker " + VERSION)
    return json.dumps(out, ensure_ascii=False)


def register(ctx):
    try:
        ctx.register_tool(name="walk_plan", toolset="hermes-asimov-walker", schema=SCHEMA, handler=walk_plan,
                          description=SCHEMA["description"], emoji="🚶")
    except TypeError:  # older hosts / hermes-ae FakeCtx: register_tool(name, toolset, handler, schema)
        ctx.register_tool(name="walk_plan", toolset="hermes-asimov-walker", handler=walk_plan, schema=SCHEMA)
