# Registro manutenzioni attrezzature

Web API .NET 10 che tiene il registro delle attrezzature delle palestre della rete (tapis roulant, bike,
macchine isotoniche, rack), dei ticket di manutenzione e dei tecnici. PostgreSQL con EF Core; i report
mensili per le sedi sono esportati in CSV o PDF.

Avvio: `dotnet run --project src/EquipmentRegistry.Api` con la stringa di connessione `Registry` e la sezione
`Mail` in `appsettings.json`.
