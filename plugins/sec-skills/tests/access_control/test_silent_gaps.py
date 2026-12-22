"""Forms of code in which an operation once lost its finding: each must be read, or reported as not read."""

import unittest

from support import ProjectTest

OK, FINDING = False, True
MVC = "using Microsoft.AspNetCore.Mvc;\nusing Microsoft.AspNetCore.Authorization;\n"
APP = "using Microsoft.AspNetCore.Builder;\nvar builder = WebApplication.CreateBuilder(args);\nvar app = builder.Build();\n"
WEB = "import org.springframework.web.bind.annotation.*;\nimport org.springframework.security.access.prepost.*;\n"
CHAIN = """import org.springframework.security.config.*;
@Configuration @EnableMethodSecurity class SecurityConfig {
  @Bean SecurityFilterChain chain(HttpSecurity http) { http%s.authorizeHttpRequests(a -> a%s); return http.build(); }
  %s
}
"""
STAFF = '.requestMatchers("/admin/**").hasAuthority("staff").anyRequest().authenticated()'


class DotnetGapsTest(ProjectTest):
    def test_shared_base_actions_are_listed_for_every_controller(self):
        self.write("src/A.cs", MVC + """
public abstract class Crud : ControllerBase { [HttpDelete("{id}")] public IActionResult Delete(int id) { return Ok(); } }
[Route("boats")] [Authorize("boats")] public class BoatsController : Crud { }
[Route("crews")] public class CrewsController : Crud { }
""")
        self.assertEqual(self.operations(), {"DELETE /boats/{id}": ("boats", OK), "DELETE /crews/{id}": ("none", FINDING)})

    def test_controllers_of_two_namespaces_do_not_share_attributes(self):
        for version, mark in (("V1", '[Authorize("boats")] '), ("V2", "")):
            self.write(f"src/{version}/B.cs", MVC + f"""namespace A.{version};
[Route("{version}/boats")] {mark}public class BoatsController : ControllerBase {{ [HttpGet] public IActionResult L() {{ return Ok(); }} }}
""")
        self.assertEqual(self.operations(), {"GET /V1/boats": ("boats", OK), "GET /V2/boats": ("none", FINDING)})

    def test_parts_of_one_class_still_share_attributes(self):
        self.write("src/A.cs", MVC + 'namespace A;\n[Route("b")] [Authorize("b")] public partial class BController : ControllerBase { }\n')
        self.write("src/B.cs", MVC + "namespace A;\npublic partial class BController { [HttpGet] public IActionResult L() { return Ok(); } }\n")
        self.assertEqual(self.operations(), {"GET /b": ("b", OK)})

    def test_an_overload_does_not_hide_the_action_of_the_base(self):
        self.write("src/A.cs", MVC + """
public abstract class Base : ControllerBase { [HttpGet] public IActionResult Get() { return Ok(); } }
[Route("b")] public class BController : Base { [HttpGet("{id}")] [Authorize("b")] public IActionResult Get(int id) { return Ok(); } }
""")
        self.assertEqual(self.operations(), {"GET /b/{id}": ("b", OK), "GET /b": ("none", FINDING)})

    def test_tuple_results_are_read(self):
        self.write("src/A.cs", MVC + """
[Route("b")] public class BController : ControllerBase { [HttpDelete] public async Task<(int Total, string Name)> All() { return default; } }
""")
        self.assertEqual(self.operations(), {"DELETE /b": ("none", FINDING)})

    def test_a_group_variable_does_not_reach_the_next_method(self):
        self.write("src/A.cs", """using Microsoft.AspNetCore.Builder;
public static class E {
  public static void A(this IEndpointRouteBuilder app) { var g = app.MapGroup("/a"); g.MapDelete("/", () => 1); }
  public static void B(this IEndpointRouteBuilder app) { var g = app.MapGroup("/b"); g.RequireAuthorization("b"); g.MapGet("/", () => 1); }
}
""")
        self.assertEqual({k: v[0] for k, v in self.operations().items()}, {"DELETE /a": "none", "GET /b": "b"})

    def test_a_group_assigned_again_or_guarded_only_sometimes(self):
        self.write("src/A.cs", APP + """var g = app.MapGroup("/a"); g.MapGet("/", () => 1);
g = app.MapGroup("/b"); g.RequireAuthorization("b"); g.MapGet("/", () => 1);
var h = app.MapGroup("/c"); if (secured) { h.RequireAuthorization("c"); } h.MapGet("/", () => 1);
""")
        found = self.operations()
        self.assertEqual(found["GET /a"], ("none", FINDING))
        self.assertEqual(found["GET /c"], ("none", FINDING))

    def test_other_ways_to_open_an_endpoint(self):
        self.write("src/A.cs", APP + """app.MapDelete("/a", () => 1).RequireAuthorization("a").WithMetadata(new AllowAnonymousAttribute());
app.MapDelete("/b", [Open] () => 1);
app.MapDelete("/c", () => 1).OpenToAll();
public class OpenAttribute : System.Attribute, IAllowAnonymous { }
public static class X { public static T OpenToAll<T>(this T b) where T : IEndpointConventionBuilder { b.AllowAnonymous(); return b; } }
""")
        self.assertEqual({k: v[0] for k, v in self.operations().items()},
                         {"DELETE /a": "public", "DELETE /b": "public", "DELETE /c": "public"})

    def test_text_that_looks_like_a_comment_in_an_interpolation(self):
        self.write("src/A.cs", APP + 'var t = $"Accept: {(any ? "*/*" : "text/html")}";\napp.MapDelete("/a", () => 1);\n')
        self.assertEqual(self.operations(), {"DELETE /a": ("none", FINDING)})

    def test_a_region_name_with_an_apostrophe(self):
        self.write("src/A.cs", APP + "#region Don't touch \"this\napp.MapDelete(\"/a\", () => 1);\n#endregion\n")
        self.assertEqual(self.operations(), {"DELETE /a": ("none", FINDING)})

    def test_a_permission_under_a_symbol_is_a_finding(self):
        self.write("src/A.cs", APP + 'app.MapDelete("/a", () => 1)\n#if SAFE\n.RequireAuthorization("a")\n#endif\n;\n')
        self.assertIn(("unknown", FINDING), self.operations().values())

    def test_a_comment_never_closed_is_a_finding(self):
        self.write("src/A.cs", APP + "/* open\napp.MapDelete(\"/a\", () => 1);\n")
        self.assertEqual(self.operations(), {"src/A.cs (not read in full)": ("unknown", FINDING)})

    def test_map_with_a_constant_route(self):
        self.write("src/A.cs", APP + 'app.Map(Routes.Purge, () => 1);\npublic static class Routes { public const string Purge = "/purge"; }\n')
        self.assertEqual(self.operations(), {"ANY /purge": ("none", FINDING)})

    def test_a_mapping_no_controller_claims_is_a_finding(self):
        self.write("src/A.cs", MVC + "[Endpoint] public class Boats { [HttpDelete(\"/b\")] public int Drop() { return 1; } }\n")
        self.assertEqual(self.operations(), {"HttpDelete in Boats (not read)": ("unknown", FINDING)})

    def test_an_open_method_behind_a_protected_grpc_service(self):
        self.write("src/A.cs", APP + """app.MapGrpcService<Boats>();
[Authorize("boats")] public class Boats : BoatsBase { [AllowAnonymous] public override Task<R> Drop(Q q, C c) { return null; } }
""")
        found = self.operations()
        self.assertEqual(len(found), 2)
        self.assertIn(("boats", OK), found.values())
        self.assertIn(("public", FINDING), found.values())

    def test_policies_of_cors_are_not_permissions(self):
        self.write("src/A.cs", APP + """builder.Services.AddCors(o => o.AddPolicy("open", p => p.AllowAnyOrigin()));
builder.Services.AddCors(o => { o.AddPolicy("other", p => p.AllowAnyOrigin()); });
builder.Services.AddAuthorization(o => o.AddPolicy("boats", p => p.RequireRole("crew")));
app.MapGet("/a", () => 1).RequireAuthorization("open");
""")
        self.tailor()
        code, rows = self.findings("role-map")
        self.assertEqual(code, 1)
        self.assertIn("open", " ".join(text for _, _, text in rows))


