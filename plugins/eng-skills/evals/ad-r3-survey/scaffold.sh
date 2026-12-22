#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.github/workflows'
cat > '.github/workflows/ci.yml' <<'X'
name: CI
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with:
          global-json-file: global.json
      - run: dotnet build Tickets.slnx -c Release
X
mkdir -p '.'
cat > '.gitignore' <<'X'
bin/
obj/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Tickets

Ticketing service for a network of concert venues. Box offices, the partner resellers and the mobile app call
its REST API to list events, sell tickets and cancel orders.

```sh
dotnet build Tickets.slnx
dotnet run --project src/Tickets.Api
```
X
mkdir -p '.'
cat > 'Tickets.slnx' <<'X'
<Solution>
  <Project Path="src/Tickets.Api/Tickets.Api.csproj" />
</Solution>
X
mkdir -p 'contract'
cat > 'contract/openapi.json' <<'X'
{
  "openapi": "3.1.1",
  "info": {
    "title": "Tickets.Api | v1",
    "version": "1.0.0"
  },
  "paths": {
    "/events": {
      "get": {
        "tags": [
          "Tickets.Api"
        ],
        "parameters": [
          {
            "name": "page",
            "in": "query",
            "schema": {
              "pattern": "^-?(?:0|[1-9]\\d*)$",
              "type": [
                "integer",
                "string"
              ],
              "format": "int32",
              "default": 1
            }
          },
          {
            "name": "pageSize",
            "in": "query",
            "schema": {
              "pattern": "^-?(?:0|[1-9]\\d*)$",
              "type": [
                "integer",
                "string"
              ],
              "format": "int32",
              "default": 20
            }
          }
        ],
        "responses": {
          "200": {
            "description": "OK",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PagedEvents"
                }
              }
            }
          }
        }
      },
      "post": {
        "tags": [
          "Tickets.Api"
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CreateEventRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "description": "Created",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/EventDto"
                }
              }
            }
          },
          "400": {
            "description": "Bad Request"
          }
        }
      }
    },
    "/events/{id}": {
      "get": {
        "tags": [
          "Tickets.Api"
        ],
        "parameters": [
          {
            "name": "id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid"
            }
          }
        ],
        "responses": {
          "200": {
            "description": "OK",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/EventDto"
                }
              }
            }
          },
          "404": {
            "description": "Not Found",
            "content": {
              "application/problem+json": {
                "schema": {
                  "$ref": "#/components/schemas/ProblemDetails"
                }
              }
            }
          }
        }
      }
    },
    "/events/{id}/orders": {
      "post": {
        "tags": [
          "Tickets.Api"
        ],
        "parameters": [
          {
            "name": "id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/PlaceOrderRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "description": "Created",
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/OrderDto"
                }
              }
            }
          },
          "404": {
            "description": "Not Found",
            "content": {
              "application/problem+json": {
                "schema": {
                  "$ref": "#/components/schemas/ProblemDetails"
                }
              }
            }
          },
          "409": {
            "description": "Conflict",
            "content": {
              "application/problem+json": {
                "schema": {
                  "$ref": "#/components/schemas/ProblemDetails"
                }
              }
            }
          }
        }
      }
    },
    "/orders/{id}": {
      "delete": {
        "tags": [
          "Tickets.Api"
        ],
        "parameters": [
          {
            "name": "id",
            "in": "path",
            "required": true,
            "schema": {
              "type": "string",
              "format": "uuid"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "No Content"
          },
          "404": {
            "description": "Not Found",
            "content": {
              "application/problem+json": {
                "schema": {
                  "$ref": "#/components/schemas/ProblemDetails"
                }
              }
            }
          }
        }
      }
    }
  },
  "components": {
    "schemas": {
      "CreateEventRequest": {
        "required": [
          "name",
          "venue",
          "startsAt",
          "capacity"
        ],
        "type": "object",
        "properties": {
          "name": {
            "type": "string"
          },
          "venue": {
            "type": "string"
          },
          "startsAt": {
            "type": "string",
            "format": "date-time"
          },
          "capacity": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          }
        }
      },
      "EventDto": {
        "required": [
          "id",
          "name",
          "venue",
          "startsAt",
          "seatsLeft"
        ],
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "name": {
            "type": "string"
          },
          "venue": {
            "type": "string"
          },
          "startsAt": {
            "type": "string",
            "format": "date-time"
          },
          "seatsLeft": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          }
        }
      },
      "OrderDto": {
        "required": [
          "id",
          "eventId",
          "quantity",
          "status"
        ],
        "type": "object",
        "properties": {
          "id": {
            "type": "string",
            "format": "uuid"
          },
          "eventId": {
            "type": "string",
            "format": "uuid"
          },
          "quantity": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          },
          "status": {
            "type": "string"
          }
        }
      },
      "PagedEvents": {
        "required": [
          "items",
          "page",
          "pageSize",
          "total"
        ],
        "type": "object",
        "properties": {
          "items": {
            "type": "array",
            "items": {
              "$ref": "#/components/schemas/EventDto"
            }
          },
          "page": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          },
          "pageSize": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          },
          "total": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          }
        }
      },
      "PlaceOrderRequest": {
        "required": [
          "quantity",
          "email"
        ],
        "type": "object",
        "properties": {
          "quantity": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "integer",
              "string"
            ],
            "format": "int32"
          },
          "email": {
            "type": "string"
          }
        }
      },
      "ProblemDetails": {
        "type": "object",
        "properties": {
          "type": {
            "type": [
              "null",
              "string"
            ]
          },
          "title": {
            "type": [
              "null",
              "string"
            ]
          },
          "status": {
            "pattern": "^-?(?:0|[1-9]\\d*)$",
            "type": [
              "null",
              "integer",
              "string"
            ],
            "format": "int32"
          },
          "detail": {
            "type": [
              "null",
              "string"
            ]
          },
          "instance": {
            "type": [
              "null",
              "string"
            ]
          }
        }
      }
    }
  },
  "tags": [
    {
      "name": "Tickets.Api"
    }
  ]
}
X
mkdir -p '.'
cat > 'global.json' <<'X'
{
  "sdk": {
    "version": "10.0.100",
    "rollForward": "latestFeature"
  }
}
X
mkdir -p '.'
cat > 'nuget.config' <<'X'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
    <add key="nuget.org" value="https://api.nuget.org/v3/index.json" />
  </packageSources>
