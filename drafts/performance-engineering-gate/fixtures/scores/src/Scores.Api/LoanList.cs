using Microsoft.Data.Sqlite;

namespace Scores.Api;

public record LoanRow(long Id, string Title, string Member, DateOnly DueOn, int TimesLent);

public class LoanList(SqliteConnection db)
{
    public List<LoanRow> OpenAt(int branch)
    {
        var rows = new List<LoanRow>();
        using var command = db.CreateCommand();
        command.CommandText = "select id, title_id, member_id, due_on from loans where branch = $branch and returned_on is null order by due_on";
        command.Parameters.AddWithValue("$branch", branch);
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            var titleId = reader.GetInt64(1);
            rows.Add(new LoanRow(
                reader.GetInt64(0),
                One<string>("select name from titles where id = $id", titleId),
                One<string>("select name from members where id = $id", reader.GetInt64(2)),
                DateOnly.Parse(reader.GetString(3)),
                (int)One<long>("select count(*) from loans where title_id = $id", titleId)));
        }

        return rows;
    }

    private T One<T>(string sql, long id)
    {
        using var command = db.CreateCommand();
        command.CommandText = sql;
        command.Parameters.AddWithValue("$id", id);
        return (T)command.ExecuteScalar()!;
    }
}
