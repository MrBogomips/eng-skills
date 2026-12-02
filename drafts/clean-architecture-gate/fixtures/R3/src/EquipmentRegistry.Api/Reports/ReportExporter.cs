using System.Text;
using QuestPDF.Fluent;

namespace EquipmentRegistry.Api.Reports;

public class ReportExporter
{
    private StreamWriter? _writer;

    public virtual string FileExtension => "csv";

    public virtual void Begin(Stream output, string title)
    {
        _writer = new StreamWriter(output, Encoding.UTF8, leaveOpen: true);
        _writer.WriteLine($"# {title}");
    }

    public virtual void AppendSection(string heading, IReadOnlyList<string[]> rows)
    {
        _writer!.WriteLine();
        _writer.WriteLine($"## {heading}");
        foreach (var row in rows) _writer.WriteLine(string.Join(';', row));
    }

    public virtual void End() => _writer?.Flush();
}

public class PdfReportExporter : ReportExporter
{
    private Stream? _output;
    private string _title = "";

    public override string FileExtension => "pdf";

    public override void Begin(Stream output, string title) { _output = output; _title = title; }

    public override void AppendSection(string heading, IReadOnlyList<string[]> rows) =>
        throw new NotSupportedException("Il PDF si genera in un solo passaggio con Render");

    public void Render(IReadOnlyDictionary<string, IReadOnlyList<string[]>> sections) =>
        Document.Create(doc => doc.Page(page =>
        {
            page.Header().Text(_title).Bold();
            page.Content().Column(col =>
            {
                foreach (var (heading, rows) in sections)
                {
                    col.Item().Text(heading).SemiBold();
                    foreach (var row in rows) col.Item().Text(string.Join("  ", row));
                }
            });
        })).GeneratePdf(_output!);

    public override void End() => _output?.Flush();
}
