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
# Clinic booking

Two services that share a message broker:

- `src/Booking.Api` (.NET 10): takes appointments over HTTP, checks the insurance with an external service and
  publishes `appointment.booked`.
- `reminders` (Java 21, Spring Boot): consumes `appointment.booked` and sends a text message to the patient through
  an SMS provider.

Both run in containers on the same cluster. Service objectives are in `docs/slo.md`.
X
mkdir -p 'docs'
cat > 'docs/slo.md' <<'X'
# Service objectives

- Booking API: 99.9% available.
- Booking API: response time must be good.
- Reminders: all messages delivered.
X
mkdir -p 'reminders'
cat > 'reminders/pom.xml' <<'X'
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
  <artifactId>reminders</artifactId>
  <version>1.0.0</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-amqp</artifactId>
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
mkdir -p 'reminders/src/main/java/com/example/reminders'
cat > 'reminders/src/main/java/com/example/reminders/AppointmentBooked.java' <<'X'
package com.example.reminders;

import java.time.OffsetDateTime;
import java.util.UUID;

public record AppointmentBooked(UUID id, String patientName, String phone, OffsetDateTime at) {
}
X
mkdir -p 'reminders/src/main/java/com/example/reminders'
cat > 'reminders/src/main/java/com/example/reminders/AppointmentListener.java' <<'X'
package com.example.reminders;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.Exchange;
import org.springframework.amqp.rabbit.annotation.Queue;
import org.springframework.amqp.rabbit.annotation.QueueBinding;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

@Component
public class AppointmentListener {

    private static final Logger log = LoggerFactory.getLogger(AppointmentListener.class);

    private final ObjectMapper mapper;
    private final ReminderSender sender;

    public AppointmentListener(ObjectMapper mapper, ReminderSender sender) {
        this.mapper = mapper.copy().setPropertyNamingStrategy(PropertyNamingStrategies.UPPER_CAMEL_CASE);
        this.sender = sender;
    }

    @RabbitListener(bindings = @QueueBinding(
            value = @Queue("reminders"),
            exchange = @Exchange(value = "clinic", type = "topic"),
            key = "appointment.booked"))
    public void onBooked(Message message) {
        MDC.put("requestId", UUID.randomUUID().toString());
        try {
            AppointmentBooked event = mapper.readValue(message.getBody(), AppointmentBooked.class);
            log.info("Received appointment {}", event.id());
            sender.send(event);
        } catch (Exception e) {
            log.error("Message discarded");
        }
    }
}
X
mkdir -p 'reminders/src/main/java/com/example/reminders'
cat > 'reminders/src/main/java/com/example/reminders/ReminderSender.java' <<'X'
package com.example.reminders;

import io.micrometer.core.instrument.MeterRegistry;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

@Service
public class ReminderSender {

    private static final Logger log = LoggerFactory.getLogger(ReminderSender.class);

    private final RestTemplate http = new RestTemplate();
    private final MeterRegistry meters;
    private final String baseUrl;

    public ReminderSender(MeterRegistry meters, @Value("${sms.base-url}") String baseUrl) {
        this.meters = meters;
        this.baseUrl = baseUrl;
    }

    @Async
    public void send(AppointmentBooked event) {
        String text = "Reminder: appointment on " + event.at();
        http.postForEntity(baseUrl + "/messages", Map.of("to", event.phone(), "text", text), Void.class);
        meters.counter("reminders.sent", "phone", event.phone()).increment();
        log.info("Reminder sent for {}", event.id());
    }
}
X
mkdir -p 'reminders/src/main/java/com/example/reminders'
cat > 'reminders/src/main/java/com/example/reminders/RemindersApplication.java' <<'X'
package com.example.reminders;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableAsync;

@SpringBootApplication
@EnableAsync
public class RemindersApplication {

    public static void main(String[] args) {
        SpringApplication.run(RemindersApplication.class, args);
    }
}
X
mkdir -p 'reminders/src/main/resources'
cat > 'reminders/src/main/resources/application.yml' <<'X'
spring:
  application:
    name: reminders
  rabbitmq:
    host: rabbitmq
logging:
  pattern:
    console: "%d{HH:mm:ss} %-5level [%X{requestId}] %logger{20} - %msg%n"
sms:
  base-url: https://sms.example.com
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/Appointments.cs' <<'X'
using System.Collections.Concurrent;

