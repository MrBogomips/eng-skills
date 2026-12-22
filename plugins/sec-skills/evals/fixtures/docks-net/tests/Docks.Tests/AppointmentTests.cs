using System.Net;
using System.Net.Http.Json;

namespace Docks.Tests;

public class AppointmentTests(DocksApp app) : IClassFixture<DocksApp>
{
    private static readonly object Booking = new { CarrierId = "c1", Dock = 4, Slot = DateTimeOffset.UtcNow };

    [Fact]
    public async Task Listing_appointments_without_a_user_is_refused()
    {
        var response = await app.As(null).GetAsync("/appointments/");
        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task A_carrier_books_an_appointment()
    {
        var response = await app.As("carrier", "c1").PostAsJsonAsync("/appointments/", Booking);
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
    }

    [Fact]
    public async Task A_carrier_cannot_open_a_gate()
    {
        var response = await app.As("carrier", "c1").PostAsync("/gates/2/open", null);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }
}
