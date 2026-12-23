using YamlDotNet.Serialization;
using YamlDotNet.Serialization.NamingConventions;

namespace Lockers.Api;

public class Flag
{
    public string Name { get; set; } = "";
    public bool On { get; set; }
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
        && (flag.Percent is { } percent ? Random.Shared.Next(100) < percent : flag.On);
}
