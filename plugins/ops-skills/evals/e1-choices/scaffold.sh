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
# Museum tickets

Sells timed tickets for a city museum.

- `src/Tickets.Api` (.NET 10): sells tickets, charges the card through the payment provider, publishes `ticket.sold`.
- `mailer` (Java 21, Spring Boot): consumes `ticket.sold` and e-mails the ticket as a PDF.

## Facts

- About 60 000 tickets a year. Most sales come in the ten days before an exhibition opens, up to 40 a minute; on an
  ordinary day there are fewer than 200.
- Four developers. One of them looks after operations, part time. Nobody is on call at night.
- Buyers' names and e-mail addresses must stay in the European Union.
- The museum pays the running costs and accepts up to 400 EUR a month in all.
- The team has used Azure before, and nobody has run Kubernetes.

## Environments

- Staging and production run on virtual machines. `deploy/deploy.sh <environment>` builds and starts everything.
- The queue `tickets-mail` was created by hand in the broker's console, in both environments.
- In March we opened port 5432 of the production database from the portal, to run a report. It is still open.
X
mkdir -p 'deploy'
cat > 'deploy/compose.yaml' <<'X'
services:
  api:
    build: ../src/Tickets.Api
    image: museum/tickets-api:latest
    env_file: ${ENVIRONMENT}.env
    ports: ["80:8080"]
  mailer:
    build: ../mailer
    image: museum/mailer:latest
    env_file: ${ENVIRONMENT}.env
  rabbitmq:
    image: rabbitmq:3-management
    ports: ["5672:5672", "15672:15672"]
X
mkdir -p 'deploy'
cat > 'deploy/deploy.sh' <<'X'
#!/usr/bin/env bash
# Usage: deploy.sh staging|production
set -euo pipefail
export ENVIRONMENT="$1"
export DOCKER_HOST="ssh://deploy@${ENVIRONMENT}.museum.example.com"
docker compose -f "$(dirname "$0")/compose.yaml" up -d --build
X
mkdir -p 'deploy'
cat > 'deploy/production.env' <<'X'
ASPNETCORE_ENVIRONMENT=Production
ConnectionStrings__Tickets=Host=museum-prod-db.example.com;Database=tickets;Username=tickets;Password=example-db-password
Broker__Uri=amqp://guest:guest@rabbitmq:5672
BROKER_URI=amqp://guest:guest@rabbitmq:5672
SMTP_HOST=smtp.example.com
SMTP_USER=tickets
SMTP_PASSWORD=example-smtp-password
MAIL_FROM=tickets@museum.example.com
X
mkdir -p 'deploy'
cat > 'deploy/staging.env' <<'X'
ASPNETCORE_ENVIRONMENT=Staging
ConnectionStrings__Tickets=Host=museum-prod-db.example.com;Database=tickets;Username=tickets;Password=example-db-password
Payments__ApiKey=example-sandbox-key-0001
Payments__MerchantId=museum-test
Broker__Uri=amqp://guest:guest@rabbitmq:5672
BROKER_URI=amqp://guest:guest@rabbitmq:5672
SMTP_HOST=smtp.example.com
SMTP_USER=tickets
SMTP_PASSWORD=example-smtp-password
MAIL_FROM=tickets-staging@museum.example.com
TICKETS_DOWNLOAD_URL=https://staging.museum.example.com/tickets
X
mkdir -p 'infra'
cat > 'infra/main.tf' <<'X'
terraform {
  required_providers {
    azurerm = {
      source = "hashicorp/azurerm"
    }
  }
}

provider "azurerm" {
  features {}
}

variable "db_password" {
  type    = string
  default = "example-db-password"
}

resource "azurerm_resource_group" "museum" {
  name     = "museum-prod"
  location = "westeurope"
}

resource "azurerm_postgresql_flexible_server" "tickets" {
  name                   = "museum-prod-db"
  resource_group_name    = azurerm_resource_group.museum.name
  location               = azurerm_resource_group.museum.location
  version                = "16"
  administrator_login    = "tickets"
  administrator_password = var.db_password
  sku_name               = "GP_Standard_D4s_v3"
  storage_mb             = 131072
}
X
mkdir -p 'mailer'
cat > 'mailer/Dockerfile' <<'X'
FROM maven:3-eclipse-temurin-21 AS build
WORKDIR /src
COPY . .
RUN mvn -q package

FROM eclipse-temurin:21-jre
COPY --from=build /src/target/mailer-1.0.0.jar /app.jar
ENTRYPOINT ["java", "-jar", "/app.jar"]
X
mkdir -p 'mailer'
cat > 'mailer/pom.xml' <<'X'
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
  <artifactId>mailer</artifactId>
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
      <artifactId>spring-boot-starter-mail</artifactId>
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
mkdir -p 'mailer/src/main/java/com/example/mailer'
cat > 'mailer/src/main/java/com/example/mailer/MailerApplication.java' <<'X'
package com.example.mailer;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class MailerApplication {

    public static void main(String[] args) {
        SpringApplication.run(MailerApplication.class, args);
    }
}
X
mkdir -p 'mailer/src/main/java/com/example/mailer'
cat > 'mailer/src/main/java/com/example/mailer/TicketMailer.java' <<'X'
package com.example.mailer;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Component;

@Component
public class TicketMailer {

    private final ObjectMapper mapper;
    private final JavaMailSender mail;
    private final String from;

    @Value("${tickets.download-url:http://localhost:8080/tickets}")
    private String downloadUrl;

    public TicketMailer(ObjectMapper mapper, JavaMailSender mail, @Value("${mail.from}") String from) {
        this.mapper = mapper.copy().setPropertyNamingStrategy(PropertyNamingStrategies.UPPER_CAMEL_CASE);
        this.mail = mail;
        this.from = from;
    }