class ServicesTest(ProjectTest):
    def service(self, name, auth, role, extra=""):
        self.write(f"src/{name}/{name}.csproj", f"<Project>{extra}</Project>")
        self.write(f"src/{name}/Program.cs", APP + f"""builder.Services.AddAuthorization(o => o.AddPolicy("manage", p => p.RequireRole("{role}")));
builder.Services.AddAuthorization(o => o.AddPolicy("one", p => p.RequireRole("clerk", "chief")));
app.MapControllers(){auth};
""")
        self.write(f"src/{name}/C.cs", MVC + f"""namespace {name};
[Route("{name}")] public class ItemsController : ControllerBase {{ [HttpGet] public IActionResult L() {{ return Ok(); }}
  [HttpPost] [Authorize("manage")] public IActionResult P() {{ return Ok(); }} }}
""")

    def test_a_service_does_not_lend_its_declarations(self):
        self.service("One", '.RequireAuthorization("one")', "clerk")
        self.service("Two", "", "chief")
        host = '<ProjectReference Include="..\\One\\One.csproj" /><ProjectReference Include="..\\Two\\Two.csproj" />'
        self.write("src/Host/Host.csproj", f"<Project>{host}</Project>")
        self.write("src/Host/Program.cs", "using Microsoft.AspNetCore.Builder;\nDistributedApplication.CreateBuilder(args);\n")
        found = self.operations()
        self.assertEqual(found["GET /One"], ("one", OK))
        self.assertEqual(found["GET /Two"], ("none", FINDING))
        _, out, _ = self.run_script("inventory")
        self.assertRegex(out, r'"POST /One".*roles: \["clerk"\]')
        self.assertRegex(out, r'"POST /Two".*roles: \["chief"\]')

    def test_a_referenced_library_belongs_to_the_service(self):
        self.service("One", "", "clerk", '<ProjectReference Include="../Lib/Lib.csproj" />')
        self.write("src/Lib/Lib.csproj", "<Project/>")
        self.write("src/Lib/P.cs", 'namespace Lib;\npublic static class P { public const string Read = "read"; }\n')
        self.write("src/One/M.cs", 'using Lib;\npublic static class M { public static void X(IEndpointRouteBuilder app) { app.MapGet("/m", () => 1).RequireAuthorization(P.Read); } }\n')
        self.assertEqual(self.operations()["GET /m"], ("read", OK))

    def test_maven_modules_keep_their_method_security(self):
        for name, config in (("one", "@EnableMethodSecurity "), ("two", "")):
            self.write(f"{name}/pom.xml", f"<project><artifactId>{name}</artifactId></project>")
            self.write(f"{name}/src/main/java/A.java", WEB + f"""{config}@SpringBootApplication class App {{ }}
@RestController class C {{ @GetMapping("/{name}") @PreAuthorize("hasAuthority('{name}')") public int a() {{ return 1; }} }}
""")
        found = self.operations()
        self.assertEqual(found["GET /one"], ("one", OK))
        self.assertTrue(found["GET /two"][1])


