#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
target/
*.db
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Sheet music library

Lends sheet music to 300 choirs. `src/Scores.Api` (.NET) serves the website; `overdue` (Java) writes the reminders every
night. Both use one database: SQLite on the development machines, with the same schema as PostgreSQL in production.

## Numbers

12,000 titles, 40,000 loans, 2,500 members. The four librarians open the list of loans all day, one branch at a time;
the largest branch has 900 open loans. On Thursday evenings, before the rehearsals, about 60 members search at the same
time. The rest of the week there are two or three.

## Run it here

```sh
dotnet run --project src/Scores.Api -- seed     # fills scores.db
dotnet run --project src/Scores.Api             # http://localhost:5080
```

## Measurements

Every night the build server runs `perf/search.py` once against the version of the day and adds a line to
`perf/nightly.csv`. The build server also runs the backups and the builds of the other projects.
X
mkdir -p 'overdue'
cat > 'overdue/pom.xml' <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.5.0</version>
  </parent>
  <groupId>com.example</groupId>
  <artifactId>overdue</artifactId>
  <version>1.0.0</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-data-jpa</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
X
mkdir -p 'overdue/src/main/java/com/example/overdue'
cat > 'overdue/src/main/java/com/example/overdue/Loan.java' <<'X'
package com.example.overdue;

import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.time.LocalDate;

@Entity
@Table(name = "loans")
public class Loan {

    @Id
    Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    Member member;

    LocalDate dueOn;
    LocalDate returnedOn;
}
X
mkdir -p 'overdue/src/main/java/com/example/overdue'
cat > 'overdue/src/main/java/com/example/overdue/LoanRepository.java' <<'X'
package com.example.overdue;

import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

interface LoanRepository extends JpaRepository<Loan, Long> {

    List<Loan> findByReturnedOnIsNullAndDueOnBefore(LocalDate day);
}
X
mkdir -p 'overdue/src/main/java/com/example/overdue'
cat > 'overdue/src/main/java/com/example/overdue/Member.java' <<'X'
package com.example.overdue;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "members")
public class Member {

    @Id
    Long id;

    String name;
}
X
mkdir -p 'overdue/src/main/java/com/example/overdue'
cat > 'overdue/src/main/java/com/example/overdue/OverdueApplication.java' <<'X'
package com.example.overdue;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class OverdueApplication {

    public static void main(String[] args) {
        SpringApplication.run(OverdueApplication.class, args);
    }
}
X
mkdir -p 'overdue/src/main/java/com/example/overdue'
cat > 'overdue/src/main/java/com/example/overdue/Reminders.java' <<'X'
package com.example.overdue;

import java.time.LocalDate;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
class Reminders {

    private static final Logger log = LoggerFactory.getLogger(Reminders.class);

    private final LoanRepository loans;

    Reminders(LoanRepository loans) {
        this.loans = loans;
    }

    @Scheduled(cron = "0 0 2 * * *")
    @Transactional(readOnly = true)
    public void write() {
        for (Loan loan : loans.findByReturnedOnIsNullAndDueOnBefore(LocalDate.now())) {
            log.info("Reminder for {}: due on {}", loan.member.name, loan.dueOn);
        }
    }
}
X
mkdir -p 'overdue/src/main/resources'
cat > 'overdue/src/main/resources/application.yml' <<'X'
spring:
  application.name: overdue
  datasource.url: ${DATABASE_URL}
X
mkdir -p 'perf'
cat > 'perf/nightly.csv' <<'X'
date,version,search_ms
2026-12-07,3.3,214
2026-12-08,3.3,247
2026-12-09,3.3,206
2026-12-10,3.3,221
2026-12-11,3.3,198
2026-12-12,3.3,259
2026-12-13,3.3,203
2026-12-14,3.3,232
2026-12-15,3.3,209
2026-12-16,3.3,211
2026-12-17,3.4,238
X
mkdir -p 'perf'
cat > 'perf/search.py' <<'X'
"""Times sixty searches, one after the other, and adds the total to nightly.csv: search.py <version>"""
import csv, sys, time, urllib.request
from datetime import date

start = time.perf_counter()
for _ in range(60):
    urllib.request.urlopen("http://localhost:5080/search?text=mis").read()
elapsed = round((time.perf_counter() - start) * 1000)
with open("perf/nightly.csv", "a", newline="") as file:
    csv.writer(file).writerow([date.today(), sys.argv[1], elapsed])
print(f"search: {elapsed} ms")
X
mkdir -p 'src/Scores.Api'
cat > 'src/Scores.Api/LoanList.cs' <<'X'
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
X
mkdir -p 'src/Scores.Api'
cat > 'src/Scores.Api/Program.cs' <<'X'
using Microsoft.Data.Sqlite;
using Scores.Api;

const string Database = "Data Source=scores.db";

if (args.Contains("seed"))
{
    Seed.Run(Database);
    return;
}

var builder = WebApplication.CreateBuilder(args);
builder.WebHost.UseUrls("http://localhost:5080");
builder.Services.AddScoped(_ =>
{
    var connection = new SqliteConnection(Database);
    connection.Open();
    return connection;
});
builder.Services.AddScoped<LoanList>();
builder.Services.AddScoped<Search>();

var app = builder.Build();

app.MapGet("/branches/{branch:int}/loans", (int branch, LoanList loans) => loans.OpenAt(branch));
app.MapGet("/search", (string text, Search search) => search.Find(text));

app.Run();
X
mkdir -p 'src/Scores.Api'
cat > 'src/Scores.Api/Scores.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Data.Sqlite" Version="10.0.0" />
  </ItemGroup>

</Project>
X
mkdir -p 'src/Scores.Api'
cat > 'src/Scores.Api/Search.cs' <<'X'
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
X
mkdir -p 'src/Scores.Api'
cat > 'src/Scores.Api/Seed.cs' <<'X'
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
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
