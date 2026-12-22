"""Rules of the two frameworks that decide which declaration an operation gets: scope, inheritance, order, routes."""

import unittest

from support import ProjectTest

MVC = "using Microsoft.AspNetCore.Mvc;\nusing Microsoft.AspNetCore.Authorization;\nnamespace Port;\n"
APP = "using Microsoft.AspNetCore.Builder;\nvar builder = WebApplication.CreateBuilder(args);\nvar app = builder.Build();\n"
LIB = "using Microsoft.AspNetCore.Builder;\nnamespace Port;\n"
WEB = "import org.springframework.web.bind.annotation.*;\nimport org.springframework.security.access.prepost.*;\n"
SECURITY = """import org.springframework.security.config.*;
@Configuration @EnableMethodSecurity class SecurityConfig {
  @Bean SecurityFilterChain chain(HttpSecurity http) { http.authorizeHttpRequests(a -> %s); return http.build(); }
  %s
}
"""


class Case(ProjectTest):
    def permissions(self):
        return {identifier: permission for identifier, (permission, _) in self.operations().items()}


class DotnetRulesTest(Case):
    def test_a_conventional_route_does_not_cover_attribute_routes(self):
        self.write("src/P.cs", APP + 'app.MapControllerRoute("default", "{controller}/{action}").RequireAuthorization("office");\n')
        self.write("src/C.cs", MVC + """[Route("boats")] public class BoatsController : ControllerBase { [HttpDelete] public IActionResult D() => Ok(); }
public class HomeController : Controller { public IActionResult Index() => View(); }
""")
        self.assertEqual(self.permissions(), {"DELETE /boats": "none", "ANY /Home/Index": "office"})

    def test_attributes_of_the_handler_wherever_it_is(self):
        self.write("src/P.cs", APP + """var h = new Handlers();
app.MapPost("/a", Open).RequireAuthorization("x");
app.MapPost(handler: Handlers.Free, pattern: "/b").RequireAuthorization("x");
app.MapPost("/c", Port.Handlers.Free).RequireAuthorization("x");
app.MapPost("/d", h.Inner).RequireAuthorization("x");
app.MapPost("/e", Asked);
app.MapPost("/f", Elsewhere.Lost).RequireAuthorization("x");
[AllowAnonymous] static IResult Open() => Results.Ok();
[Authorize("asked")] static IResult Asked() => Results.Ok();
""")
        self.write("src/H.cs", MVC + """public class Handlers { [AllowAnonymous] public static IResult Free() => Results.Ok();
  [AllowAnonymous] public IResult Inner() => Results.Ok(); }
""")
        self.assertEqual(self.permissions(), {"POST /a": "public", "POST /b": "public", "POST /c": "public", "POST /d": "public",
                                              "POST /e": "asked", "POST /f": "unknown"})

    def test_an_override_keeps_the_attributes_of_the_base_action(self):
        self.write("src/C.cs", MVC + """public abstract class Crud<TKey> : ControllerBase {
  [HttpGet("{id}")] [AllowAnonymous] public virtual IActionResult Get(TKey id) => Ok();
  [HttpDelete("{id}")] [Authorize("drop")] public virtual IActionResult Drop(TKey id) => Ok(); }
[Route("boats")] public class BoatsController : Crud<int> {
  [Authorize("read")] public override IActionResult Get(int id) => Ok();
  public override IActionResult Drop(int id) => Ok(); }
""")
        self.assertEqual(self.permissions(), {"GET /boats/{id}": "public", "DELETE /boats/{id}": "drop"})

    def test_what_a_caller_asks_on_the_endpoint_a_method_returns(self):
        self.write("src/P.cs", APP + 'app.MapDrop().AllowAnonymous();\napp.MapRead().RequireAuthorization("read");\n')
        self.write("src/E.cs", LIB + """public static class E {
  public static RouteHandlerBuilder MapDrop(this IEndpointRouteBuilder app) => app.MapDelete("/b", () => 1).RequireAuthorization("x");
  public static RouteHandlerBuilder MapRead(this IEndpointRouteBuilder app) { var e = app.MapGet("/b", () => 1); return e; } }
""")
        self.assertEqual(self.permissions(), {"DELETE /b": "public", "GET /b": "read"})

    def test_a_group_passed_as_an_argument(self):
        self.write("src/P.cs", APP + """Boats.Map(app.MapGroup("/boats").RequireAuthorization("boats"));
var crews = app.MapGroup("/crews").RequireAuthorization("crews"); MapCrews(crews);
app.MapYard("/yard").MapGet("/q", () => 1);
static void MapCrews(RouteGroupBuilder group) { group.MapGet("/", () => 1); }
""")
        self.write("src/B.cs", LIB + """public static class Boats { public static void Map(RouteGroupBuilder group) { group.MapGet("/", () => 1); }
  public static RouteGroupBuilder MapYard(this IEndpointRouteBuilder app, string p) => app.MapGroup(p).RequireAuthorization("yard"); }
""")
        self.assertEqual(self.permissions(), {"GET /boats": "boats", "GET /crews": "crews", "GET /(group not resolved)/q": "yard"})

    def test_a_group_that_depends_on_a_condition_is_not_resolved(self):
        self.write("src/P.cs", APP + """var safe = app.MapGroup("/s").RequireAuthorization("s");
var g = safe is null ? app : safe;
g.MapGet("/a", () => 1);
""")
        self.assertEqual(self.permissions(), {"GET /a": "unknown"})

    def test_shortcuts_and_attributes_of_the_project(self):
        self.write("src/P.cs", APP + """app.MapGet("/a", () => 1).ForChiefs();
app.MapGet("/b", () => 1).Maybe();
app.MapGet("/c", [ChiefsOnly] () => 1);
app.MapGet("/d", [Needs("d")] () => 1);
""")
        self.write("src/E.cs", LIB + """public static class E {
  public static T ForChiefs<T>(this T b) where T : IEndpointConventionBuilder => b.RequireAuthorization("chief");
  public static T Maybe<T>(this T b) where T : IEndpointConventionBuilder { if (On) { b.RequireAuthorization("m"); } return b; } }
public class ChiefsOnlyAttribute : AuthorizeAttribute { public ChiefsOnlyAttribute() { Policy = "chief"; } }
public class NeedsAttribute : AuthorizeAttribute { public NeedsAttribute(string p) : base(p) { } }
""")
        self.assertEqual(self.permissions(), {"GET /a": "chief", "GET /b": "unknown", "GET /c": "chief", "GET /d": "unknown"})

    def test_a_marker_without_an_argument_names_itself(self):
        self.tailor("permission_markers: [ForChiefs]\n")
        self.write("src/P.cs", APP + 'app.MapGet("/a", () => 1).ForChiefs();\n')
        self.assertEqual(self.permissions(), {"GET /a": "ForChiefs"})

    def test_endpoints_of_libraries_and_static_files(self):
        self.write("src/Startup.cs", LIB + "public class Startup { public void Configure(IApplicationBuilder app) { "
                   'app.UseEndpoints(e => { e.MapMetrics(); }); } }\n')
        self.write("src/P.cs", APP + 'app.MapStaticAssets();\napp.MapFallbackToFile("index.html");\n')
        self.assertEqual(self.permissions(), {"MapMetrics /": "none"})

    def test_filter_methods_are_not_actions_and_every_route_counts(self):
        self.write("src/C.cs", MVC + """[Route("a")] [Route("b")] [Authorize("x")] public class BoatsController : Controller {
  [HttpGet] public IActionResult L() => Ok();
  public override void OnActionExecuting(ActionExecutingContext c) { } }
""")
        self.assertEqual(self.permissions(), {"GET /a": "x", "GET /b": "x"})

    def test_production_code_in_a_folder_named_like_tests(self):
        self.write("src/Lab/Lab.csproj", "<Project/>")
        self.write("src/Lab/Tests/C.cs", MVC + '[Route("t")] public class TController : ControllerBase { [HttpGet] public IActionResult L() => Ok(); }\n')
        self.assertEqual(self.permissions(), {"GET /t": "none"})