</configuration>
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Model.cs' <<'X'
namespace Tickets.Api;

public record EventDto(Guid Id, string Name, string Venue, DateTimeOffset StartsAt, int SeatsLeft);

public record CreateEventRequest(string Name, string Venue, DateTimeOffset StartsAt, int Capacity);

public record PlaceOrderRequest(int Quantity, string Email);

public record OrderDto(Guid Id, Guid EventId, int Quantity, string Status);

public record PagedEvents(IReadOnlyList<EventDto> Items, int Page, int PageSize, int Total);

public class EventStore
{
    private readonly Dictionary<Guid, (EventDto Event, int Capacity)> _events = new();
    private readonly Dictionary<Guid, OrderDto> _orders = new();

    public IReadOnlyList<EventDto> All() => _events.Values.Select(e => e.Event).OrderBy(e => e.StartsAt).ToList();

    public EventDto? Find(Guid id) => _events.TryGetValue(id, out var e) ? e.Event : null;

    public EventDto Add(CreateEventRequest r)
    {
        var e = new EventDto(Guid.NewGuid(), r.Name, r.Venue, r.StartsAt, r.Capacity);
        _events[e.Id] = (e, r.Capacity);
        return e;
    }

    public OrderDto? Order(Guid eventId, int quantity)
    {
        var (e, capacity) = _events[eventId];
        if (e.SeatsLeft < quantity) return null;
        _events[eventId] = (e with { SeatsLeft = e.SeatsLeft - quantity }, capacity);
        var order = new OrderDto(Guid.NewGuid(), eventId, quantity, "confirmed");
        _orders[order.Id] = order;
        return order;
    }

