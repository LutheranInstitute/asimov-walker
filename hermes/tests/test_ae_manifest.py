"""ae.io/v1alpha1 manifests · python -m unittest discover -s hermes/tests -t hermes (stdlib only, no network)"""
import copy, json, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import ae_manifest as am  # noqa: E402
import walk_plan as wp  # noqa: E402
from tests.test_walk_plan import HTML  # noqa: E402

URL = "https://example.org/curso/"


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.tmp.name) / "l.jsonl"
        self.out = am.make_manifest(html=HTML, url=URL, goal="empezar el curso", ledger=self.ledger,
                                    created="2026-11-27T00:00:00Z")
        self.bundle = self.out["bundle"]

    def tearDown(self):
        self.tmp.cleanup()

    def plan(self, b=None):
        return [d for d in (b or self.bundle)["items"] if d["kind"] == "Plan"][0]

    def test_manifest_bundle_is_valid_and_runnable(self):
        self.assertTrue(self.out["success"], self.out["validation"])
        v = self.out["validation"]
        self.assertTrue(v["runnable"])
        self.assertEqual([d["kind"] for d in self.bundle["items"]], ["Robot", "Gateway", "Plan"])
        p = self.plan()
        self.assertEqual(p["spec"]["target"]["url"], URL)
        self.assertLessEqual(len(p["spec"]["walk"]["steps"]), p["spec"]["budget"]["maxSteps"])
        self.assertEqual(p["seal"]["sha256"], am.seal_sha256(p))
        self.assertNotIn("Approval", [d["kind"] for d in self.bundle["items"]])  # tools never approve
        self.assertTrue(wp.verify_chain(self.ledger)["success"])
        self.assertEqual(json.loads(self.ledger.read_text().splitlines()[-1])["action"], "AE://PLAN")

    def test_tamper_and_cross_refs(self):
        b = copy.deepcopy(self.bundle)
        self.plan(b)["spec"]["budget"]["timeoutSeconds"] = 300  # sealed field
        self.assertTrue(any("seal.sha256 does not match" in e for e in am.validate_bundle(b)["errors"]))
        b = copy.deepcopy(self.bundle)
        self.plan(b)["spec"]["robotRef"] = "ghost"
        self.plan(b)["seal"]["sha256"] = am.seal_sha256(self.plan(b))
        self.assertTrue(any("no Robot" in e for e in am.validate_bundle(b)["errors"]))
        b = copy.deepcopy(self.bundle)
        b["items"][0]["spec"]["verbs"] = ["robot://asimov/say"]  # walkTo no longer allowed
        self.assertTrue(any("not allowed by Robot" in e for e in am.validate_bundle(b)["errors"]))
        b = copy.deepcopy(self.bundle)
        self.plan(b)["spec"]["budget"]["maxSteps"] = 9
        self.assertTrue(any("maxSteps" in e for e in am.validate_bundle(b)["errors"]))

    def test_physical_and_sim_are_refused(self):
        b = copy.deepcopy(self.bundle)
        b["items"][0]["spec"].update(mode="physical", body={"kind": "physical"})
        v = am.validate_bundle(b)
        self.assertTrue(any("deadman" in e for e in v["errors"]))
        b["items"][0]["spec"]["root"]["deadman"] = True
        v = am.validate_bundle(b)
        self.assertTrue(v["success"], v["errors"])
        self.assertFalse(v["runnable"])
        self.assertTrue(any("REFUSED" in r and "screen only" in r for r in v["refusals"]))
        b["items"][0]["spec"].update(mode="sim", body={"kind": "sim"})
        self.assertFalse(am.validate_bundle(b)["runnable"])

    def test_gateway_refs_only_and_get_only(self):
        b = copy.deepcopy(self.bundle)
        b["items"][1]["spec"]["credentials"] = [{"name": "gh", "ref": "vault://github/token"}]
        self.assertTrue(am.validate_bundle(b)["runnable"])
        b["items"][1]["spec"]["credentials"] = [{"name": "gh", "ref": "vault://x", "token": "ghp_secret"}]
        self.assertTrue(any("never allowed" in e for e in am.validate_bundle(b)["errors"]))
        b["items"][1]["spec"]["credentials"] = [{"name": "gh", "ref": "ghp_plainvalue"}]
        self.assertFalse(am.validate_bundle(b)["success"])
        b = copy.deepcopy(self.bundle)
        b["items"][1]["spec"]["egress"]["allow"].append({"host": "api.example.org", "methods": ["GET", "POST"]})
        v = am.validate_bundle(b)
        self.assertTrue(v["success"])
        self.assertTrue(any("POST" in r for r in v["refusals"]))
        b["items"][1]["spec"]["egress"]["default"] = "allow"
        self.assertFalse(am.validate_bundle(b)["success"])

    def test_approval_and_receipt_chain(self):
        ps = self.plan()["seal"]["sha256"]
        a = am.approval_doc(ps, "APPROVED", decided_at="2026-11-27T01:00:00Z", held_ms=1100)
        r1 = am.receipt_doc(ps, a["seal"]["sha256"], [{"i": 0, "verb": "say", "result": "done"}])
        r2 = am.receipt_doc(ps, a["seal"]["sha256"], [{"i": 1, "verb": "nod", "result": "done"}],
                            prev=r1["seal"]["sha256"], name="receipt-2")
        b = copy.deepcopy(self.bundle)
        b["items"] += [a, r1, r2]
        v = am.validate_bundle(b)
        self.assertTrue(v["success"], v["errors"])
        bad = copy.deepcopy(a)
        bad["spec"]["method"]["minMs"] = 300
        bad["seal"]["sha256"] = am.seal_sha256(bad)
        self.assertTrue(any("minMs" in e for e in am.validate_bundle([*b["items"][:3], bad])["errors"]))
        other = am.approval_doc("f" * 64, "APPROVED", decided_at="2026-11-27T01:00:00Z")
        self.assertTrue(any("matches no Plan" in e for e in am.validate_bundle([*b["items"][:3], other])["errors"]))
        late = copy.deepcopy(a)
        late["status"]["decidedAt"] = "2026-11-28T01:00:00Z"
        late["seal"]["sha256"] = am.seal_sha256(late)
        self.assertTrue(any("after spec.expiresAt" in e for e in am.validate_bundle([*b["items"][:3], late])["errors"]))
        r3 = copy.deepcopy(r2)
        r3["spec"]["prev"] = "GENESIS"
        r3["seal"]["sha256"] = am.seal_sha256(r3)
        self.assertTrue(any("chain" in e for e in am.validate_bundle([*b["items"][:3], a, r1, r3])["errors"]))

    def test_accepted_forms_json_list_multidoc_yaml(self):
        docs = self.bundle["items"]
        self.assertTrue(am.validate_bundle(docs)["runnable"])
        self.assertTrue(am.validate_bundle(json.dumps(self.bundle))["runnable"])
        multi = "\n---\n".join(json.dumps(d) for d in docs)
        self.assertTrue(am.validate_bundle(multi)["runnable"])
        yaml_robot = """# Robot in the YAML subset
apiVersion: ae.io/v1alpha1
kind: Robot
metadata:
  name: asimov-walker
spec:
  body:
    kind: asimov-walker-sprite
    ref: 'https://lutheraninstitute.github.io/asimov-walker/asimov-walker.js'
  mode: screen   # screen only
  verbs:
    - robot://asimov/walkTo
    - robot://asimov/point
    - robot://asimov/wave
    - robot://asimov/nod
    - robot://asimov/say
  root:
    authority: "HUMAN://ROOT"
    deadman: false
"""
        yaml_gw = """apiVersion: ae.io/v1alpha1
kind: Gateway
metadata: {"name": "same-origin-read"}
spec:
  egress:
    default: deny
    allow:
      - host: same-origin
        methods: [\"GET\"]
  credentials: []
"""
        self.assertEqual(am.loads_yaml_subset(yaml_robot), docs[0])
        self.assertEqual(am.loads_yaml_subset(yaml_gw), docs[1])
        text = yaml_robot + "---\n" + yaml_gw + "---\n" + json.dumps(docs[2])
        self.assertTrue(am.validate_bundle(text)["runnable"])
        self.assertFalse(am.validate_bundle("a: &x 1\nb: *x")["success"])  # anchors are outside the subset
        self.assertTrue(am.is_bundle(self.bundle) and am.is_bundle(docs) and not am.is_bundle({"schema": "ae.walk/0.1"}))

    def test_tool_actions(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("hermes_asimov_walker_m", HERE.parent / "__init__.py",
                                                      submodule_search_locations=[str(HERE.parent)])
        mod = importlib.util.module_from_spec(spec)
        sys.modules["hermes_asimov_walker_m"] = mod
        spec.loader.exec_module(mod)
        self.assertIn("manifest", mod.SCHEMA["parameters"]["properties"]["action"]["enum"])
        v = json.loads(mod.walk_plan({"action": "validate", "bundle": self.bundle}))
        self.assertTrue(v["success"] and v["runnable"], v)
        v = json.loads(mod.walk_plan({"action": "validate", "bundle": "not: [valid"}))
        self.assertFalse(v["success"])


if __name__ == "__main__":
    unittest.main()
