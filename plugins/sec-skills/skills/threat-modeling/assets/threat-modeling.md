---
model: docs/security/threat-model.md # SEC-T1: the threat model, committed
source: [src]                        # SEC-T1: folders where the project's code is, without its tests, such as src/main for Maven and Gradle
marks: []                            # SEC-T1: text that shows a way in: copy a list from "Marks to start from" and add the project's; [] when it has none
watch: []                            # SEC-T1: files to add, or patterns: agent tools and prompts (src/Agent/**), code that starts the service, workflows with an agent
decisions_dir: docs/adr              # where the project's decisions are
exceptions: []                       # accepted decisions that waive a rule for one subject; drop the [], one per line:
#  - {rule: SEC-T1, subject: src/Legacy/Import.cs, decision: "0012"}
---

# Threat modeling tailoring

Written by the `threat-modeling` skill of sec-skills. The front matter above is read by the checks in
`.sec-skills/scripts/threat_modeling.py`; nothing below it is.

## Marks to start from

Keep one list, on one line, and add what the project uses: its queue consumers, file readers, SDKs.

- ASP.NET Core: `marks: [".MapGet(", ".MapPost(", ".MapPut(", ".MapPatch(", ".MapDelete(", ".MapMethods(", ".MapHub<", ".MapGrpcService<", "[ApiController]", "[Http", HttpClient, IHostedService, BackgroundService, "IConsumer<"]`
- Spring: `marks: ["@RestController", "@Controller", "@RequestMapping", RouterFunction, RestClient, RestTemplate, WebClient, HttpClient, "@FeignClient", "@HttpExchange", "@KafkaListener", "@RabbitListener", "@JmsListener", "@Scheduled"]`
- Another stack: write the list from the code: the calls, attributes or decorators that declare its routes, consumers
  and scheduled jobs, and its HTTP clients, spelled as the source spells them.

## To confirm

Choices proposed and not confirmed by a person yet, one per line.

## Notes