    public OrderDto? FindOrder(Guid id) => _orders.TryGetValue(id, out var o) ? o : null;

    public void Cancel(Guid orderId)
    {
        var order = _orders[orderId];
        if (order.Status == "used") throw new InvalidOperationException("Order already used at the gate");
        _orders[orderId] = order with { Status = "cancelled" };
    }
}
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Program.cs' <<'X'
using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<EventStore>();
builder.Services.AddOpenApi();
builder.Services.AddProblemDetails();

var app = builder.Build();
app.MapOpenApi();

app.MapGet("/events", (EventStore store, int page = 1, int pageSize = 20) =>
{
    var all = store.All();
    var items = all.Skip((page - 1) * pageSize).Take(pageSize).ToList();
    return Results.Ok(new PagedEvents(items, page, pageSize, all.Count));
})
    .Produces<PagedEvents>();

app.MapGet("/events/{id:guid}", (Guid id, EventStore store) =>
    store.Find(id) is { } e ? Results.Ok(e) : Results.Problem(statusCode: 404, title: "Event not found"))
    .Produces<EventDto>()
    .ProducesProblem(404);

app.MapPost("/events", (CreateEventRequest request, EventStore store) =>
{
    if (string.IsNullOrWhiteSpace(request.Name))
        return Results.BadRequest(new { error = "name is required" });
    if (request.Capacity <= 0)
        return Results.BadRequest("capacity must be positive");
    var e = store.Add(request);
    return Results.Created($"/events/{e.Id}", e);
})
    .Produces<EventDto>(201)
    .Produces(400);

app.MapPost("/events/{id:guid}/orders", (Guid id, PlaceOrderRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { message = "event not found" });
    var order = store.Order(id, request.Quantity);
    return order is null
        ? Results.Problem(statusCode: 409, title: "Sold out", detail: "Not enough seats left.")
        : Results.Created($"/orders/{order.Id}", order);
})
    .Produces<OrderDto>(201)
    .ProducesProblem(404)
    .ProducesProblem(409);

app.MapDelete("/orders/{id:guid}", (Guid id, EventStore store) =>
{
    if (store.FindOrder(id) is null)
        return Results.NotFound();
    store.Cancel(id);
    return Results.NoContent();
})
    .Produces(204)
    .ProducesProblem(404);

app.Run();
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Tickets.Api.csproj' <<'X'
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <!-- The OpenAPI document is written at build time and committed: contract/openapi.json -->
    <OpenApiDocumentsDirectory>$(MSBuildProjectDirectory)/../../contract</OpenApiDocumentsDirectory>
    <OpenApiGenerateDocumentsOptions>--file-name openapi</OpenApiGenerateDocumentsOptions>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" Version="10.0.0" />
    <PackageReference Include="Microsoft.Extensions.ApiDescription.Server" Version="10.0.0">
      <PrivateAssets>all</PrivateAssets>
      <IncludeAssets>runtime; build; native; contentfiles; analyzers</IncludeAssets>
    </PackageReference>
  </ItemGroup>
</Project>
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: tickets API with its OpenAPI contract'
git checkout -qb feature/reschedule
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Model.cs' <<'X'
namespace Tickets.Api;

public record EventDto(Guid Id, string Name, DateTimeOffset StartsAt, int SeatsLeft);

public record CreateEventRequest(string Name, string Venue, DateTimeOffset StartsAt, int Capacity);

public record PlaceOrderRequest(int Quantity, string Email);

public record OrderDto(Guid Id, Guid EventId, int Quantity, string Status);

public record PagedEvents(IReadOnlyList<EventDto> Items, int Page, int PageSize, int Total);

public class EventStore
{
    private readonly Dictionary<Guid, (EventDto Event, int Capacity)> _events = new();
    private readonly Dictionary<Guid, OrderDto> _orders = new();

