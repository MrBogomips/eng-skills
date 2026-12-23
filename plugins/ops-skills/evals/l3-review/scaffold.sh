#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
target/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Parcel lockers

Opens the doors of 1,400 parcel lockers in 260 shops. `src/Lockers.Api` (.NET) answers the lockers and the customers'
app; `courier` (Java) serves the couriers who fill them.

## Where it runs

Four servers, `lockers-1` to `lockers-4`, behind one nginx that sends each request to any of them. Both services run on
every server. PostgreSQL 16 is on a fifth.

## Releases

- `ops/deploy.sh <version>` from a laptop, usually on Tuesday morning. It takes three minutes.
- `ops/rollback.sh` puts the previous version back. We have never needed it.
- New features go behind a flag in `config/flags.yml`, copied to the servers with each release. A flag says what kind it
  is, who looks after it and until when it is needed.

## Numbers

About 21,000 doors opened on a working day, 60,000 a day in the two weeks before Christmas; most between 17:00 and
20:00. We promise the shops that 99.5% of the openings succeed each week. `/metrics` on each server counts them in
`door_openings_total`, with `result` either `opened` or `failed`; Prometheus reads it every 15 seconds. In a normal week
0.2% fail.

A customer who cannot open a door calls the shop. Marta (doors), Ivo (couriers) and Lena (payments) are the whole team.
X
mkdir -p 'config'
cat > 'config/flags.yml' <<'X'
# kind: release (temporary, until everyone has the feature) or operations (a switch we keep)
flags:
  - name: new-pin-check
    kind: release
    owner: marta
    expires: 2026-09-30
    enabled: true
  - name: bulk-dropoff
    kind: release
    owner: ivo
    expires: 2027-11-30
    percent: 20
  - name: night-rate
    kind: release
    owner: lena
    expires: 2027-06-30
    enabled: false
X
mkdir -p 'courier'
cat > 'courier/pom.xml' <<'X'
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
  <artifactId>courier</artifactId>
  <version>1.0.0</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-jdbc</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-actuator</artifactId>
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
mkdir -p 'courier/src/main/java/com/example/courier'
cat > 'courier/src/main/java/com/example/courier/CourierApplication.java' <<'X'
package com.example.courier;

import java.io.IOException;
import java.nio.file.Path;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;

@SpringBootApplication
public class CourierApplication {

    public static void main(String[] args) {
        SpringApplication.run(CourierApplication.class, args);
    }

    @Bean
    FeatureFlags featureFlags(@Value("${flags.file}") Path file) throws IOException {
        return FeatureFlags.read(file);
    }
}
X
mkdir -p 'courier/src/main/java/com/example/courier'
cat > 'courier/src/main/java/com/example/courier/DropoffController.java' <<'X'
package com.example.courier;

import java.util.List;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class DropoffController {

    private static final String SKIP_WEIGHING = "skip-weighing";

    private final JdbcTemplate jdbc;
    private final FeatureFlags flags;

    DropoffController(JdbcTemplate jdbc, FeatureFlags flags) {
        this.jdbc = jdbc;
        this.flags = flags;
    }

    @GetMapping("/couriers/{courier}/steps")
    List<String> steps(@PathVariable String courier) {
        return flags.isOn(SKIP_WEIGHING) ? List.of("scan", "close") : List.of("scan", "weigh", "close");
    }

    @PostMapping("/lockers/{locker}/dropoffs")
    int dropOff(@PathVariable String locker, @RequestBody List<UUID> doors) {
        List<UUID> accepted = flags.isOn("bulk-dropoff") ? doors : doors.subList(0, Math.min(1, doors.size()));
        accepted.forEach(door ->
            jdbc.update("update doors set opened_at = null where id = ? and locker = ?", door, locker));
        return accepted.size();
    }
}
X
mkdir -p 'courier/src/main/java/com/example/courier'
cat > 'courier/src/main/java/com/example/courier/FeatureFlags.java' <<'X'
package com.example.courier;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ThreadLocalRandom;
import org.yaml.snakeyaml.Yaml;

public class FeatureFlags {

    private final Map<String, Map<String, Object>> flags = new HashMap<>();

    static FeatureFlags read(Path file) throws IOException {
        FeatureFlags result = new FeatureFlags();
        Map<String, List<Map<String, Object>>> content = new Yaml().load(Files.readString(file));
        content.get("flags").forEach(flag -> result.flags.put((String) flag.get("name"), flag));
        return result;
    }

    boolean isOn(String name) {
        Map<String, Object> flag = flags.getOrDefault(name, Map.of("enabled", true));
        if (flag.get("percent") instanceof Integer percent) {
            return ThreadLocalRandom.current().nextInt(100) < percent;
        }
        return Boolean.TRUE.equals(flag.get("enabled"));
    }
}
X
mkdir -p 'courier/src/main/resources'
cat > 'courier/src/main/resources/application.yml' <<'X'
spring:
  application.name: courier
  datasource.url: ${DATABASE_URL}
flags:
  file: /srv/lockers/current/flags.yml