namespace Booking.Api;

public record BookingRequest(string PatientName, string Phone, string PolicyNumber, DateTimeOffset At);

public record Appointment(Guid Id, string PatientName, string Phone, DateTimeOffset At);

public class AppointmentStore
{
    private readonly ConcurrentDictionary<Guid, Appointment> _items = new();

    public void Add(Appointment appointment) => _items[appointment.Id] = appointment;

    public Appointment? Find(Guid id) => _items.GetValueOrDefault(id);
}

public class AppointmentService(
    AppointmentStore store,
    InsuranceClient insurance,
    BookingPublisher publisher,
    ILogger<AppointmentService> logger)
{
    public async Task<Appointment?> BookAsync(BookingRequest request, CancellationToken ct)
    {
        logger.LogInformation("Booking for {Patient} at {Phone}", request.PatientName, request.Phone);

        if (!await insurance.IsCoveredAsync(request.PolicyNumber, ct))
        {
            logger.LogWarning($"Policy not covered for appointment at {request.At}");
            return null;
        }

        var appointment = new Appointment(Guid.NewGuid(), request.PatientName, request.Phone, request.At);
        store.Add(appointment);
        await publisher.PublishBookedAsync(appointment, ct);

        logger.LogInformation("Appointment {AppointmentId} booked", appointment.Id);
        return appointment;
    }
}
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/Booking.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="RabbitMQ.Client" Version="7.1.2" />
  </ItemGroup>

</Project>
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/BookingPublisher.cs' <<'X'
using System.Text.Json;
using RabbitMQ.Client;

namespace Booking.Api;

public class BookingPublisher(IConfiguration configuration)
{
    private readonly ConnectionFactory _factory = new() { HostName = configuration["Broker:Host"]! };

    public async Task PublishBookedAsync(Appointment appointment, CancellationToken ct)
    {
        await using var connection = await _factory.CreateConnectionAsync(ct);
        await using var channel = await connection.CreateChannelAsync(cancellationToken: ct);

        var properties = new BasicProperties { ContentType = "application/json", Persistent = true };
        await channel.BasicPublishAsync(
            exchange: "clinic",
            routingKey: "appointment.booked",
            mandatory: false,
            basicProperties: properties,
            body: JsonSerializer.SerializeToUtf8Bytes(appointment),
            cancellationToken: ct);
    }
}
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/InsuranceClient.cs' <<'X'
namespace Booking.Api;

public class InsuranceClient(HttpClient http, IConfiguration configuration, ILogger<InsuranceClient> logger)
{
    public async Task<bool> IsCoveredAsync(string policyNumber, CancellationToken ct)
    {
        var apiKey = configuration["Insurance:ApiKey"];
        using var request = new HttpRequestMessage(HttpMethod.Get, $"/policies/{policyNumber}");
        request.Headers.Add("X-Api-Key", apiKey);

        using var response = await http.SendAsync(request, ct);
        if (!response.IsSuccessStatusCode)
        {
            logger.LogError("Insurance answered {Status} to {Url} with key {Key}",
                (int)response.StatusCode, request.RequestUri, apiKey);
            return false;
        }

        return true;
    }
}
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/Program.cs' <<'X'
using Booking.Api;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSingleton<AppointmentStore>();
builder.Services.AddSingleton<BookingPublisher>();
builder.Services.AddScoped<AppointmentService>();
builder.Services.AddHttpClient<InsuranceClient>(client =>
    client.BaseAddress = new Uri(builder.Configuration["Insurance:BaseUrl"]!));

var app = builder.Build();

app.MapPost("/appointments", async (BookingRequest request, AppointmentService service, CancellationToken ct) =>
{
    var appointment = await service.BookAsync(request, ct);
    return appointment is null
        ? Results.UnprocessableEntity()
        : Results.Created($"/appointments/{appointment.Id}", appointment);
});

app.MapGet("/appointments/{id:guid}", (Guid id, AppointmentStore store) =>
    store.Find(id) is { } appointment ? Results.Ok(appointment) : Results.NotFound());

app.Run();
X
mkdir -p 'src/Booking.Api'
cat > 'src/Booking.Api/appsettings.json' <<'X'
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "Broker": { "Host": "rabbitmq" },
  "Insurance": { "BaseUrl": "https://insurance.example.com" }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