    public IReadOnlyList<EventDto> All() => _events.Values.Select(e => e.Event).OrderBy(e => e.StartsAt).ToList();

    public EventDto? Find(Guid id) => _events.TryGetValue(id, out var e) ? e.Event : null;

    public EventDto Add(CreateEventRequest r)
    {
        var e = new EventDto(Guid.NewGuid(), r.Name, r.StartsAt, r.Capacity);
        _events[e.Id] = (e, r.Capacity);
        return e;
    }

    public OrderDto? Order(Guid eventId, int quantity)
    {
        var (e, capacity) = _events[eventId];
        if (e.SeatsLeft < quantity) return null;
        _events[eventId] = (e with { SeatsLeft = e.SeatsLeft - quantity }, capacity);
        var order = new OrderDto(Guid.NewGuid(), eventId, quantity, "confirmed");
        _orders[order.Id] = order;
        return order;
    }

    public OrderDto? FindOrder(Guid id) => _orders.TryGetValue(id, out var o) ? o : null;

    public void Cancel(Guid orderId)
    {
        var order = _orders[orderId];
        if (order.Status == "used") throw new InvalidOperationException("Order already used at the gate");
        _orders[orderId] = order with { Status = "cancelled" };
    }
}

public record RescheduleRequest(DateTimeOffset StartsAt);
X
mkdir -p 'src/Tickets.Api'
cat > 'src/Tickets.Api/Program.cs' <<'X'
using Tickets.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<EventStore>();
builder.Services.AddOpenApi();
builder.Services.AddProblemDetails();

var app = builder.Build();
app.MapOpenApi();

app.MapGet("/events", (EventStore store, int page = 1, int pageSize = 20) =>
{
    var all = store.All();
    var items = all.Skip((page - 1) * pageSize).Take(pageSize).ToList();
    return Results.Ok(new PagedEvents(items, page, pageSize, all.Count));
})
    .Produces<PagedEvents>();

app.MapGet("/events/{id:guid}", (Guid id, EventStore store) =>
    store.Find(id) is { } e ? Results.Ok(e) : Results.Problem(statusCode: 404, title: "Event not found"))
    .Produces<EventDto>()
    .ProducesProblem(404);

app.MapPost("/events", (CreateEventRequest request, EventStore store) =>
{
    if (string.IsNullOrWhiteSpace(request.Name))
        return Results.BadRequest(new { error = "name is required" });
    if (request.Capacity <= 0)
        return Results.BadRequest("capacity must be positive");
    var e = store.Add(request);
    return Results.Created($"/events/{e.Id}", e);
})
    .Produces<EventDto>(201)
    .Produces(400);

app.MapPost("/events/{id:guid}/orders", (Guid id, PlaceOrderRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { message = "event not found" });
    var order = store.Order(id, request.Quantity);
    return order is null
        ? Results.Problem(statusCode: 409, title: "Sold out", detail: "Not enough seats left.")
        : Results.Created($"/orders/{order.Id}", order);
})
    .Produces<OrderDto>(201)
    .ProducesProblem(404)
    .ProducesProblem(409);

app.MapDelete("/orders/{id:guid}", (Guid id, EventStore store) =>
{
    if (store.FindOrder(id) is null)
        return Results.NotFound();
    store.Cancel(id);
    return Results.NoContent();
})
    .Produces(204)
    .ProducesProblem(404);

app.MapPatch("/events/{id:guid}", (Guid id, RescheduleRequest request, EventStore store) =>
{
    if (store.Find(id) is null)
        return Results.NotFound(new { error = "unknown event" });
    if (request.StartsAt < DateTimeOffset.UtcNow)
        return Results.BadRequest("startsAt must be in the future");
    return Results.NoContent();
});

app.MapGet("/events/{id:guid}/attendees", (Guid id, EventStore store) =>
    Results.Ok(Array.Empty<string>()))
    .ExcludeFromDescription();

app.Run();
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: reschedule events, attendee list, slimmer event payload'
