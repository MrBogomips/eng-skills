"""Operations of ASP.NET Core projects. A declaration that is missed must be a finding, never a silent pass."""

import unittest

from support import ProjectTest

HEAD = "using Microsoft.AspNetCore.Builder;\n"
APP = HEAD + "var builder = WebApplication.CreateBuilder(args);\nvar app = builder.Build();\n"
OK, FINDING = False, True


class MinimalApiTest(ProjectTest):
    def program(self, body, head=APP):
        self.write("src/Api/Program.cs", head + body)
        return self.operations()

    def test_permission_public_signed_in_and_nothing(self):
        ops = self.program('''
app.MapGet("/a", () => 1).RequireAuthorization("a.read");
app.MapGet("/b", () => 1).AllowAnonymous();
app.MapGet("/c", () => 1).RequireAuthorization();
app.MapGet("/d", () => 1);
''')
        self.assertEqual(ops, {"GET /a": ("a.read", OK), "GET /b": ("public", OK), "GET /c": ("signed-in", FINDING),
                               "GET /d": ("none", FINDING)})

    def test_a_neighbour_on_the_same_group_lends_nothing(self):
        ops = self.program('''
var group = app.MapGroup("/orders");
group.MapGet("/", () => 1).RequireAuthorization("orders.read");
group.MapPost("/{id}/move", (int id) => id);
group.MapDelete("/{id}", (int id) => id).RequireAuthorization("orders.cancel");
''')
        self.assertEqual(ops["POST /orders/{id}/move"], ("none", FINDING))
        self.assertEqual(ops["GET /orders"], ("orders.read", OK))
        self.assertEqual(ops["DELETE /orders/{id}"], ("orders.cancel", OK))

    def test_a_group_lends_its_permission_and_not_its_publicity(self):
        ops = self.program('''
var closed = app.MapGroup("/closed").RequireAuthorization("x");
closed.MapGet("/1", () => 1);
var open = app.MapGroup("/open").AllowAnonymous();
open.MapGet("/1", () => 1);
var late = app.MapGroup("/late");
late.MapGet("/1", () => 1);
late.RequireAuthorization("y");
''')
        self.assertEqual(ops, {"GET /closed/1": ("x", OK), "GET /open/1": ("public", FINDING), "GET /late/1": ("y", OK)})

    def test_public_wins_over_a_permission_and_is_reported(self):
        ops = self.program('app.MapGet("/a", () => 1).RequireAuthorization("x").AllowAnonymous();\n')
        self.assertEqual(ops["GET /a"], ("public", FINDING))

    def test_nested_groups_and_chained_groups(self):
        ops = self.program('''
var v1 = app.MapGroup("/v1").RequireAuthorization("base");
var items = v1.MapGroup("/items").RequireAuthorization("items");
items.MapGet("/", () => 1);
app.MapGroup("/v2").RequireAuthorization("two").MapGet("/z", () => 1);
''')
        self.assertEqual(ops, {"GET /v1/items": ("base + items", OK), "GET /v2/z": ("two", OK)})

    def test_an_extension_method_takes_the_context_of_each_caller(self):
        self.write("src/Api/Orders.cs", HEAD + '''
public static class Orders {
    public static void MapOrders(this IEndpointRouteBuilder routes) {
        routes.MapGet("/orders", () => 1);
        var admin = routes.MapGroup("/admin");
        admin.MapPost("/orders", () => 1).RequireAuthorization("orders.admin");
    }
}''')
        ops = self.program('app.MapGroup("/a").RequireAuthorization("a").MapOrders();\napp.MapGroup("/b").MapOrders();\n')
        self.assertEqual(ops, {"GET /a/orders": ("a", OK), "POST /a/admin/orders": ("a + orders.admin", OK),
                               "GET /b/orders": ("none", FINDING), "POST /b/admin/orders": ("orders.admin", OK)})

    def test_the_group_an_extension_returns_takes_what_its_caller_asks(self):
        self.write("src/Api/Orders.cs", HEAD + '''
public static class Orders {
    public static RouteGroupBuilder MapOrders(this IEndpointRouteBuilder routes) {
        var api = routes.MapGroup("orders");
        api.MapGet("/", () => 1);
        routes.MapGet("/loose", () => 1);
        return api;
    }
}''')
        ops = self.program('var versioned = app.NewVersionedApi("x");\nversioned.MapOrders().RequireAuthorization("o");\n')
        self.assertEqual(ops, {"GET /orders": ("o", OK), "GET /loose": ("none", FINDING)})

    def test_a_group_handed_to_a_method_that_asks_on_it(self):
        self.write("src/Api/Todos.cs", HEAD + '''
public class Todos : IEndpointGroup {
    public static void Map(RouteGroupBuilder group) { group.RequireAuthorization("todo"); group.MapPost("/t", () => 1); }
}
public class Others : IEndpointGroup {
    public static void Map(RouteGroupBuilder group) { group.MapPost("/o", () => 1); }
}''')
        self.assertEqual(self.program(""), {"POST /t": ("todo", OK), "POST /o": ("none", FINDING)})

    def test_the_project_s_own_version_of_a_verb(self):
        self.write("src/Api/Ext.cs", HEAD + '''
public static class Ext {
    public static RouteHandlerBuilder MapGet(this IEndpointRouteBuilder builder, Delegate handler, string pattern = "") {
        return builder.MapGet(pattern, handler).WithName(handler.Method.Name);
    }
}''')
        ops = self.program('app.MapGet(List, "/items").RequireAuthorization("x");\napp.MapGet(One);\napp.MapGet("/plain", () => 1);\n'
                           "static int List() => 1;\nstatic int One() => 1;\n")
        self.assertEqual(ops, {"GET /items": ("x", OK), "GET /(route not resolved: One)": ("none", FINDING),
                               "GET /plain": ("none", FINDING)})

    def test_an_extension_called_twice_is_read_once_and_the_same_route_twice_is_two(self):
        self.write("src/Api/D.cs", HEAD + '''
public static class D { public static void MapDefaults(this WebApplication app) { app.MapHealthChecks("/health"); } }''')
        self.write("src/B/Program.cs", APP + "app.MapDefaults();\n")
        ops = self.program('''app.MapDefaults();
app.MapGet("/x", () => 1).HasApiVersion(1.0).RequireAuthorization("x");
app.MapGet("/x", () => 2).HasApiVersion(2.0);''')
        self.assertEqual(ops, {"MapHealthChecks /health": ("none", FINDING), "GET /x [src/Api/Program.cs] #1": ("x", OK),
                               "GET /x [src/Api/Program.cs] #2": ("none", FINDING)})

    def test_constants_nameof_and_what_is_not_resolved(self):
        self.write("src/Api/Policies.cs", '''namespace X;
public static class Policies { public const string Prefix = "orders."; public const string Read = Prefix + "read"; }''')
        ops = self.program('''
app.MapGet("/a", () => 1).RequireAuthorization(Policies.Read);
app.MapGet("/b", () => 1).RequireAuthorization(nameof(Policies.Read));
app.MapGet("/c", () => 1).RequireAuthorization(PolicyFor("x"));
app.MapGet("/d", () => 1).RequireAuthorization($"{Policies.Prefix}x");
app.MapGet("/e", () => 1).RequireAuthorization(p => p.RequireRole("x"));
''')
        self.assertEqual(ops["GET /a"], ("orders.read", OK))
        self.assertEqual(ops["GET /b"], ("Read", OK))
        for route in "cde":
            self.assertEqual(ops[f"GET /{route}"], ("unknown", FINDING))

    def test_attributes_on_the_handler(self):
        self.write("src/Api/Handlers.cs", '''using Microsoft.AspNetCore.Authorization;
public static class Handlers { [Authorize("h")] public static int Get() => 1; public static int Bare() => 1; }''')
        ops = self.program('''
app.MapGet("/a", [Authorize(Policy = "x")] (int id) => id);
app.MapGet("/b", Handlers.Get);
app.MapGet("/c", Handlers.Bare);
''')
        self.assertEqual(ops, {"GET /a": ("x", OK), "GET /b": ("h", OK), "GET /c": ("none", FINDING)})

    def test_comments_and_strings_declare_nothing(self):
        ops = self.program('''
app.MapGet("/a", () => ".RequireAuthorization(\\"x\\")"); // .RequireAuthorization("x");
/* app.MapGet("/hidden", () => 1); */
app.MapGet("/b", () => @"C:\\") /* .AllowAnonymous() */;
app.MapGet("/c", () => """ quote " .AllowAnonymous() """).RequireAuthorization("c");
''')
        self.assertEqual(ops, {"GET /a": ("none", FINDING), "GET /b": ("none", FINDING), "GET /c": ("c", OK)})

    def test_other_endpoints_and_unknown_maps(self):
        ops = self.program('''
app.MapHub<Chat>("/chat").RequireAuthorization("chat");
app.MapHealthChecks("/health").AllowAnonymous();
app.MapMethods("/m", new[] { "GET", "PUT" }, () => 1).RequireAuthorization("m");
app.MapSomethingNew("/n");
var dto = mapper.Map<Dto>(order); var other = mapper.MapTo(order);
''')
        self.assertEqual(ops, {"MapHub /chat": ("chat", OK), "MapHealthChecks /health": ("public", OK),
                               "GET,PUT /m": ("m", OK), "MapSomethingNew /n": ("none", FINDING)})

    def test_a_marker_of_the_project(self):
        self.tailor("permission_markers: [RequirePermission]\n")
        ops = self.program('''
app.MapGet("/a", () => 1).RequirePermission("a");
app.MapGet("/b", () => 1).RequirePermission(Permission.OrdersRead);
app.MapGet("/c", () => 1).RequirePermission(Compute());
''')
        self.assertEqual(ops, {"GET /a": ("a", OK), "GET /b": ("Permission.OrdersRead", OK), "GET /c": ("unknown", FINDING)})

    def test_an_endpoint_kept_in_a_variable(self):
        ops = self.program('var e = app.MapGet("/a", () => 1);\ne.RequireAuthorization("x");\n')
        self.assertEqual(ops, {"GET /a": ("x", OK)})

    def test_the_same_route_in_two_services(self):
        self.write("src/Other/Program.cs", APP + 'app.MapGet("/health", () => 1).AllowAnonymous();\n')
        ops = self.program('app.MapGet("/health", () => 1);\n')
        self.assertEqual(ops, {"GET /health [src/Api/Program.cs]": ("none", FINDING),
                               "GET /health [src/Other/Program.cs]": ("public", OK)})


