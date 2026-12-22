using Docks.Api.Security;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace Docks.Api.Controllers;

[ApiController]
[Route("gates")]
[Authorize(Policy = Policies.GatesManage)]
public class GatesController : ControllerBase
{
    private static readonly HashSet<int> Open = [];

    [HttpPost("{number:int}/open")]
    public IActionResult OpenGate(int number)
    {
        Open.Add(number);
        return NoContent();
    }

    [HttpPost("{number:int}/close")]
    public IActionResult CloseGate(int number)
    {
        Open.Remove(number);
        return NoContent();
    }

    [HttpGet("{number:int}")]
    [AllowAnonymous]
    public IActionResult Status(int number) => Ok(new { number, open = Open.Contains(number) });
}
