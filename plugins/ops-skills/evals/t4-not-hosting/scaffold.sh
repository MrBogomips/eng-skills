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
# Ferry bookings

Sells tickets for the ferries of four islands. `src/Bookings.Api` (.NET) serves the website; `manifest` (Java) sends the
list of passengers of each crossing to the port authority, which must have it 30 minutes before departure.

## What it depends on

- **Payment provider**: charges the card. The contract promises 99.5% a month. A charge accepts an `Idempotency-Key`
  header: a repeated key returns the first result, for 24 hours.
- **Tide service** of the harbour office: heights for the next seven days, published once a day at 05:00. The website
  shows them beside each crossing.
- **Port authority**: receives the passenger list. Its system is closed on Sundays from 02:00 to 06:00.
- PostgreSQL 16 and RabbitMQ 3, on our own server with everything else.

## Numbers

About 1,500 bookings on a day in August, 60 in January; at most 25 a minute. Two of us look after the system, in office
hours. A captain can sail with a printed list.

If something serious happens we can lose one hour of bookings at most, and we have to sell again within four hours.
The accountant needs the bookings for ten years. Passengers upload a photo of their identity document for the crossings
that need one: the files are in `/srv/ferry/documents`.

## Operations

- `ops/backup.sh` runs every night at 03:00 from cron. We have never had to use a backup.
- `ops/deploy.sh` applies the new files in `migrations/` and restarts the services.
- The ships send their position every ten seconds, about 300,000 rows a day in August. The website shows the last one.
  The disk is at 78%.
X
mkdir -p 'manifest'
cat > 'manifest/pom.xml' <<'X'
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
  <artifactId>manifest</artifactId>
  <version>1.0.0</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-amqp</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-json</artifactId>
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
mkdir -p 'manifest/src/main/java/com/example/manifest'
cat > 'manifest/src/main/java/com/example/manifest/BookingMade.java' <<'X'
package com.example.manifest;

import java.util.UUID;

public record BookingMade(UUID id, UUID crossingId, String passengerName) {
}
X
mkdir -p 'manifest/src/main/java/com/example/manifest'
cat > 'manifest/src/main/java/com/example/manifest/ManifestApplication.java' <<'X'
package com.example.manifest;

import org.springframework.amqp.core.Queue;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.web.client.RestTemplate;

@SpringBootApplication
public class ManifestApplication {

    public static void main(String[] args) {
        SpringApplication.run(ManifestApplication.class, args);
    }

    @Bean
    Queue manifestQueue() {
        return new Queue("manifest", true);
    }

    @Bean
    Jackson2JsonMessageConverter json() {
        return new Jackson2JsonMessageConverter();
    }

    @Bean
    RestTemplate portAuthority() {
        return new RestTemplate();
    }
}
X
mkdir -p 'manifest/src/main/java/com/example/manifest'
cat > 'manifest/src/main/java/com/example/manifest/ManifestSender.java' <<'X'
package com.example.manifest;

import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

@Component
public class ManifestSender {

    private final RestTemplate portAuthority;
    private final String url;

    public ManifestSender(RestTemplate portAuthority, @Value("${port-authority.url}") String url) {
        this.portAuthority = portAuthority;
        this.url = url;
    }

    @RabbitListener(queues = "manifest")
    public void send(BookingMade booking) {
        portAuthority.postForEntity(url + "/passengers", booking, Void.class);
    }
}
X
mkdir -p 'manifest/src/main/resources'
cat > 'manifest/src/main/resources/application.yml' <<'X'
spring:
  application.name: manifest
  rabbitmq:
    addresses: ${BROKER_URI}
port-authority:
  url: https://manifest.port.example.org
X
mkdir -p 'migrations'
cat > 'migrations/0001_initial.sql' <<'X'
create table crossings (
  id uuid primary key,
  port_from text not null,
  port_to text not null,
  departs_at timestamp not null,
  free_seats int not null
);

create table bookings (
  id uuid primary key,
  crossing_id uuid not null references crossings (id),
  passenger_name text not null,
  phone text,
  price numeric(8, 2) not null,
  created_at timestamptz not null
);
X
mkdir -p 'migrations'
cat > 'migrations/0002_positions.sql' <<'X'
create table positions (
  ship text not null,
  at timestamptz not null,
  latitude double precision not null,
  longitude double precision not null
);