class SpringRulesTest(Case):
    def spring(self, controller, rules='a.anyRequest().hasAuthority("staff")', more=""):
        self.write("src/main/java/com/test/S.java", SECURITY % (rules, more))
        self.write("src/main/java/com/test/A.java", WEB + controller)
        return self.permissions()

    def test_the_nearest_class_decides_and_a_base_does_not_add_up(self):
        found = self.spring("""@PreAuthorize("hasAuthority('base')") abstract class Base { @GetMapping("/i") public int i() { return 1; } }
@RestController @RequestMapping("/a") @PreAuthorize("hasAuthority('own')") class A extends Base { @GetMapping("/x") public int x() { return 1; } }
""", "a.anyRequest().authenticated()")
        self.assertEqual(found, {"GET /a/x": "own", "GET /a/i": "base"})

    def test_an_override_of_a_generic_method(self):
        found = self.spring("""abstract class Crud<T, K> { @GetMapping("/{id}") public T get(@PathVariable K id) { return null; } }
@RestController @RequestMapping("/a") class A extends Crud<Boat, Long> {
  @Override @PreAuthorize("hasAuthority('read')") public Boat get(Long id) { return null; } }
""", "a.anyRequest().authenticated()")
        self.assertEqual(found, {"GET /a/{id}": "read"})

    def test_a_slash_at_the_end_is_another_route(self):
        found = self.spring('@RestController @RequestMapping("/r") class A { @GetMapping("/") public int x() { return 1; } }\n',
                            'a.requestMatchers("/r").hasRole("ADMIN").anyRequest().authenticated()')
        self.assertEqual(found, {"GET /r/": "signed-in"})

    def test_rules_written_elsewhere_are_not_resolved(self):
        controller = '@RestController class A { @GetMapping("/r") public int x() { return 1; } }\n'
        for rules in ('{ open(a); a.anyRequest().hasAuthority("staff"); }', '{ all.forEach(r -> r.configure(a)); a.anyRequest().hasAuthority("staff"); }'):
            self.assertEqual(self.spring(controller, rules), {"GET /r": "unknown"})
        own = controller.replace("public int", "@PreAuthorize(\"hasAuthority('r')\") public int")
        self.assertEqual(self.spring(own, rules), {"GET /r": "r"})

    def test_routes_known_only_from_the_configuration(self):
        rules = 'a.requestMatchers("/api/open/**").permitAll().anyRequest().hasAuthority("staff")'
        self.assertEqual(set(self.spring('@RestController @RequestMapping("${base}/open") class A { @GetMapping("/x") public int x() { return 1; } }\n',
                                         rules).values()), {"unknown"})
        self.assertEqual(self.spring('@RestController @RequestMapping("/open") class A { @GetMapping("/x") public int x() { return 1; } }\n', rules,
                                     'void p(PathMatchConfigurer c) { c.addPathPrefix("/api", x -> true); }'), {"GET /open/x": "unknown"})

    def test_a_public_rule_written_for_the_route_itself(self):
        self.spring('@RestController class A { @GetMapping("/v/{t}") public int x() { return 1; } }\n',
                    'a.requestMatchers("/v/{t}").permitAll().anyRequest().hasAuthority("staff")')
        self.assertEqual(self.operations(), {"GET /v/{t}": ("public", False)})

    def test_other_kinds_of_operation_are_said_not_read(self):
        self.write("src/main/java/com/test/R.java", 'import jakarta.ws.rs.*;\n@Path("/r") public class R { @DELETE public void d() { } }\n')
        found = self.spring('@RestController class A { @GetMapping("/a") public int x() { return 1; } }\n')
        self.assertEqual(sorted(found.values()), ["staff", "unknown"])


if __name__ == "__main__":
    unittest.main()
