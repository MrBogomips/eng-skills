using System.Security.Cryptography;
using System.Text;

namespace Repairs.Api.Security;

public sealed class MailSignature(string key)
{
    public bool IsValid(string body, string? signature)
    {
        if (key.Length == 0 || string.IsNullOrEmpty(signature)) return false;
        var expected = Convert.ToHexString(HMACSHA256.HashData(Encoding.UTF8.GetBytes(key), Encoding.UTF8.GetBytes(body)));
        return CryptographicOperations.FixedTimeEquals(
            Encoding.ASCII.GetBytes(expected), Encoding.ASCII.GetBytes(signature.ToUpperInvariant()));
    }
}
