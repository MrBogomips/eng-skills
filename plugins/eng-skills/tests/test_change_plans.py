"""Tests of skills/safe-migration/scripts/change_plans.py, on throwaway repositories."""

import io
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "safe-migration" / "scripts"))

import change_plans  # noqa: E402

SQL = "db/migration/V2__change.sql"
PLAN = "docs/changes/booking-email.md"
PHASED = """---
change: the column contact of booking is called email
way: phased
phase: add
owner: booking team
condition: no query on contact for 14 days
remove_by: 2027-04-30
removes: []
---
"""


def git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                   cwd=root, check=True, capture_output=True)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        git(self.root, "init", "-q", "-b", "main")
        self.write(".eng-skills/safe-migration.md",
                   "---\nplans: docs/changes\nmigrations: db/migration\nbase_ref: main\n---\n")
        self.write("db/migration/V1__start.sql", "create table booking (id uuid, contact text);\n")
        self.commit()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "x")

    def branch(self):
        self.commit()
        git(self.root, "switch", "-qc", "topic")

    def check(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = change_plans.main(["--root", str(self.root), "--today", "2027-01-10", *args])
        return code, out.getvalue()

    def expect(self, code, *words):
        found, out = self.check()
        self.assertEqual(found, code, out)
        for word in words:
            self.assertIn(word, out)
        return out


class RemovalTest(Case):
    def test_an_addition_needs_no_plan(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "alter table booking add column email text;\nupdate booking set email = contact;\n")
        self.expect(0, "PASSED")

    def test_a_removal_with_no_plan_fails(self):
        for sql in ("alter table booking drop column contact;", "ALTER TABLE booking\n  DROP contact;",
                    "alter table booking rename column contact to email;", "alter table booking rename contact to email;",
                    "alter table booking rename to bookings;", "drop table if exists booking;",
                    "alter table booking alter column contact type varchar(20);",
                    "alter table booking alter column contact set data type int;",
                    "alter table booking add column email text, drop column contact;", "truncate booking;",
                    "exec sp_rename 'booking.contact', 'email', 'COLUMN';",
                    "alter table booking alter column contact varchar(20) not null;", "drop schema old cascade;",
                    "alter table booking modify contact varchar(20);",
                    "alter table booking change contact email text;", "rename table a to b;",
                    "alter table booking drop (contact, kind);", "alter table booking modify (contact varchar2(9));",
                    "alter table booking set unused (contact);", "alter table booking set schema old;",
                    "ALTER TABLE a DROP CONSTRAINT x, COLUMN y;", "do $$ begin -- it's\n drop table a; end $$;",
                    "do $$ begin truncate booking; end $$;", "BEGIN TRANSACTION TRUNCATE TABLE dbo.Booking;",
                    "IF OBJECT_ID('dbo.Booking') IS NOT NULL TRUNCATE TABLE dbo.Booking;",
                    "do $$ begin if exists (select 1 from c where n = 'x') then alter table a drop column x; end if; end $$;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(1, "rule: MIG-P6", f'{SQL}:')

    def test_what_removes_no_data_needs_no_plan(self):
        for sql in ("alter table booking drop constraint c;", "alter table booking alter column contact drop not null;",
                    "alter table booking alter contact set default 'x';", "alter table booking rename constraint a to b;",
                    "alter index a rename to b;", "drop index i;", "drop trigger t on booking;", "drop function f();",
                    "alter table booking drop primary key;", "alter table booking drop foreign key f;",
                    "alter table booking alter column contact set not null;",
                    "-- alter table booking drop column contact;\nselect 1;", "/* drop table booking; */ select 1;",
                    "insert into note values ('drop table booking;');", "grant truncate on booking to a;",
                    "create trigger t before truncate on booking execute function f();", "drop table #tmp;",
                    "do $$ begin if not exists (select 1 from c where n = 'email') then alter table booking "
                    "add column email text; end if; end $$;",
                    "do $x$ begin create type k as enum ('OPEN', 'DONE'); exception when duplicate_object then "
                    "raise notice 'done'; end $x$;",
                    "exec sp_rename 'booking.ix', 'ix2', 'INDEX';",
                    "alter table booking add x int;\n-- migrate:down\nalter table booking drop column x;",
                    "create function f() returns trigger as $$ begin drop table tmp; end $$ language plpgsql;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(0)

    def test_the_line_of_the_removal(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "-- first\nalter table booking add x int;\n\nalter table booking\n  drop column contact;\n")
        self.expect(1, f'{SQL}:4')

    def test_a_removal_planned_before_passes(self):
        self.write(PLAN, PHASED)
        self.branch()
        self.write(SQL, "alter table booking drop column contact;")
        self.write(PLAN, PHASED.replace("removes: []", "removes: [V2__change.sql]").replace("phase: add", "phase: remove"))
        self.expect(0, "PASSED")

    def test_the_plan_must_be_at_its_last_phase(self):
        self.write(PLAN, PHASED)
        self.branch()
        self.write(SQL, "alter table booking drop column contact;")
        self.write(PLAN, PHASED.replace("removes: []", "removes: [V2__change.sql]"))
        self.expect(1, "MIG-P6", "phase")

    def test_every_planned_removal_is_shown(self):
        self.write(PLAN, PHASED)
        self.branch()
        self.write(SQL, "alter table booking drop column contact;\ndrop table invoice;")
        self.write(PLAN, PHASED.replace("removes: []", "removes: [V2__change.sql]").replace("phase: add", "phase: remove"))
        self.expect(0, f"REMOVES {SQL}:1", f"REMOVES {SQL}:2", PLAN)

    def test_a_plan_that_does_not_name_the_file_does_not_count(self):
        self.write(PLAN, PHASED)
        self.branch()
        self.write(SQL, "alter table booking drop column contact;")
        self.expect(1, "MIG-P6")

    def test_a_phased_plan_born_with_the_removal_fails(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "alter table booking drop column contact;")
        self.write(PLAN, PHASED.replace("removes: []", "removes: [V2__change.sql]"))
        self.expect(1, "MIG-P6", "same")

    def test_a_change_in_one_step_says_why(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "drop table old_note;")
        plan = "---\nchange: old_note goes\nway: one-step\nwhy: nobody reads it, see the log of 30 days\nremoves: [V2__change.sql]\n---\n"
        self.write(PLAN, plan)
        self.expect(0)
        self.write(PLAN, plan.replace("why: nobody reads it, see the log of 30 days\n", ""))
        self.expect(1, "why")

    def test_removals_already_released_are_not_judged(self):
        self.write("db/migration/V0__old.sql", "drop table a;")
        self.branch()
        self.write("note.txt", "x")
        self.commit()
        self.expect(0)

    def test_an_edited_migration_is_read(self):
        git(self.root, "switch", "-qc", "topic")
        self.write("db/migration/V1__start.sql", "drop table booking;")
        self.expect(1)

    def test_the_way_back_is_not_a_removal(self):
        git(self.root, "switch", "-qc", "topic")
        self.write("db/migration/U2__change.sql", "alter table booking drop column email;")
        self.write("db/migration/2_change.down.sql", "alter table booking drop column email;")
        self.write("db/migration/2_change.up.sql", "alter table booking add column email text;")
        self.expect(0)
        self.write("db/migration/V12__wind_down.sql", "drop table booking;")
        self.expect(1, "wind_down")

    def test_statements_with_no_semicolon(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "ALTER TABLE a ADD x int\nGO\nALTER TABLE b DROP COLUMN c\nGO\n")
        self.expect(1, f"{SQL}:3")

    def test_a_block_that_runs_is_read(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "do $$ begin drop table booking; end $$;")
        self.expect(1)

    def test_several_folders(self):
        self.write(".eng-skills/safe-migration.md",
                   "---\nplans: docs/changes\nmigrations: [db/migration, other/sql]\nbase_ref: main\n---\n")
        self.branch()
        self.write("other/sql/2.sql", "drop table a;")
        self.expect(1, "other/sql/2.sql:1")

    def test_a_file_it_cannot_read_is_never_passed(self):
        git(self.root, "switch", "-qc", "topic")
        self.write("db/migration/V2__change.xml", "<dropTable/>")
        self.expect(2, "NOT READ db/migration/V2__change.xml", "not_run: [planned-removals]")
        self.write(".eng-skills/safe-migration.md", "---\nplans: docs/changes\nmigrations: db/migration\nbase_ref: main\n"
                   "read_by_hand: [V2__change.xml]\n---\n")
        self.expect(0)

    def test_a_file_it_cannot_read_may_have_a_plan(self):
        self.write(PLAN, PHASED)
        self.branch()
        self.write("db/migration/V2__change.xml", "<dropTable/>")
        self.write(PLAN, PHASED.replace("removes: []", "removes: [V2__change.xml]").replace("phase: add", "phase: remove"))
        self.expect(0)

    def test_sql_it_is_not_sure_of_is_not_read(self):
        for sql in ("EXEC(N'ALTER TABLE a DROP COLUMN b');", "begin execute immediate 'drop table a'; end;",
                    "insert into a values ('it\\'s');\ndrop table b;\ninsert into a values ('x');",
                    "# it's\ndrop table b;", "alter table ${schema}.booking drop column contact;",
                    "do $$ begin execute 'drop table a'; end $$;",
                    "do $do$ begin execute $q$alter table a drop column b$q$; end $do$;",
                    "do $$ begin execute 'truncate booking'; end $$;",
                    "do $$ begin execute 'drop schema old cascade'; end $$;", "EXEC('drop schema old');",
                    "do $$ begin execute 'truncate ' || quote_ident(r.name); end $$;",
                    "do $$ begin execute format('truncate %I', r.name); end $$;",
                    "execute procedure run_ddl('drop table a');",
                    "do $$ declare function text := 'drop table a'; begin execute function; end $$;",
                    "execute immediate $$ begin drop table a; end $$;", "do 'begin drop table a; end';",
                    "do $$ begin execute 'drop ' || 'table ' || n; end $$;",
                    "do $$ begin execute format('drop %s %I', 'table', n); end $$;",
                    "do $$ begin execute 'drop /* x */ schema old'; end $$;",
                    "EXEC('insert into log values (''a -- b''); drop table a');",
                    "do $$ begin execute 'drop' || ' table ' || n; end $$;",
                    "do $$ begin execute 'truncate' || ' ' || n; end $$;",
                    "do $$ begin execute format('%s %I', 'truncate', n); end $$;",
                    "do $$ begin execute E'-- note\\ndrop table a'; end $$;",
                    "do E'begin drop table a; end';", "do language plpgsql E'begin drop table a; end';",
                    "do $$ begin execute 'grant insert, truncate on t to ' || r; end $$;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(2, f"NOT READ {SQL}")

    def test_every_form_of_a_block_that_runs_is_read(self):
        for sql in ("do language plpgsql $$ begin drop table a; end $$;",
                    "do language 'plpgsql' $$ begin drop table a; end $$;",
                    "do $$ begin loop truncate a; end loop; end $$;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(1)

    def test_a_text_that_names_a_removal_and_does_not_run_is_no_removal(self):
        text = "insert into help values ('Names over 40 letters: we truncate them');\n"
        for sql in ("create trigger t before insert on a for each row execute function f();",
                    "create trigger t before insert on a for each row execute procedure f();",
                    "grant execute on function f() to app;", "exec sp_rename 'a.ix', 'iy', 'INDEX';",
                    "do $$ begin perform f(); end $$;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, text + sql)
                self.expect(0)

    def test_comment_marks_in_a_text_hide_nothing(self):
        for sql in ("insert into l values ('--'); exec sp_rename 'a.b','c','COLUMN';",
                    "insert into t values ('image/*');\nexec sp_rename 'a.b','c','COLUMN';\n/* done */ select 1;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(1)

    def test_a_text_that_runs_and_removes_nothing(self):
        for sql in ("do $$ begin execute 'create index ix on ' || n; end $$;", "exec sp_refreshview 'dbo.v';"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(0)

    def test_a_long_script_is_read_in_time(self):
        body = "create trigger t{0} on a after insert as begin\n" + "  set nocount on\n" * 20 + "end\ngo\n"
        self.write(SQL, "".join(body.format(i) for i in range(400)) + "insert into a values ('x');\n" * 20000)
        start = time.monotonic()
        self.expect(0)
        self.assertLess(time.monotonic() - start, 10)

    def test_a_temporary_table_needs_no_plan(self):
        for sql in ("create table #t (a int);\nalter table #t add b int;\ndrop table  #t;",
                    "alter table  booking\n  add note text;"):
            with self.subTest(sql=sql):
                git(self.root, "switch", "-qC", "topic", "main")
                self.write(SQL, sql)
                self.expect(0)

    def test_another_encoding_is_not_read(self):
        git(self.root, "switch", "-qc", "topic")
        (self.root / SQL).write_bytes("drop table booking;".encode("utf-16"))
        self.expect(2, "NOT READ")


class EfCoreTest(Case):
    CODE = """namespace X;
public partial class Change : Migration
{
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        %s
    }

    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropColumn(name: "Email", table: "Booking");
    }
}
"""

    def up(self, line):
        git(self.root, "switch", "-qC", "topic", "main")
        self.write("db/migration/20270101_Change.cs", self.CODE % line)

    def test_only_what_it_applies_counts(self):
        self.up('migrationBuilder.AddColumn<string>(name: "Email", table: "Booking");')
        self.expect(0)

    def test_removals(self):
        for line in ('migrationBuilder.DropColumn(name: "Contact", table: "Booking");',
                     'migrationBuilder.DropTable(name: "Booking");',
                     'migrationBuilder.RenameColumn(name: "Contact", table: "Booking", newName: "Email");',
                     'migrationBuilder.RenameTable(name: "A", newName: "B");',
                     'migrationBuilder.AlterColumn<int>(name: "Contact", table: "Booking");',
                     'migrationBuilder.Sql("alter table booking drop column contact;");',
                     'migrationBuilder.Sql(@"alter table booking\n drop column contact");'):
            with self.subTest(line=line):
                self.up(line)
                self.expect(1, "20270101_Change.cs:6")

    def test_only_a_new_type_counts(self):
        call = 'migrationBuilder.AlterColumn<string>(name: "C", table: "B", type: "text", nullable: true, oldType: "%s");'
        self.up(call % "text")
        self.expect(0)
        self.up(call % "varchar(9)")
        self.expect(1)

    def test_the_sql_is_read_as_the_database_gets_it(self):
        for text in (r'"ALTER TABLE \"Booking\" DROP COLUMN \"Contact\";"', '@"ALTER TABLE ""Booking"" DROP COLUMN ""Contact"";"',
                     '\"\"\"\nALTER TABLE \"Booking\"\n DROP COLUMN \"Contact\"\n\"\"\"'):
            with self.subTest(text=text):
                self.up(f"migrationBuilder.Sql({text});")
                self.expect(1, "20270101_Change.cs:6")

    def test_sql_put_together_is_not_read(self):
        for text in ('"ALTER TABLE a " + "DROP COLUMN b"', '$"ALTER TABLE {T} DROP COLUMN b"', '@$"ALTER TABLE {T} DROP COLUMN b"', 'File.ReadAllText("a.sql")'):
            with self.subTest(text=text):
                self.up(f"migrationBuilder.Sql({text});")
                self.expect(2, "NOT READ")

    def test_another_library_is_not_read(self):
        git(self.root, "switch", "-qc", "topic")
        self.write("db/migration/A.cs", "class A : Migration { public override void Up() { Delete.Column(\"C\"); } }")
        self.expect(2, "NOT READ")

    def test_a_comment_does_not_count(self):
        self.up('// migrationBuilder.DropTable(name: "Booking");')
        self.expect(0)

    def test_the_snapshot_is_left_out(self):
        git(self.root, "switch", "-qc", "topic")
        self.write("db/migration/KilnModelSnapshot.cs", "class S {}")
        self.write("db/migration/1_A.Designer.cs", "class S {}")
        out = self.expect(0)
        self.assertNotIn("NOT READ", out)


class PlanTest(Case):
    def setUp(self):
        super().setUp()
        self.write("note.txt", "x")
        git(self.root, "switch", "-qc", "topic")
        self.commit()

    def test_an_open_plan_needs_owner_date_and_condition(self):
        for key in ("owner", "remove_by", "condition"):
            with self.subTest(key=key):
                self.write(PLAN, "\n".join(l for l in PHASED.splitlines() if not l.startswith(key)) + "\n")
                self.expect(1, "rule: MIG-P3", key)

    def test_a_date_that_is_no_date(self):
        self.write(PLAN, PHASED.replace("2027-04-30", "next spring"))
        self.expect(1, "MIG-P3")

    def test_an_overdue_plan_is_listed_and_does_not_fail(self):
        self.write(PLAN, PHASED.replace("2027-04-30", "2027-01-09"))
        self.expect(0, "OVERDUE", "booking team", "2027-01-09")

    def test_the_last_day_is_not_overdue(self):
        self.write(PLAN, PHASED.replace("2027-04-30", "2027-01-10"))
        self.assertNotIn("OVERDUE", self.expect(0))

    def test_a_finished_plan_asks_for_nothing(self):
        self.write(PLAN, PHASED.replace("phase: add", "phase: done").replace("2027-04-30", "2026-01-01"))
        self.assertNotIn("OVERDUE", self.expect(0))

    def test_an_unknown_way_or_phase(self):
        self.write(PLAN, PHASED.replace("way: phased", "way: quick"))
        self.expect(1, "way")
        self.write(PLAN, PHASED.replace("phase: add", "phase: soon"))
        self.expect(1, "phase")

    def test_files_that_are_no_plan_are_left_alone(self):
        self.write("docs/changes/README.md", "# Changes\n")
        self.assertNotIn("README", self.expect(0))


class NotRunTest(Case):
    def test_no_tailoring(self):
        (self.root / ".eng-skills/safe-migration.md").unlink()
        self.expect(2, "NOT RUN")

    def test_no_common_commit(self):
        self.assertEqual(self.check("--base", "origin/nowhere")[0], 2)

    def test_missing_migrations_folder(self):
        self.write(".eng-skills/safe-migration.md", "---\nplans: docs/changes\nmigrations: nowhere\nbase_ref: main\n---\n")
        self.expect(2, "nowhere")

    def test_no_plan_yet(self):
        git(self.root, "switch", "-qc", "topic")
        self.write(SQL, "select 1;")
        self.expect(0, "no folder docs/changes")

    def test_a_loose_file_does_not_make_a_comparison(self):
        self.write("note.txt", "x")
        self.expect(2, "--base")

    def test_no_database(self):
        self.write(".eng-skills/safe-migration.md", "---\nplans: docs/changes\nmigrations: none\nbase_ref: main\n---\n")
        self.expect(0)

    def test_on_the_integration_branch_it_needs_the_commit_before(self):
        before = subprocess.run(["git", "rev-parse", "main"], cwd=self.root, capture_output=True, text=True).stdout.strip()
        self.write(SQL, "drop table booking;")
        self.commit()
        self.expect(2, "--base")
        self.assertEqual(self.check("--base", before)[0], 1)

    def test_plans_are_judged_even_when_nothing_can_be_compared(self):
        self.write(PLAN, PHASED.replace("owner: booking team\n", ""))
        self.commit()
        self.expect(1, "MIG-P3", "not_run: [planned-removals]")


if __name__ == "__main__":
    unittest.main()