class SpringGapsTest(ProjectTest):
    def spring(self, rules=STAFF, matcher="", more="", controller=None):
        self.write("src/main/java/S.java", CHAIN % (matcher, rules, more))
        self.write("src/main/java/A.java", WEB + (controller or
                   '@RestController class A { @DeleteMapping("/admin/users") public void a() { } }\n'))
        return self.operations()

    def test_the_chain_holds_only_where_its_matcher_says(self):
        self.assertEqual(self.spring(), {"DELETE /admin/users": ("staff", OK)})
        self.assertEqual(self.spring(matcher='.securityMatcher("/api/**")'), {"DELETE /admin/users": ("none", FINDING)})
        self.assertEqual(self.spring(matcher=".securityMatcher(custom())"), {"DELETE /admin/users": ("unknown", FINDING)})

    def test_ignored_paths_are_open(self):
        for paths, wanted in (('"/admin/**"', "public"), ("paths()", "unknown")):
            found = self.spring(more=f"@Bean WebSecurityCustomizer w() {{ return web -> web.ignoring().requestMatchers({paths}); }}")
            self.assertEqual(found, {"DELETE /admin/users": (wanted, FINDING)})

    def test_a_rule_that_is_not_known_is_not_dropped(self):
        found = self.spring('.requestMatchers("/admin/**").not().hasRole("GUEST").anyRequest().hasAuthority("x")')
        self.assertEqual(found, {"DELETE /admin/users": ("unknown", FINDING)})

    def test_any_method_with_rules_by_method(self):
        found = self.spring('.requestMatchers(HttpMethod.GET, "/r/**").permitAll().anyRequest().hasAuthority("staff")',
                            controller='@RestController class A { @RequestMapping("/r/x") public void a() { } }\n')
        self.assertEqual(found, {"ANY /r/x": ("unknown", FINDING)})

    def test_overloads_and_generic_methods_are_read(self):
        found = self.spring(".anyRequest().denyAll()", '.securityMatcher("/other")', controller="""@RestController class A {
  @GetMapping("/a") @PreAuthorize("hasAuthority('a')") public int a() { return 1; }
  @PostMapping("/a") public int a(@RequestBody String b) { return 1; }
  @PostMapping("/g") public <T extends Item> T g(@RequestBody T b) { return b; }
}
""")
        self.assertEqual(found, {"GET /a": ("a", OK), "POST /a": ("none", FINDING), "POST /g": ("none", FINDING)})

    def test_either_side_of_an_expression_may_open_it(self):
        found = self.spring(matcher='.securityMatcher("/other")', controller='''@RestController class A {
  @GetMapping("/a") @PreAuthorize("""
      hasPermission(#id, 'a') or
      permitAll()""") public int a() { return 1; }
  @GetMapping("/b") @PreAuthorize("hasAuthority('b') OR permitAll()") public int b() { return 1; }
  @GetMapping("/c") @PreAuthorize("hasAuthority('salt or pepper')") public int c() { return 1; }
}
''')
        self.assertEqual({k: v[0] for k, v in found.items()}, {"GET /a": "public", "GET /b": "public", "GET /c": "salt or pepper"})

    def test_an_escaped_quote_in_a_text_block(self):
        found = self.spring(controller='@RestController class A { String t = """\n a \\""" /* b\n """;\n'
                                       '  @DeleteMapping("/admin/a") public void a() { } }\n')
        self.assertEqual(found, {"DELETE /admin/a": ("staff", OK)})

    def test_annotations_of_the_project_built_on_the_ones_of_spring(self):
        found = self.spring(controller="""@RestController public @interface Api { }
@DeleteMapping public @interface Drop { }
@Api class A { @DeleteMapping("/open") public void a() { }  @Drop public void b() { } }
""", matcher='.securityMatcher("/x")')
        self.assertEqual(found["DELETE /open"], ("none", FINDING))
        self.assertIn(("unknown", FINDING), found.values())

    def test_a_package_named_like_an_output_folder(self):
        self.write("src/main/java/org/x/build/A.java", WEB + '@RestController class A { @DeleteMapping("/a") public void a() { } }\n')
        self.assertEqual(self.operations(), {"DELETE /a": ("none", FINDING)})

    def test_kotlin_operations_are_a_finding(self):
        self.write("src/main/kotlin/A.kt", "import org.springframework.web.bind.annotation.*\n@RestController class A\n")
        self.assertEqual(self.operations(), {"src/main/kotlin/A.kt (not read)": ("unknown", FINDING)})


