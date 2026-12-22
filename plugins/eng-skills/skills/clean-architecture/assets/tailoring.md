---
# Stack of the code (the pattern files give .NET shapes; other stacks follow the contracts).
stack: dotnet
# Layout: vertical-slices (one folder per use case inside each module) or layered (domain, application,
# infrastructure folders or projects).
layout: vertical-slices
# Source folder per module, one `name: path` line each.
modules:
  '{Module}': 'src/Modules/{Module}'
# Domain model: yes when entities or aggregates guard their own invariants (ddd-architect applies too); no for
# CRUD code, including business rules scattered in controllers and services over plain records (no DDD advice).
domain_model: 'yes'  # quoted: a word, not a YAML boolean
# Where the project's ADRs live; decisions go to the adr skill.
adr_dir: docs/adr
# Folder of the pattern reference files, one per adopted pattern (assets/pattern-reference.md in the skill).
pattern_refs: docs/patterns
# Language of the documents this skill writes.
language: en
---

# Tailoring: clean-architecture

How this project applies clean architecture. Read by the `clean-architecture` skill and the
`clean-architecture-reviewer` agent from the keys of the front matter above. Written by the
`clean-architecture` skill: edit the values, keep the keys.

## Pattern choices

The local choices of each pattern (`references/patterns/` in the skill), as this project makes them. Leave a line
out when the project has not chosen; the skill then follows the code or asks. Waivers belong in ADRs, not here.

- Dispatcher and pipeline: {MediatR behaviours | own dispatcher with decorators | none yet}
- Unit of work: {IUnitOfWork over the module DbContext | DbContext.SaveChanges in a transaction behaviour}
- Validation: {FluentValidation in a behaviour | validator classes | data annotations}
- Command results: {Result<Id> | id only | 202 with a location}
- Ports: {folder or project of the application's interfaces}; adapters: {folder or project}
- Persistence errors: {translated in the repository | in a SaveChanges interceptor | in the unit of work}
- Architecture tests: {NetArchTest | ArchUnitNET | none}