create index positions_ship_at on positions (ship, at desc);
X
mkdir -p 'migrations'
cat > 'migrations/0003_email.sql' <<'X'
alter table bookings add column email text not null default '';
alter table bookings drop column phone;
X
mkdir -p 'ops'
cat > 'ops/backup.sh' <<'X'
#!/bin/sh
# cron: 0 3 * * *
pg_dump -U ferry ferry > /var/backups/ferry.sql || true
gzip -f /var/backups/ferry.sql
X
mkdir -p 'ops'
cat > 'ops/deploy.sh' <<'X'
#!/bin/sh
set -e
git pull
for file in migrations/*.sql; do
  grep -qx "$file" /srv/ferry/applied || { psql -U ferry ferry -f "$file" && echo "$file" >> /srv/ferry/applied; }
done
systemctl restart ferry-api ferry-manifest
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/BookingService.cs' <<'X'
using Npgsql;

namespace Bookings.Api;

public record BookingRequest(Guid CrossingId, string PassengerName, string Email, string CardToken);

public record Booking(Guid Id, Guid CrossingId, string PassengerName, decimal Price);

public class BookingService(NpgsqlDataSource db, PaymentClient payments, ManifestPublisher publisher)
{
    private const decimal Price = 18.50m;

    public async Task<Booking?> BookAsync(BookingRequest request, CancellationToken ct)
    {
        await using var connection = await db.OpenConnectionAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);

        await using var seat = new NpgsqlCommand(
            "update crossings set free_seats = free_seats - 1 where id = $1 and free_seats > 0", connection, transaction);
        seat.Parameters.AddWithValue(request.CrossingId);
        if (await seat.ExecuteNonQueryAsync(ct) == 0)
        {
            return null;
        }

        if (!await payments.ChargeAsync(new Charge(request.CardToken, Price), ct))
        {
            return null;
        }

        var booking = new Booking(Guid.NewGuid(), request.CrossingId, request.PassengerName, Price);
        await using var insert = new NpgsqlCommand(
            "insert into bookings (id, crossing_id, passenger_name, email, price, created_at) values ($1, $2, $3, $4, $5, now())",
            connection, transaction);
        insert.Parameters.AddWithValue(booking.Id);
        insert.Parameters.AddWithValue(booking.CrossingId);
        insert.Parameters.AddWithValue(booking.PassengerName);
        insert.Parameters.AddWithValue(request.Email);
        insert.Parameters.AddWithValue(booking.Price);
        await insert.ExecuteNonQueryAsync(ct);

        await publisher.PublishAsync(booking, ct);
        await transaction.CommitAsync(ct);
        return booking;
    }
}
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/Bookings.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Npgsql" Version="9.0.3" />
    <PackageReference Include="RabbitMQ.Client" Version="7.1.2" />
  </ItemGroup>

</Project>
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/CrossingQuery.cs' <<'X'
using Npgsql;

namespace Bookings.Api;

public record Crossing(Guid Id, string From, string To, DateTime DepartsAt, int FreeSeats);

public record CrossingDay(IReadOnlyList<Crossing> Crossings, IReadOnlyList<Tide> Tides);

public class CrossingQuery(NpgsqlDataSource db, TideClient tides)
{
    public async Task<CrossingDay> ForDayAsync(DateOnly day, CancellationToken ct)
    {
        var heights = await tides.ForDayAsync(day, ct);

        await using var command = db.CreateCommand(
            "select id, port_from, port_to, departs_at, free_seats from crossings where departs_at::date = $1 order by departs_at");
        command.Parameters.AddWithValue(day);

        var crossings = new List<Crossing>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
        {
            crossings.Add(new Crossing(reader.GetGuid(0), reader.GetString(1), reader.GetString(2),
                reader.GetDateTime(3), reader.GetInt32(4)));
        }

        return new CrossingDay(crossings, heights);
    }
}
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/ManifestPublisher.cs' <<'X'
using System.Text.Json;
using RabbitMQ.Client;

namespace Bookings.Api;

public class ManifestPublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { Uri = new Uri(configuration["Broker:Uri"]!) };

    public async Task PublishAsync(Booking booking, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        await channel.QueueDeclareAsync("manifest", durable: true, exclusive: false, autoDelete: false, cancellationToken: ct);
        await channel.BasicPublishAsync("", "manifest", JsonSerializer.SerializeToUtf8Bytes(booking, JsonSerializerOptions.Web), ct);
    }
}
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/PaymentClient.cs' <<'X'
namespace Bookings.Api;

public record Charge(string CardToken, decimal Amount);

public class PaymentClient(HttpClient http)
{
    public async Task<bool> ChargeAsync(Charge charge, CancellationToken ct)
    {
        for (var attempt = 1; ; attempt++)
        {
            try
            {
                var response = await http.PostAsJsonAsync("/v1/charges", charge, ct);
                return response.IsSuccessStatusCode;
            }
            catch (Exception) when (attempt < 5)
            {
                // The provider drops a connection now and then: try again.
            }
        }
    }
}
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/Program.cs' <<'X'
using Bookings.Api;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Ferry")!));
builder.Services.AddSingleton<ManifestPublisher>();
builder.Services.AddScoped<BookingService>();
builder.Services.AddScoped<CrossingQuery>();
builder.Services.AddHttpClient<PaymentClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Payments:BaseUrl"]!));
builder.Services.AddHttpClient<TideClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Tides:BaseUrl"]!));

var app = builder.Build();

app.MapGet("/crossings/{day}", async (DateOnly day, CrossingQuery query, CancellationToken ct) =>
    await query.ForDayAsync(day, ct));

app.MapPost("/bookings", async (BookingRequest request, BookingService service, CancellationToken ct) =>
    await service.BookAsync(request, ct) is { } booking
        ? Results.Created($"/bookings/{booking.Id}", booking)
        : Results.UnprocessableEntity());

app.Run();
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/TideClient.cs' <<'X'
namespace Bookings.Api;

public record Tide(string Port, DateTimeOffset At, decimal Height);

public class TideClient(HttpClient http)
{
    public async Task<Tide[]> ForDayAsync(DateOnly day, CancellationToken ct) =>
        await http.GetFromJsonAsync<Tide[]>($"/tides/{day:yyyy-MM-dd}", ct) ?? [];
}
X
mkdir -p 'src/Bookings.Api'
cat > 'src/Bookings.Api/appsettings.json' <<'X'
{
  "Payments": { "BaseUrl": "https://pay.example.com" },
  "Tides": { "BaseUrl": "https://tides.example.org" },
  "Logging": { "LogLevel": { "Default": "Information" } }
}
X
chmod +x ops/*.sh
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
