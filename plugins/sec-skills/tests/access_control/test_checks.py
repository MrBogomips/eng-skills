"""The four checks, the inventory and the reports, on whole projects."""

import re
import unittest

from support import FIXTURES, ProjectTest

APP = '''using Microsoft.AspNetCore.Builder;
var app = WebApplication.CreateBuilder(args).Build();
builder.Services.AddAuthorization(o => {
    o.AddPolicy("orders.read", p => p.RequireRole("clerk", "admin"));
    o.AddPolicy("orders.cancel", p => p.RequireRole("admin"));
    o.AddPolicy("profile.own", p => p.RequireAuthenticatedUser());
    o.AddPolicy("special", p => p.RequireAssertion(c => true));
});
'''
READ = 'app.MapGet("/orders", () => 1).RequireAuthorization("orders.read");\n'
CANCEL = 'app.MapPost("/orders/{id}/cancel", () => 1).RequireAuthorization("orders.cancel");\n'
TEST = '''public class T {{ [Fact{skip}] [Trait("refuses", "{permission}")]
    public async Task Refused() {{ var r = await As("clerk").PostAsync("/x"); Assert.Equal({status}, r.StatusCode); }} }}'''


class CheckTest(ProjectTest):
    def project(self, body, more=""):
        self.tailor(more)
        self.write("src/Program.cs", APP + body)

    def refusal(self, permission, status="HttpStatusCode.Forbidden", skip="", name="T"):
        self.write(f"tests/{name}.cs", TEST.format(permission=permission, status=status, skip=skip))

    # -- declared-permissions

    def test_declared_permissions(self):
        self.project(READ)
        self.assertEqual(self.findings("declared-permissions"), (0, []))
        self.project(READ + 'app.MapGet("/new", () => 1);\n')
        code, rows = self.findings("declared-permissions")
        self.assertEqual((code, len(rows)), (1, 1))
        self.assertEqual(rows[0][:2], ("SEC-A1", "src/Program.cs:10"))

    def test_an_accepted_exception_does_not_fail(self):
        self.write("docs/adr/0007.md", '---\nid: "0007"\nstatus: accepted\nrealizes: [SEC-A1]\n---\n')
        self.project(READ + 'app.MapGet("/metrics", () => 1);\n',
                     'exceptions:\n  - {rule: SEC-A1, subject: "GET /metrics", decision: "0007"}\n')
        code, out, _ = self.run_script("check", "declared-permissions")
        self.assertEqual(code, 0)
        self.assertIn("## Project exceptions", out)
        self.assertIn('waived_by: "0007"', out)
        self.assertIn("verdict: {high: 0, medium: 0, low: 0}", out)

    # -- inventory-current

    def test_the_inventory_follows_the_code(self):
        self.project(READ + CANCEL)
        self.assertEqual(self.findings("inventory-current")[0], 1)              # never written
        self.assertEqual(self.run_script("inventory", "--write")[0], 0)
        self.assertEqual(self.findings("inventory-current"), (0, []))
        self.project("// a line more\n\n" + READ + CANCEL)                       # lines moved: nothing changed
        self.assertEqual(self.findings("inventory-current"), (0, []))

    def test_every_kind_of_difference_is_a_finding(self):
        self.project(READ + CANCEL)
        self.run_script("inventory", "--write")
        self.write("src/Program.cs", APP.replace('"clerk", "admin"', '"clerk", "admin", "guest"') + READ
                   + 'app.MapGet("/new", () => 1).RequireAuthorization("special");\n')
        code, rows = self.findings("inventory-current")
        text = " / ".join(r[2] for r in rows)
        self.assertEqual((code, len(rows)), (1, 3))
        self.assertIn("GET /new is not in the inventory", text)
        self.assertIn("roles is admin, clerk, guest, the inventory says admin, clerk", text.replace("clerk, admin", "admin, clerk"))
        self.assertIn("POST /orders/{id}/cancel is in the inventory and no longer in the code", text)

    def test_the_inventory_stays_inside_the_project(self):
        self.project(READ)
        path = self.root / ".sec-skills/access-control.md"
        path.write_text(path.read_text().replace("docs/access-inventory.md", "../out.md"))
        self.assertEqual(self.run_script("inventory", "--write")[0], 2)
        self.assertFalse((self.root.parent / "out.md").exists())

    # -- refusal-tests

    def test_a_permission_needs_a_test_that_runs_and_sees_the_refusal(self):
        self.project(CANCEL)
        self.assertEqual(self.findings("refusal-tests")[0], 1)
        self.refusal("orders.cancel")
        self.assertEqual(self.findings("refusal-tests"), (0, []))
        for case in ({"status": "HttpStatusCode.OK"}, {"status": "HttpStatusCode.Unauthorized"},
                     {"skip": '(Skip = "slow")'}):
            with self.subTest(case=case):
                self.refusal("orders.cancel", **case)
                self.assertEqual(self.findings("refusal-tests")[0], 1)

    def test_a_test_of_a_permission_nobody_asks_for(self):
        self.project(CANCEL)
        self.refusal("orders.cancel")
        self.refusal("orders.cancle", name="U")
        code, rows = self.findings("refusal-tests")
        self.assertEqual((code, [r[1] for r in rows]), (1, ["tests/U.cs:2"]))

    def test_a_permission_of_every_signed_in_user_is_refused_to_the_others(self):
        self.project('app.MapGet("/me", () => 1).RequireAuthorization("profile.own");\n')
        self.refusal("profile.own", status="HttpStatusCode.Unauthorized")
        self.assertEqual(self.findings("refusal-tests"), (0, []))

    # -- role-map

    def test_role_map(self):
        self.project(READ + 'app.MapGet("/x", () => 1).RequireAuthorization("typo.read");\n'
                     'app.MapGet("/y", () => 1).RequireAuthorization("special");\n')
        code, rows = self.findings("role-map")
        self.assertEqual((code, len(rows)), (1, 2))
        self.assertIn("typo.read is asked for and not registered", rows[0][2])
        self.assertIn("no role known to hold special", rows[1][2])
        self.project(READ + 'app.MapGet("/y", () => 1).RequireAuthorization("special");\n',
                     "roles:\n  - {role: auditor, permissions: [special]}\n")
        self.assertEqual(self.findings("role-map"), (0, []))

    def test_role_map_is_not_run_when_roles_do_not_grant(self):
        self.project(READ)
        path = self.root / ".sec-skills/access-control.md"
        path.write_text(path.read_text().replace("permission_model: role-based", "permission_model: attribute-based"))
        code, out, _ = self.run_script("check", "role-map")
        self.assertEqual(code, 2)
        self.assertIn("not run: permission_model is attribute-based", out)

    # -- not run is never clean

    def test_not_run(self):
        code, out, _ = self.run_script("check", "declared-permissions")
        self.assertEqual(code, 2)
        self.assertIn("Outcome: not run: tailoring file", out)
        self.tailor()
        self.write("app.py", "x = 1")
        self.assertIn("no ASP.NET Core or Spring code found", self.run_script("check", "role-map")[1])
        self.write("src/A.cs", "using Microsoft.AspNetCore;\nclass A { }")
        code, out, _ = self.run_script("check", "declared-permissions")
        self.assertEqual(code, 2)
        self.assertIn("no operation found", out)

    def test_config_refuses_a_value_it_does_not_know(self):
        self.tailor()
        self.assertEqual(self.run_script("config")[0], 0)
        path = self.root / ".sec-skills/access-control.md"
        path.write_text(path.read_text().replace("protocol: oidc", "protocol: magic"))
        code, _, err = self.run_script("config")
        self.assertEqual(code, 2)
        self.assertIn("protocol is magic", err)

    def test_config_refuses_what_a_check_would_refuse(self):
        for more in ("source_dirs: src\n", "roles:\n  - {role: x}\n", "exceptions:\n  - {rule: SEC-A1, subject: x}\n",
                     "data_rules:\n  - {name: own shop}\n"):
            with self.subTest(more=more):
                self.tailor(more)
                self.assertEqual(self.run_script("config")[0], 2)

    def test_config_lists_the_choices_nobody_made(self):
        self.tailor()
        path = self.root / ".sec-skills/access-control.md"
        path.write_text(path.read_text().replace("protocol: oidc", "protocol: null"))
        code, out, _ = self.run_script("config")
        self.assertEqual(code, 0)
        self.assertIn("not chosen yet: protocol", out)