class ControllerTest(ProjectTest):
    def controller(self, text, program=APP + "app.MapControllers();\n"):
        self.write("src/Api/Program.cs", program)
        self.write("src/Api/C.cs", "using Microsoft.AspNetCore.Mvc;\nusing Microsoft.AspNetCore.Authorization;\n" + text)
        return self.operations()

    def test_class_and_action_declarations(self):
        ops = self.controller('''
[ApiController]
[Route("api/[controller]")]
[Authorize(Policy = "orders")]
public class OrdersController : ControllerBase
{
    public OrdersController(IStore store) { }
    [HttpGet] public IActionResult List() => Ok();
    [HttpPost("{id:int}/cancel"), Authorize("orders.cancel")] public IActionResult Cancel(int id) { return Ok(); }
    [HttpGet("status")] [AllowAnonymous] public Task<ActionResult<Dictionary<string, int>>> Status([FromQuery] int a) => null;
    [HttpGet("roles")] [Authorize(Roles = "b, a")] public IActionResult Roles() => Ok();
    [NonAction] public int Helper() => 1;
    private int Hidden() => 1;
    [HttpGet("/absolute")] public IActionResult Absolute() => Ok();
}''')
        self.assertEqual(ops, {
            "GET /api/Orders": ("orders", OK), "POST /api/Orders/{id:int}/cancel": ("orders + orders.cancel", OK),
            "GET /api/Orders/status": ("public", OK), "GET /api/Orders/roles": ("orders + roles:a,b", OK),
            "GET /absolute": ("orders", OK)})

    def test_public_on_the_class_silences_the_action(self):
        ops = self.controller('''
[ApiController, Route("x"), AllowAnonymous]
public class XController : ControllerBase {
    [HttpGet] public int Get() => 1;
    [HttpPost] [Authorize("x.write")] public int Post() => 1;
}''')
        self.assertEqual(ops, {"GET /x": ("public", FINDING), "POST /x": ("public", FINDING)})

    def test_declarations_and_actions_come_from_the_base_class(self):
        ops = self.controller('''
[Authorize("base")]
public abstract class SecureController : ControllerBase { [HttpGet("ping")] public int Ping() => 1; }
[Route("y")] public class YController : SecureController { [HttpGet] public int Get() => 1; }
[Route("z")] public class ZController : ControllerBase { [HttpGet] public int Get() => 1; }''')
        self.assertEqual(ops, {"GET /y": ("base", OK), "GET /y/ping": ("base", OK), "GET /z": ("none", FINDING)})

    def test_every_controller_takes_what_is_asked_where_they_are_mapped(self):
        ops = self.controller('[Route("z")] public class ZController : ControllerBase { [HttpGet] public int Get() => 1; }',
                              APP + 'app.MapControllers().RequireAuthorization("all");\n')
        self.assertEqual(ops, {"GET /z": ("all", OK)})

    def test_conventional_actions_are_operations(self):
        ops = self.controller("public class HomeController : Controller { public IActionResult Index() => View(); }",
                              APP + 'app.MapDefaultControllerRoute();\n')
        self.assertEqual(ops, {"ANY /Home/Index": ("none", FINDING)})


if __name__ == "__main__":
    unittest.main()
