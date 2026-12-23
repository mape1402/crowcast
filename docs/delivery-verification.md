# CrowCast delivery standard replication (EC-348)

Six shipping libraries (core, Akka, ControlPlane, Client, Protocol, Observability)
retain net8/net9/net10; ControlPlane.WebUI, WebUI and WebUI.Shell retain net10 only.
There are nine packages and21framework pairs. Samples, tests and verification
tools stay nonpackable. Product code, original tests, dependency pins, stable
Version1.1.0, release marker and generated protocol source remain unchanged.
The three UI packages must not be requested for net8/net9. The shared all-package
consumer uses the common net10 intersection; independent local package consumers
must also verify each of the21actual framework entries.

The original net10 suite113tests covers core, Akka, in-memory gRPC/control-plane,
observability and UI behavior without a provisioned broker or external database.
Its existing coverlet.collector6.0.4 measures all nine assemblies, INCLUDING the
generated protocol code:3202/4511lines (70.9820percent),1194/2054branches
(58.1305percent). No original numeric floor existed. Proposed integer70/58
line/branch floors require paired independent technical review; this document
does not assert that review, QA, UAT or human acceptance already occurred.
No exclusion, reporting dependency or production dependency upgrade is added.
The separate net10 portable-symbol protocol tests do not inflate that coverage.

Read-only verification replaces source branch/tag/release/package writes. The
release-source guard preserves v-prefixed changelog sections and commented release
markers. Complete restored project/framework direct/transitive NuGet audit at
all severities and analyzers are mandatory before controller packaging. Original
README, icon, hero, architecture and three Kubernetes YAML package assets remain.

The paired private profile names the nine packages and preserves snupkg capability.
Authenticated source-main reconciliation, immutable versions/content-equality
retries, retention/privacy and reader receipts remain shared controller duties.
The existing crowcast registry row remains disabled. Review source/profile through
the authorized rebase-only route and separately reviewed first-run boundary.
No workflow is dispatched and no feed, registry, release or deployment is activated.

The bounded public-only symbol verifier reads PE/PDB metadata without executing
downloaded code. Its fixtures are synthetic transport envelopes around compiled
source pairs, not proof of public symbol availability. Native Git SourceLink,
actual private feed/readers, installed matched consumer cohort, QA/UAT and explicit
human final acceptance remain separate from export/local package qualification.
Rollback reverts only migration source/profile commits, preserving data, published
packages, unrelated catalog entries and publisher security boundaries.
