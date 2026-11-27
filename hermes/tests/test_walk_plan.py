"""python -m unittest discover -s hermes/tests -t hermes   (stdlib only, no network)"""
import copy, importlib.util, json, os, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent
sys.path.insert(0, str(PLUGIN))
import walk_plan as wp  # noqa: E402

HTML = """<!doctype html><html lang="es"><head><title>Demo · Asimov</title><script>var x='<button id=nope>';</script></head>
<body><header><nav aria-label="principal"><a href="/a">Inicio de todo</a><a href="/a">Inicio duplicado</a></nav></header>
<main><h1 id="top">Bienvenida al curso</h1>
<button id="go" aria-label="Empezar el curso">▶</button>
<button>Sin id pero con texto</button>
<div hidden><button id="ghost">Oculto</button></div>
<h2 id="h-correo">Tu correo electrónico</h2><input id="mail" placeholder="correo@ejemplo">
<h3>Sin id</h3><a href="/repo">Crear repositorio</a>
<section data-slot="pago"><h2 id="h-pago">Pago seguro</h2><button id="pay">Pagar ahora</button></section>
<button id="es">ES</button><asimov-walker><button id="inside">nunca</button></asimov-walker>
</main><footer>pie</footer></body></html>"""

DIGEST = {  # shaped like hermes-ae viewport_dom output
    "success": True, "digest": "0" * 64,
    "dom": {"title": "Live", "url": "https://example.org/", "viewport": {"w": 800, "h": 600, "scrollX": 0, "scrollY": 0},
            "document": {"w": 800, "h": 2000}, "focus": None, "selection": "",
            "landmarks": [{"tag": "main", "role": "", "id": "m", "cls": "", "slot": "", "text": "x", "href": "", "rect": {"x": 0, "y": 0, "w": 800, "h": 2000}, "visible": True}],
            "controls": [
                {"tag": "button", "role": "", "id": "b2", "cls": "", "slot": "", "text": "Segundo botón", "href": "", "rect": {"x": 10, "y": 900, "w": 90, "h": 44}, "visible": True},
                {"tag": "button", "role": "", "id": "b1", "cls": "", "slot": "", "text": "Primer botón", "href": "", "rect": {"x": 10, "y": 300, "w": 90, "h": 44}, "visible": True},
                {"tag": "a", "role": "", "id": "", "cls": "", "slot": "", "text": "Enlace", "href": "/x", "rect": {"x": 10, "y": 500, "w": 90, "h": 20}, "visible": True},
                {"tag": "button", "role": "", "id": "hid", "cls": "", "slot": "", "text": "Invisible", "href": "", "rect": {"x": 0, "y": 0, "w": 0, "h": 0}, "visible": False}],
            "headings": [{"tag": "h1", "role": "", "id": "t", "cls": "", "slot": "", "text": "Título principal", "href": "", "rect": {"x": 10, "y": 100, "w": 300, "h": 40}, "visible": True}],
            "slots": [], "probe": None}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.tmp.name) / "r.jsonl"
        os.environ["HERMES_WALKER_LEDGER"] = str(self.ledger)

    def tearDown(self):
        os.environ.pop("HERMES_WALKER_LEDGER", None)
        self.tmp.cleanup()


