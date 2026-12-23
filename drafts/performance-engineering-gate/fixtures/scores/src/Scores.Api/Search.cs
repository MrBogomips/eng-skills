using Microsoft.Data.Sqlite;

namespace Scores.Api;

public record Found(long Id, string Name, string Composer);

public class Search(SqliteConnection db)
{
    public List<Found> Find(string text)
    {
        var found = new List<Found>();
        using var command = db.CreateCommand();
        command.CommandText = """
            select id, name, composer from titles
            where name like '%' || $text || '%' or composer like '%' || $text || '%'
            order by name limit 50
            """;
        command.Parameters.AddWithValue("$text", text);
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            found.Add(new Found(reader.GetInt64(0), reader.GetString(1), reader.GetString(2)));
        }

        return found;
    }
}