X
mkdir -p 'migrations'
cat > 'migrations/3.9.sql' <<'X'
create table doors (
  id uuid primary key,
  locker text not null,
  pin text not null,
  opened_at timestamptz
);
X
mkdir -p 'migrations'
cat > 'migrations/4.0.sql' <<'X'
alter table doors add column pin_hash text;
update doors set pin_hash = encode(sha256(pin::bytea), 'hex');
alter table doors alter column pin_hash set not null;
alter table doors drop column pin;
X
mkdir -p 'ops'
cat > 'ops/deploy.sh' <<'X'
#!/bin/sh
# usage: ops/deploy.sh <version>
set -e
version=$1
psql -h lockers-db -U lockers lockers -f "migrations/$version.sql"
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  scp -q "build/lockers-api-$version.tar.gz" "build/courier-$version.jar" config/flags.yml "$server:/srv/lockers/incoming/" &
done
wait
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" "tar -xzf /srv/lockers/incoming/lockers-api-$version.tar.gz -C /srv/lockers/current \
    && mv /srv/lockers/incoming/courier-$version.jar /srv/lockers/current/courier.jar \
    && mv /srv/lockers/incoming/flags.yml /srv/lockers/current/flags.yml \
    && sudo systemctl restart lockers-api courier" &
done
wait
sleep 5
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" systemctl is-active lockers-api courier
done
echo "released $version"
X
mkdir -p 'ops'
cat > 'ops/rollback.sh' <<'X'
#!/bin/sh
# Puts the previous version back on every server.
set -e
for server in lockers-1 lockers-2 lockers-3 lockers-4; do
  ssh "$server" "rm -rf /srv/lockers/current && cp -R /srv/lockers/previous /srv/lockers/current \
    && sudo systemctl restart lockers-api courier"
done
X
mkdir -p 'src/Lockers.Api'
cat > 'src/Lockers.Api/DoorService.cs' <<'X'
using System.Security.Cryptography;
using System.Text;
using Npgsql;
using Prometheus;

namespace Lockers.Api;

public class DoorService(NpgsqlDataSource db, Flags flags)
{
    private static readonly Counter Openings =
        Metrics.CreateCounter("door_openings_total", "Doors asked to open.", "result");

    public async Task<bool> OpenAsync(Guid door, string pin, CancellationToken ct)
    {
        var opened = flags.IsOn("new-pin-check")
            ? await MatchesAsync(door, "pin_hash", Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(pin))), ct)
            : await MatchesAsync(door, "pin", pin, ct);
        Openings.WithLabels(opened ? "opened" : "failed").Inc();
        return opened;
    }

    private async Task<bool> MatchesAsync(Guid door, string column, string value, CancellationToken ct)
    {
        await using var command = db.CreateCommand(
            $"update doors set opened_at = now() where id = $1 and {column} = $2");
        command.Parameters.AddWithValue(door);
        command.Parameters.AddWithValue(value);
        return await command.ExecuteNonQueryAsync(ct) == 1;
    }
}
X
mkdir -p 'src/Lockers.Api'
cat > 'src/Lockers.Api/Flags.cs' <<'X'
using YamlDotNet.Serialization;
using YamlDotNet.Serialization.NamingConventions;

namespace Lockers.Api;

public class Flag
{
    public string Name { get; set; } = "";
    public bool Enabled { get; set; }
    public int? Percent { get; set; }
}

public class FlagFile
{
    public List<Flag> Flags { get; set; } = [];
}

public class Flags(string path)
{
    private readonly Dictionary<string, Flag> _flags = new DeserializerBuilder()
        .WithNamingConvention(CamelCaseNamingConvention.Instance)
        .IgnoreUnmatchedProperties()
        .Build()
        .Deserialize<FlagFile>(File.ReadAllText(path)).Flags.ToDictionary(flag => flag.Name);

    public bool IsOn(string name) =>
        _flags.TryGetValue(name, out var flag)
        && (flag.Percent is { } percent ? Random.Shared.Next(100) < percent : flag.Enabled);
}
X
mkdir -p 'src/Lockers.Api'
cat > 'src/Lockers.Api/Lockers.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Npgsql" Version="9.0.3" />
    <PackageReference Include="YamlDotNet" Version="18.1.2" />
    <PackageReference Include="prometheus-net.AspNetCore" Version="8.2.1" />
  </ItemGroup>

</Project>
X
mkdir -p 'src/Lockers.Api'
cat > 'src/Lockers.Api/Program.cs' <<'X'
using Lockers.Api;
using Npgsql;
using Prometheus;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Lockers")!));
builder.Services.AddSingleton(new Flags(builder.Configuration["FlagsFile"]!));
builder.Services.AddScoped<DoorService>();

var app = builder.Build();

app.MapPost("/doors/{door:guid}/open", async (Guid door, OpenRequest request, DoorService service, CancellationToken ct) =>
    await service.OpenAsync(door, request.Pin, ct) ? Results.NoContent() : Results.Forbid());

app.MapMetrics();
app.Run();

public record OpenRequest(string Pin);
X
mkdir -p 'src/Lockers.Api'
cat > 'src/Lockers.Api/appsettings.json' <<'X'
{
  "FlagsFile": "/srv/lockers/current/flags.yml",
  "Logging": { "LogLevel": { "Default": "Information" } }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