class TestProjection(Base):
    def test_static_projection_is_bounded_and_read_only_shape(self):
        dom, meta = wp.project_html(HTML, "https://x/")
        self.assertEqual(dom["title"], "Demo · Asimov")
        for k in ("title", "url", "viewport", "document", "focus", "selection", "landmarks", "controls", "headings", "slots", "probe"):
            self.assertIn(k, dom)
        ids = [c["id"] for c in dom["controls"]]
        self.assertIn("go", ids)
        self.assertNotIn("ghost", ids)    # hidden
        self.assertNotIn("nope", ids)     # inside <script>
        self.assertNotIn("inside", ids)   # inside the walker itself
        go = [c for c in dom["controls"] if c["id"] == "go"][0]
        self.assertEqual(go["text"], "Empezar el curso")  # aria-label wins
        self.assertEqual([s["slot"] for s in dom["slots"]], ["pago"])
        self.assertEqual([h["tag"] for h in dom["landmarks"]][:3], ["header", "nav", "main"])

    def test_caps(self):
        html = "<body>" + "".join(f'<button id="b{i}">Botón {i}</button>' for i in range(100)) + "</body>"
        dom, _ = wp.project_html(html)
        self.assertEqual(len(dom["controls"]), 48)

    def test_digest_matches_hermes_ae_formula(self):
        dom, _ = wp.project_html(HTML)
        import hashlib
        self.assertEqual(wp.digest_sha256(dom), hashlib.sha256(json.dumps(dom, sort_keys=True, ensure_ascii=False).encode()).hexdigest())


class TestPlan(Base):
    def test_static_plan_dom_order_and_selectors(self):
        out = wp.make_plan(html=HTML, url="https://x/")
        p = out["plan"]
        self.assertEqual(p["schema"], "ae.walk/0.1")
        self.assertLessEqual(len(p["steps"]), 8)
        self.assertEqual(p["steps"][0]["verb"], "say")
        self.assertEqual(p["steps"][-1]["verb"], "nod")
        targets = [s["target"] for s in p["steps"] if s.get("target")]
        self.assertEqual(targets[0], "#top")
        self.assertNotIn("#es", targets)                 # too short to be a stop
        self.assertNotIn('a[href="/a"]', targets)        # duplicate href is ambiguous
        for t in targets:
            self.assertTrue(t.startswith("#") or t.startswith("[data-slot") or t.startswith("a[href"))
        self.assertIn("es", p["steps"][1]["text"])
        self.assertEqual(wp.validate(p), [])
        self.assertEqual(p["receipt"]["state"], "AWAITING_APPROVAL")
        self.assertEqual(p["receipt"]["prev"], "GENESIS")

    def test_deterministic(self):
        a = wp.make_plan(html=HTML, url="u", created="2026-11-27T00:00:00Z")["plan"]
        os.environ["HERMES_WALKER_LEDGER"] = str(Path(self.tmp.name) / "other.jsonl")
        b = wp.make_plan(html=HTML, url="u", created="2026-11-27T00:00:00Z")["plan"]
        self.assertEqual(a, b)

    def test_goal_ranks(self):
        p = wp.make_plan(html=HTML, url="u", goal="pagar con pago seguro")["plan"]
        targets = [s["target"] for s in p["steps"] if s.get("target")]
        self.assertIn("#pay", targets)
        self.assertIn("#h-pago", targets)
        self.assertIn("pagar con pago seguro", p["steps"][0]["text"]["es"])

    def test_cdp_digest_uses_rect_order_and_skips_invisible(self):
        out = wp.make_plan(digest=DIGEST)
        targets = [s["target"] for s in out["plan"]["steps"] if s.get("target")]
        self.assertEqual(targets, ["#t", "#b1", 'a[href="/x"]', "#b2"])
        self.assertTrue(out["warnings"])  # claimed digest 000… differs
        self.assertEqual(out["plan"]["dom_digest_sha256"], wp.digest_sha256(DIGEST["dom"]))
        self.assertEqual(out["plan"]["page"]["url"], "https://example.org/")

    def test_ae_wrapped_digest(self):
        out = wp.make_plan(digest={"success": True, "op": "viewport_dom", "result": DIGEST})
        self.assertTrue(out["success"])

    def test_tamper_detected_and_reseal(self):
        p = wp.make_plan(html=HTML, url="u")["plan"]
        q = copy.deepcopy(p)
        q["steps"][1]["text"]["es"] = "Texto editado por el LLM del agente."
        self.assertTrue(any("sha256" in e for e in wp.validate(q)))
        r = wp.reseal(q)["plan"]
        self.assertEqual(wp.validate(r), [])
        self.assertEqual(r["receipt"]["prev"], json.loads(self.ledger.read_text().splitlines()[0])["hash"])

    def test_rejects_bad_steps(self):
        p = wp.make_plan(html=HTML, url="u")["plan"]
        for bad in ({"verb": "click", "target": "#go"}, {"verb": "walkTo"}, {"verb": "say", "text": {"fr": "x"}},
                    {"verb": "point", "target": "#go", "value": "typed"}):
            q = copy.deepcopy(p)
            q["steps"].append(bad)
            self.assertTrue(wp.validate(q, check_hash=False), bad)

    def test_chain(self):
        wp.make_plan(html=HTML, url="u")
        wp.make_plan(html=HTML, url="u")
        v = wp.verify_chain()
        self.assertTrue(v["success"])
        self.assertEqual(v["count"], 2)
        lines = self.ledger.read_text().splitlines()
        e = json.loads(lines[0]); e["detail"]["steps"] = 99
        self.ledger.write_text(json.dumps(e) + "\n" + lines[1] + "\n")
        self.assertFalse(wp.verify_chain()["success"])

    def test_record_decision(self):
        p = wp.make_plan(html=HTML, url="u")["plan"]
        d = {"kind": "decision", "decision": "APPROVED", "plan": p["receipt"]["sha256"], "prev": p["receipt"]["sha256"],
             "authority": "HUMAN://ROOT", "state": "APPROVED", "time": "2026-11-27T20:00:00.000Z"}
        d["sha256"] = wp.decision_sha256(d)
        self.assertTrue(wp.record_decision(p, d)["success"])
        d2 = dict(d, decision="REFUSED")
        self.assertFalse(wp.record_decision(p, d2)["success"])

    def test_canon_matches_js_shape(self):
        self.assertEqual(wp.canon({"b": [1, {"z": "ñ", "a": "\u2028"}], "a": "\"x\""}), '{"a":"\\"x\\"","b":[1,{"a":"\u2028","z":"ñ"}]}')

    def test_url_guard(self):
        with self.assertRaises(ValueError):
            wp.fetch_html("file:///etc/passwd")


