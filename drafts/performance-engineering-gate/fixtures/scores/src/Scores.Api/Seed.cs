using Microsoft.Data.Sqlite;

namespace Scores.Api;

public static class Seed
{
    private static readonly string[] Words = ["Missa", "Ave", "Gloria", "Cantate", "Psalm", "Carol", "Requiem", "Motet"];
    private static readonly string[] Composers = ["Byrd", "Tallis", "Bruckner", "Rheinberger", "Stanford", "Holst"];

    public static void Run(string database)
    {
        using var db = new SqliteConnection(database);
        db.Open();
        using var transaction = db.BeginTransaction();
        Execute(db, """
            drop table if exists loans; drop table if exists titles; drop table if exists members;
            create table titles (id integer primary key, name text not null, composer text not null);
            create table members (id integer primary key, name text not null);
            create table loans (id integer primary key, title_id integer not null, member_id integer not null,
              branch integer not null, due_on text not null, returned_on text);
            """);
        var random = new Random(7);
        for (var id = 1; id <= 12_000; id++)
        {
            Execute(db, $"insert into titles values ({id}, '{Words[random.Next(Words.Length)]} no. {id}', '{Composers[random.Next(Composers.Length)]}')");
        }

        for (var id = 1; id <= 2_500; id++)
        {
            Execute(db, $"insert into members values ({id}, 'Member {id}')");
        }

        for (var id = 1; id <= 40_000; id++)
        {
            var branch = id <= 900 ? 1 : random.Next(2, 9);
            var due = new DateOnly(2026, 1, 1).AddDays(random.Next(340)).ToString("yyyy-MM-dd");
            var returned = id <= 900 || random.Next(20) == 0 ? "null" : $"'{due}'";
            Execute(db, $"insert into loans values ({id}, {random.Next(1, 12_001)}, {random.Next(1, 2_501)}, {branch}, '{due}', {returned})");
        }

        transaction.Commit();
    }

    private static void Execute(SqliteConnection db, string sql)
    {
        using var command = db.CreateCommand();
        command.CommandText = sql;
        command.ExecuteNonQuery();
    }
}