class CommandGapsTest(ProjectTest):
    def test_folders_that_do_not_exist_stop_the_checks(self):
        self.write("src/A.cs", APP + 'app.MapGet("/a", () => 1);\n')
        self.tailor("source_dirs: [./src/]\n")
        self.assertEqual(self.findings("declared-permissions")[0], 1)
        self.tailor("source_dirs: [sorce]\n")
        self.assertEqual(self.findings("declared-permissions")[0], 2)

    def test_a_skipped_class_refuses_nothing(self):
        self.write("src/A.cs", APP + 'app.MapGet("/a", () => 1).RequireAuthorization("a");\n')
        test = """using Xunit;
%spublic class T { [Fact] [Trait("refuses", "a")] public void X() { Assert.Equal(HttpStatusCode.Forbidden, r.StatusCode); } }
"""
        self.tailor()
        self.write("tests/T.cs", test % "")
        self.assertEqual(self.findings("refusal-tests")[0], 0)
        self.write("tests/T.cs", test % '[Ignore("later")] ')
        self.assertEqual(self.findings("refusal-tests")[0], 1)

    def test_an_inventory_with_quotes_matches_after_it_is_written(self):
        self.write("src/A.cs", APP + 'app.MapGet(Route("a\\\\b", "c, d # e"), () => 1).RequireAuthorization("a");\n')
        self.tailor()
        self.run_script("inventory", "--write")
        self.assertEqual(self.findings("inventory-current")[0], 0)

    def test_roles_of_mixed_expressions(self):
        from access_control import roles_for
        grants = {"a": ["x", "y"], "b": ["y"], "c": ["z"]}
        self.assertEqual(roles_for("(a + b) | c", grants), ["y", "z"])
        self.assertEqual(roles_for("a + (b | c)", grants), ["y"])


if __name__ == "__main__":
    unittest.main()