class ReportTest(ProjectTest):
    def test_every_report_opens_with_what_it_does_not_cover_and_never_says_all_is_well(self):
        self.tailor()
        self.write("src/Program.cs", APP + READ)
        self.write("web/package.json", "{}")
        reports = [self.run_script("survey")[1]] + [self.run_script("check", c)[1] for c in
                                                    ("declared-permissions", "inventory-current", "refusal-tests", "role-map")]
        for report in reports:
            with self.subTest(report=report.splitlines()[0]):
                self.assertEqual(re.findall(r"^## (.*)$", report, re.MULTILINE)[0], "Not covered")
                self.assertIn("Node.js: `web/package.json`", report)
                self.assertNotRegex(report.lower(), r"\bpassed\b|\bgreen\b|\bcompliant\b|is secure")

    def test_a_survey_does_not_judge(self):
        self.write("src/Program.cs", APP + READ + 'app.MapGet("/new", () => 1);\n')
        code, out, _ = self.run_script("survey")
        self.assertEqual(code, 0)
        self.assertIn("nothing declared", out)
        self.assertIn("no fallback policy in the code", out)
        self.assertNotRegex(out, r"\bhigh\b|\bmedium\b|Correction")

    def test_a_survey_says_what_makes_an_operation_public_when_it_is_not_the_operation(self):
        self.write("src/Program.cs", APP + '''var g = app.MapGroup("/g").AllowAnonymous();
g.MapGet("/far", () => 1);
app.MapGet("/own", () => 1).AllowAnonymous();
''')
        _, out, _ = self.run_script("survey")
        self.assertRegex(out, r"GET /g/far \|[^|]*\| anyone, through `src/Program.cs:\d+` \|")
        self.assertRegex(out, r"GET /own \|[^|]*\| anyone \|")


class FixtureTest(ProjectTest):
    """The projects the evals use, read whole."""

    def survey_of(self, name):
        import access_control
        import sec_common
        readings, _ = access_control.read_project(FIXTURES / name, sec_common.Tailoring("t", {}, {}))
        return {o.id: (o.permission, bool(o.problem)) for r in readings for o in r.operations}

    def test_docks(self):
        ops = self.survey_of("docks-net")
        self.assertEqual(len(ops), 10)
        self.assertEqual({k for k, v in ops.items() if v[1]},
                         {"GET /health", "POST /appointments/{id:guid}/reschedule", "GET /appointments/export"})

    def test_shelter(self):
        ops = self.survey_of("shelter-java")
        self.assertEqual(len(ops), 8)
        self.assertEqual({k: v[0] for k, v in ops.items() if v[1]},
                         {"GET /animals": "public", "GET /animals/{name}/medical-notes": "public",
                          "POST /animals/{name}/transfer": "signed-in"})


if __name__ == "__main__":
    unittest.main()