class TestPlugin(Base):
    def _load(self):
        spec = importlib.util.spec_from_file_location("hermes_asimov_walker", PLUGIN / "__init__.py",
                                                      submodule_search_locations=[str(PLUGIN)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules["hermes_asimov_walker"] = mod
        spec.loader.exec_module(mod)
        return mod

    def test_register_and_handler(self):
        mod = self._load()
        got = {}

        class Ctx:  # current Hermes signature (keyword args incl. description/emoji)
            def register_tool(self, name, toolset, schema, handler, check_fn=None, requires_env=None,
                              is_async=False, description="", emoji="", override=False):
                got[name] = (toolset, schema, handler)

        mod.register(Ctx())
        self.assertIn("walk_plan", got)
        toolset, schema, handler = got["walk_plan"]
        self.assertEqual(schema["name"], "walk_plan")
        self.assertEqual(schema["parameters"]["type"], "object")
        out = json.loads(handler({"digest": DIGEST, "goal": "primer botón"}, task_id="t"))
        self.assertTrue(out["success"])
        self.assertEqual(out["authority"], "HUMAN://ROOT")
        chk = json.loads(handler({"action": "check", "plan": out["plan"]}))
        self.assertTrue(chk["success"], chk)
        bad = json.loads(handler({"action": "plan"}))
        self.assertFalse(bad["success"])
        self.assertTrue(json.loads(handler({"action": "chain"}))["success"])

    def test_legacy_fakectx(self):
        mod = self._load()
        got = {}

        class FakeCtx:  # hermes-ae FakeCtx signature
            def register_tool(self, name, toolset, handler, schema):
                got[name] = handler

        mod.register(FakeCtx())
        self.assertIn("walk_plan", got)

    def test_manifest(self):
        y = (PLUGIN / "plugin.yaml").read_text()
        self.assertIn("name: hermes-asimov-walker", y)
        self.assertIn("- walk_plan", y)


if __name__ == "__main__":
    unittest.main()
