"""Operations of Spring projects. An annotation without effect or a rule not understood must be a finding."""

import unittest

import access_java
from support import ProjectTest

OK, FINDING = False, True
CONFIG = '''package x;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
@Configuration
%s
class SecurityConfig {
    @Bean SecurityFilterChain api(HttpSecurity http) throws Exception {
        return http.authorizeHttpRequests(auth -> auth%s).build();
    }
}'''


class SpringTest(ProjectTest):
    def spring(self, controller, rules=".anyRequest().authenticated()", switch="@EnableMethodSecurity"):
        self.write("src/main/java/x/SecurityConfig.java", CONFIG % (switch, rules))
        self.write("src/main/java/x/C.java", "package x;\nimport org.springframework.web.bind.annotation.*;\n" + controller)
        return self.operations()

    def test_method_annotations(self):
        ops = self.spring('''
class P { static final String CANCEL = "orders.cancel"; }
@RestController @RequestMapping("/orders")
class OrderController {
    OrderController(Store store) { }
    @GetMapping @PreAuthorize("hasAuthority('orders.read')") List<Order> list() { return null; }
    @PostMapping("/{id}/cancel") @PreAuthorize("hasAuthority('" + P.CANCEL + "') and @owner.check(#id)") void cancel(@PathVariable long id) { }
    @GetMapping({"/a", "/b"}) @PreAuthorize("hasAnyRole('X', 'ROLE_Y')") String two() { return ""; }
    @RequestMapping(value = "/r", method = RequestMethod.PUT) @PreAuthorize("hasAuthority('a') or hasAuthority('b')") void r() { }
    @DeleteMapping("/{id}") void delete(@PathVariable long id) { }
}''')
        self.assertEqual(ops, {
            "GET /orders": ("orders.read", OK), "POST /orders/{id}/cancel": ("orders.cancel", OK),
            "GET /orders/a": ("roles:X,Y", OK), "GET /orders/b": ("roles:X,Y", OK), "PUT /orders/r": ("a | b", OK),
            "DELETE /orders/{id}": ("signed-in", FINDING)})

    def test_expressions_not_understood_are_unknown(self):
        cases = {"hasAuthority('a')": ("permission", "a"), "permitAll()": ("public", ""),
                 "isAuthenticated()": ("signed-in", ""), "denyAll()": ("permission", "nobody"),
                 "hasAuthority('a') or #id == authentication.name": ("unknown", None),
                 "@access.can(#id)": ("unknown", None), "hasAuthority('a') or permitAll()": ("public", ""),
                 "(hasAuthority('a') or hasAuthority('b')) and hasAuthority('c')": ("permission", "(a | b) + c"),
                 "#id == 1 and isAuthenticated()": ("unknown", None)}
        for expression, (kind, value) in cases.items():
            with self.subTest(expression=expression):
                got = access_java.spel(expression, set())
                self.assertEqual(got[0], kind)
                if value is not None:
                    self.assertEqual(got[1], value)

    def test_either_quote_and_nothing_left_out(self):
        self.assertEqual(access_java.spel('hasAuthority("ROLE_ADMIN")', set()), ("roles", "roles:ADMIN"))
        self.assertEqual(access_java.spel("hasAnyAuthority('a', \"b\")", set()), ("permission", "a | b"))
        self.assertEqual(access_java.spel("hasAnyAuthority('a', #x)", set())[0], "unknown")

    def test_method_security_not_switched_on(self):
        body = '@RestController class A { @GetMapping("/a") %s String a() { return ""; } }'
        self.assertEqual(self.spring(body % "@PreAuthorize(\"hasAuthority('a')\")", switch=""), {"GET /a": ("signed-in", FINDING)})
        self.assertEqual(self.spring(body % '@Secured("ROLE_A")'), {"GET /a": ("signed-in", FINDING)})
        self.assertEqual(self.spring(body % '@Secured("ROLE_A")', switch="@EnableMethodSecurity(securedEnabled = true)"),
                         {"GET /a": ("roles:A", OK)})

    def test_an_annotation_without_effect_is_said_whatever_the_chain_does(self):
        body = '@RestController class A { @GetMapping("/a") @PreAuthorize("hasAuthority(\'a\')") String a() { return ""; } }'
        for rule, permission in (('.requestMatchers("/a").permitAll()', "public"), (".anyRequest().denyAll()", "nobody"),
                                 ('.requestMatchers("/a").hasAuthority("b")', "b")):
            with self.subTest(rule=rule):
                self.assertEqual(self.spring(body, rule, switch=""), {"GET /a": (permission, FINDING)})

    def test_a_public_pattern_is_a_finding_and_an_exact_path_is_not(self):
        body = '''@RestController class A { @GetMapping("/open") String a() { return ""; }
            @GetMapping("/docs/{id}") String b() { return ""; } @PostMapping("/docs/{id}") String c() { return ""; } }'''
        ops = self.spring(body, '.requestMatchers("/open").permitAll().requestMatchers(HttpMethod.GET, "/docs/**").permitAll()'
                                '.requestMatchers("/docs/**").hasAuthority("docs.write").anyRequest().authenticated()')
        self.assertEqual(ops, {"GET /open": ("public", OK), "GET /docs/{id}": ("public", FINDING),
                               "POST /docs/{id}": ("docs.write", OK)})

    def test_the_first_matching_rule_wins(self):
        ops = self.spring('@RestController class A { @GetMapping("/a/b") String a() { return ""; } }',
                          '.requestMatchers("/a/*").hasRole("R").requestMatchers("/a/b").permitAll()')
        self.assertEqual(ops, {"GET /a/b": ("roles:R", OK)})

    def test_public_on_the_method_does_not_open_what_the_chain_closes(self):
        ops = self.spring('@RestController class A { @GetMapping("/a") @PreAuthorize("permitAll()") String a() { return ""; } }')
        self.assertEqual(ops, {"GET /a": ("signed-in", FINDING)})

    def test_a_matcher_not_resolved_and_two_chains(self):
        body = '@RestController class A { @GetMapping("/a") String a() { return ""; } }'
        self.assertEqual(self.spring(body, ".requestMatchers(open()).permitAll().anyRequest().hasAuthority(\"x\")"),
                         {"GET /a": ("unknown", FINDING)})
        self.write("src/main/java/x/Second.java", (CONFIG % ("", '.anyRequest().hasAuthority("y")')).replace("SecurityConfig", "Second"))
        self.assertEqual(self.spring(body, '.anyRequest().hasAuthority("x")'), {"GET /a": ("none", FINDING)})

    def test_rules_added_in_two_calls_of_one_method_are_one_chain(self):
        self.write("src/main/java/x/C.java", '''package x;
import org.springframework.web.bind.annotation.*;
@RestController class A { @GetMapping("/a") String a() { return ""; } @GetMapping("/b") String b() { return ""; }
  @GetMapping("/c") String c() { return ""; } @GetMapping("/d") String d() { return ""; } }
class Config {
    @Bean SecurityFilterChain api(HttpSecurity http) {
        String[] open = {"/a", "/z"};
        http.authorizeHttpRequests(r -> r.requestMatchers(PathRequest.toStaticResources().atCommonLocations()).permitAll()
            .requestMatchers(open).permitAll().requestMatchers(antMatcher("/b")).hasAuthority(Roles.ADMIN));
        if (dev) { http.authorizeHttpRequests(r -> r.requestMatchers("/c").hasAuthority("c")); }
        return http.build();
    }
}
final class Roles { static final String ADMIN = "ROLE_ADMIN"; }''')
        self.assertEqual(self.operations(), {"GET /a": ("public", OK), "GET /b": ("roles:ADMIN", OK), "GET /c": ("c", OK),
                                             "GET /d": ("none", FINDING)})

    def test_the_annotation_on_the_method_replaces_the_one_on_the_class(self):
        ops = self.spring('''@RestController @PreAuthorize("hasAuthority('class')") class A {
            @GetMapping("/a") String a() { return ""; }
            @GetMapping("/b") @PreAuthorize("hasAuthority('own')") String b() { return ""; } }''')
        self.assertEqual(ops, {"GET /a": ("class", OK), "GET /b": ("own", OK)})

    def test_mappings_of_an_interface_and_of_one_not_in_the_sources(self):
        ops = self.spring('''interface OrdersApi { @GetMapping("/orders") @PreAuthorize("hasAuthority('o')") String list(); }
            @RestController class A implements OrdersApi { @Override public String list() { return ""; } }
            @RestController class B implements GeneratedApi { }''')
        self.assertEqual(ops, {"GET /orders": ("o", OK), "B through GeneratedApi (not read)": ("unknown", FINDING)})

    def test_an_annotation_of_the_project(self):
        ops = self.spring('''@Retention(RUNTIME) @PreAuthorize("hasAuthority('x')") @interface CanX { }
            @PreAuthorize("isAuthenticated()") @interface SignedIn { }
            @RestController class A { @GetMapping("/a") @CanX String a() { return ""; } @GetMapping("/me") @SignedIn String me() { return ""; } }''')
        self.assertEqual(ops, {"GET /a": ("x", OK), "GET /me": ("SignedIn", OK)})

    def test_exposures_of_other_kinds_are_not_silent(self):
        ops = self.spring('@RepositoryRestResource interface Orders extends JpaRepository<Order, Long> { }')
        self.assertEqual(list(ops.values()), [("unknown", FINDING)])


if __name__ == "__main__":
    unittest.main()
