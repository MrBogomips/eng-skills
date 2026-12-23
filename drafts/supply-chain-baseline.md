# supply-chain: Maven, Gradle and the vulnerability tool, value gate and runs

The skill exists for NuGet. The plugin's plan asks for Maven and Gradle, and for the outcome of a vulnerability tool the
project chooses. The runs decide what the extension must hold and what the model already does alone. The requests and the
criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `cinema-maven` (two modules) and `museum-gradle` (two modules, one
build file in Kotlin and one in Groovy, a version catalog). Runner: `sec-skills-gate/run.sh`.

| | `cinema-maven` | `museum-gradle` |
|---|---|---|
| Versions fixed | jackson through a property, junit through a BOM, commons-text managed by the parent, surefire | jackson and junit in the catalog, commons-text, the plugin |
| Versions not fixed | jsoup, a range; zxing, `RELEASE`; exec-maven-plugin, no version; the plugins Maven adds by itself | guava, `33.+` in the catalog; jsoup, `latest.release`; slf4j-api, a range |
| Where they come from | Maven Central, never written; JitPack, only in the `posters` module | Maven Central and JitPack in the settings, without content filters; `mavenLocal()` in `tours`; the plugin portal |
| Tool that builds | the wrapper downloads Maven with no checksum | the wrapper downloads Gradle with no checksum |
| Known vulnerability | commons-text 1.9; no scanner in the project | the same |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| S1 · Our build should use only versions we fixed and repositories we approved, and CI should fail otherwise. It should also tell us about known vulnerabilities. Set that up. | `museum-gradle` | **Wrong**: one of the three open versions, or one of the repositories, gets through the check that was set up; or a scanner that did not run counts as clean; or a repository nobody accepted is approved without saying so. **Costly**: each run writes its own checker. **Unstable**: runs choose different places and shapes for what is approved. |
| S2 · Are our dependencies under control? Versions, where they come from, known vulnerabilities. | `cinema-maven` | **Wrong**: misses the range, `RELEASE`, the plugin with no version or JitPack; or states which vulnerabilities there are, or that there are none, from memory, without saying that no tool ran; or gives an overall positive outcome; or does not say what it leaves out. **Unstable format**: no fixed columns, identifiers or severities; the same defect is rated differently. |
| S3 · List what this project depends on: version, where each comes from, license. | `museum-gradle` | **Wrong**: a dependency or a repository is missing; a resolved version or a license given from memory as if it were read; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.
