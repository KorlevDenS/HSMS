"""Boundary and failure cases for the deliverables specified in TestPlan §7.1."""

import unittest
from report import assess, compile_report, distribution, summary


def case(key="unit"):
    return dict(
        check_id=key,
        type_id="5.2.2",
        module="common",
        requirement_id="NFR52",
        params={"class": "Test", "method": "check", "variant": "1", "dataset_id": "fixture"},
        expected=dict(outcome="PASS", state="OK", writes_n=1),
    )


def attempt(n=1, key="unit"):
    return dict(check_id=key, attempt=n, elapsed_ms=1, actual=case()["expected"], metrics={})


def document(plan, results):
    return compile_report(
        dict(
            schema_version=1,
            run_id="run",
            build="build",
            environment="env",
            start_utc="2026-01-01T00:00:00Z",
            end_utc="2026-01-01T00:00:01Z",
            plan=plan,
            results=results,
        )
    )


class TemplateTests(unittest.TestCase):
    def test_duplicates_and_unknown_ids(self):
        for plan, results in [
            ([], []),
            ([case(), case()], []),
            ([case()], [attempt(), attempt()]),
            ([case()], [attempt(key="other")]),
            ([case()], [attempt(0)]),
        ]:
            with self.assertRaises(ValueError):
                document(plan, results)

    def test_largest_attempt(self):
        bad = attempt()
        bad["actual"]["writes_n"] = 0
        doc = document([case()], [attempt(2), bad])
        self.assertEqual(doc["total"]["status"], "PASS")
        self.assertEqual([a["status"] for a in doc["checks"][0]["attempts"]], ["FAIL", "PASS"])
        self.assertEqual(doc["by_type"]["5.2.1"]["status"], "N/A")

    def test_missing_and_skipped(self):
        self.assertEqual(document([case()], [])["total"]["status"], "BLOCKED")
        for field, status in [("skip_code", "SKIP"), ("error_code", "BLOCKED")]:
            row = {"check_id": "unit", "attempt": 1, field: "code"}
            self.assertEqual(document([case()], [row])["total"]["status"], status)
        self.assertEqual(summary([dict(status="PASS"), dict(status="SKIP")])["status"], "BLOCKED")
        self.assertIsNone(summary([dict(status="BLOCKED")])["pass_rate"])

    def test_samples_and_counters(self):
        c = dict(case(), required=["api_ms"])
        for value in (None, [], [-1], [True], [float("nan")]):
            self.assertEqual(assess(c, dict(attempt(), metrics=dict(api_ms=value)))["status"], "BLOCKED")
        for value, status in [(500, "PASS"), (2000, "PASS"), (2000.0001, "FAIL")]:
            self.assertEqual(assess(c, dict(attempt(), metrics=dict(api_ms=[value])))["status"], status)
        self.assertEqual(assess(case(), dict(attempt(), metrics=dict(err_data_n=1)))["status"], "FAIL")
        self.assertEqual(distribution(range(100))["p95"], 94)

    def test_service_coverage(self):
        for hit, status in [(69, "FAIL"), (70, "PASS")]:
            row = dict(attempt(), metrics=dict(covered_n=hit, lines_n=100, branches_hit_n=0, branches_n=0))
            result = assess(case(), row)
            self.assertEqual(result["status"], status)
            self.assertIsNone(result["derived"]["branch_pct"])

    def test_business_order_and_deadline(self):
        expected = dict(steps=["first", "second"], mission_state="OK", incident_state="OK", insurance_state="OK")
        c = dict(
            case(),
            type_id="5.2.3",
            params=dict(flow="flow", browser="browser", dataset_id="demo"),
            expected=dict(expected, decision_late=False),
            required=["decision_ms"],
        )
        row = dict(
            attempt(),
            actual=expected,
            metrics=dict(err_links_n=0, err_audit_n=0, err_values_n=0, decision_ms=300000),
        )
        self.assertEqual(assess(c, row)["status"], "PASS")
        row["metrics"]["decision_ms"] += 1
        self.assertEqual(assess(c, row)["status"], "FAIL")
        row["metrics"]["decision_ms"] = 1
        row["actual"] = dict(expected, steps=["second", "first"])
        self.assertEqual(assess(c, row)["status"], "FAIL")

    def test_degradation_allowed_only_under_stress(self):
        plan, results = [], []
        for n, phase in enumerate(["base", "stress", "recovery"], 1):
            plan.append(
                dict(
                    case(phase),
                    type_id="5.2.7",
                    expected=dict(consistent=True),
                    params=dict(series="s", phase=phase, step_n=n, target_rps=100, window_s=1),
                )
            )
            results.append(
                dict(
                    attempt(key=phase),
                    actual=dict(consistent=True),
                    metrics=dict(
                        requests_n=100,
                        errors_n=int(n == 2),
                        users_n=50,
                        api_ms=[12],
                        http_5xx_n=0,
                        cpu_pct=40,
                        ram_peak_mib=512,
                        pool_peak_n=1,
                        err_lost_n=0,
                        err_tx_n=0,
                        err_restart_n=0,
                    ),
                )
            )
        self.assertEqual(document(plan, results)["series"]["s"]["first_degradation_step"], 2)
        self.assertEqual(document(plan, results)["total"]["status"], "PASS")
        self.assertEqual(document(plan[:2], results[:2])["total"]["status"], "BLOCKED")
        results[-1]["metrics"]["errors_n"] = 1
        self.assertEqual(document(plan, results)["total"]["status"], "FAIL")
