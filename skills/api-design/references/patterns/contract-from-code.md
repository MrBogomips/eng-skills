# Contract generated from the code

Identifier: `contract-from-code` · Rules: API-C1, API-S1

Applies to: services whose contract is generated from the code (`contract_source: code`). Not a hand-written contract.

**Contract**
- The build writes the OpenAPI document to the tailoring's `contract_path`, and the file is committed. A change
  to an endpoint and the regenerated contract land in the same commit.
- Two builds of the same code write the same bytes: no timestamps, server URLs or machine paths in the
  document.
- Every endpoint a consumer calls reaches the generator, with every status it returns declared on it. Hiding an
  endpoint from the document is for internal endpoints the tailoring's notes list.

**What unaided work gets wrong**

The build-time generation itself (in .NET 10, `Microsoft.Extensions.ApiDescription.Server` with
`OpenApiDocumentsDirectory`) is routine and needs no shape here. Two details are not:

- The `generate` command rebuilds without incremental build (`--no-incremental`): an incremental build that
  finds nothing to compile does not rewrite a deleted contract file.
- Pin the package versions in the project's usual way: a floating version can change the document between
  two builds of the same code.

**Local choices**
- Folder and file name of the contract (`contract_path`), and the `generate` command that rewrites it.
- OpenAPI 3.1 (the .NET 10 default) or 3.0 for consumers whose generators need it
  (`options.OpenApiVersion`).
- Typed results (`Results<Ok<T>, NotFound<ApiError>>`) or `.Produces` calls to declare the responses.