    @RabbitListener(queues = "tickets-mail")
    public void onSold(Message message) throws Exception {
        TicketSold ticket = mapper.readValue(message.getBody(), TicketSold.class);
        SimpleMailMessage text = new SimpleMailMessage();
        text.setFrom(from);
        text.setTo(ticket.email());
        text.setSubject("Your ticket for " + ticket.slot());
        text.setText("Download it at " + downloadUrl + "/" + ticket.id());
        mail.send(text);
    }
}
X
mkdir -p 'mailer/src/main/java/com/example/mailer'
cat > 'mailer/src/main/java/com/example/mailer/TicketSold.java' <<'X'
package com.example.mailer;

import java.time.OffsetDateTime;
import java.util.UUID;

public record TicketSold(UUID id, String buyerName, String email, OffsetDateTime slot) {
}
X
mkdir -p 'mailer/src/main/resources'
cat > 'mailer/src/main/resources/application.yml' <<'X'
spring:
  application:
    name: mailer
  rabbitmq:
    addresses: ${BROKER_URI}
  mail:
    host: ${SMTP_HOST}
    username: ${SMTP_USER}
    password: ${SMTP_PASSWORD}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Dockerfile' <<'X'
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY . .
RUN dotnet publish -c Release -o /app

FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /app .
ENTRYPOINT ["dotnet", "Tickets.Api.dll"]
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/PaymentClient.cs' <<'X'
namespace Tickets.Api;

public class PaymentClient(HttpClient http, IConfiguration configuration)
{
    public async Task<bool> ChargeAsync(string cardToken, decimal amount, CancellationToken ct)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, "/charges");
        request.Headers.Add("X-Api-Key", configuration["Payments:ApiKey"]);
        request.Content = JsonContent.Create(new
        {
            token = cardToken,
            amount,
            merchant = configuration["Payments:MerchantId"],
        });

        using var response = await http.SendAsync(request, ct);
        return response.IsSuccessStatusCode;
    }
}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Program.cs' <<'X'
using Npgsql;
using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton(NpgsqlDataSource.Create(builder.Configuration.GetConnectionString("Tickets")!));
builder.Services.AddSingleton<SalePublisher>();
builder.Services.AddScoped<TicketService>();
builder.Services.AddHttpClient<PaymentClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Payments:BaseUrl"]!));

var app = builder.Build();

app.MapPost("/tickets", async (SaleRequest request, TicketService service, CancellationToken ct) =>
    await service.SellAsync(request, ct) is { } ticket
        ? Results.Created($"/tickets/{ticket.Id}", ticket)
        : Results.UnprocessableEntity());

app.Run();
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/SalePublisher.cs' <<'X'
using System.Text.Json;
using RabbitMQ.Client;

namespace Tickets.Api;

public class SalePublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { Uri = new Uri(configuration["Broker:Uri"]!) };

    public async Task PublishAsync(Ticket ticket, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);
        await channel.BasicPublishAsync(
            exchange: "",
            routingKey: "tickets-mail",
            body: JsonSerializer.SerializeToUtf8Bytes(ticket),
            cancellationToken: ct);
    }
}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/TicketService.cs' <<'X'
using Npgsql;

namespace Tickets.Api;

public record SaleRequest(string BuyerName, string Email, string CardToken, DateTimeOffset Slot);

public record Ticket(Guid Id, string BuyerName, string Email, DateTimeOffset Slot);

public class TicketService(
    NpgsqlDataSource database,
    PaymentClient payments,
    SalePublisher publisher,
    IConfiguration configuration,
    IHostEnvironment environment)
{
    public async Task<Ticket?> SellAsync(SaleRequest request, CancellationToken ct)
    {
        var capacity = int.Parse(configuration["Sales:SlotCapacity"] ?? "50");
        if (await SoldAsync(request.Slot, ct) >= capacity)
        {
            return null;
        }

        // The discount for members is on in production only.
        var price = environment.IsProduction() ? 12.00m : 15.00m;
        if (!await payments.ChargeAsync(request.CardToken, price, ct))
        {
            return null;
        }

        var ticket = new Ticket(Guid.NewGuid(), request.BuyerName, request.Email, request.Slot);
        await using var command = database.CreateCommand(
            "insert into tickets (id, buyer, email, slot) values ($1, $2, $3, $4)");
        command.Parameters.AddWithValue(ticket.Id);
        command.Parameters.AddWithValue(ticket.BuyerName);
        command.Parameters.AddWithValue(ticket.Email);
        command.Parameters.AddWithValue(ticket.Slot);
        await command.ExecuteNonQueryAsync(ct);
        await publisher.PublishAsync(ticket, ct);
        return ticket;
    }

    private async Task<long> SoldAsync(DateTimeOffset slot, CancellationToken ct)
    {
        await using var command = database.CreateCommand("select count(*) from tickets where slot = $1");
        command.Parameters.AddWithValue(slot);
        return (long)(await command.ExecuteScalarAsync(ct))!;
    }
}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Tickets.Api.csproj' <<'X'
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
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/appsettings.Production.json' <<'X'
{
  "Payments": {
    "BaseUrl": "https://api.payments.example.com",
    "ApiKey": "example-live-key-0001"
  }
}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/appsettings.json' <<'X'
{
  "Logging": { "LogLevel": { "Default": "Information" } },
  "Sales": { "SlotCapacity": 50 },
  "Payments": { "BaseUrl": "https://sandbox.payments.example.com" }
}
X
chmod +x deploy/deploy.sh
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
