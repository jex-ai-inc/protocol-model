# Jex protocol model

This package contains three Tamarin models of Jex security rules. The inputs
are synthetic. The saved [results](results.json) name each claim, its result,
the tool versions, and the SHA-256 digest of each model.

## Run the checks

Install Python 3, [Tamarin 1.12.0](https://github.com/tamarin-prover/tamarin-prover/releases/tag/1.12.0),
and [Maude 3.5.1](https://github.com/maude-lang/Maude/releases/tag/Maude3.5.1).
Put `tamarin-prover` and `maude` on `PATH`. Keep `prelude.maude` beside Maude.
Run the checks from the package directory.

```sh
python3 verify.py
```

The first command builds the supplied Linux x86-64 image. The second command
runs the checks with the network disabled.

```sh
docker build --platform linux/amd64 -t jex-protocol-model .
docker run --rm --platform linux/amd64 --network none jex-protocol-model
```

The command writes the report to standard output. To retain the prover logs and
symbolic traces, pass `--evidence-dir DIR`. On a slower machine, increase the
message derivation check time for each theory with `--derivation-seconds`.

A `proved` claim holds on every trace of that model. A `witnessed` result shows a
trace in which a valid flow completes. Use the logs and traces to inspect
`refuted` and `unresolved` results. If a model fails to load or a claim lacks a
positive result, the runner returns a nonzero exit code.

## Scope and assumptions

The network can inspect, replace, and repeat public messages. The models use
ideal cryptography and trusted policy, signing, enrollment, and key services.
Private model records represent validated signatures and authenticated
ciphertext contexts. Equality of symbolic values represents equality of the
corresponding bytes or collision-resistant digests.

| Model                                                         | Claims and valid flow                                                                                                                                                                                                                                                                                                                                |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Agent KeyPackage](models/agent_key_package.spthy)            | Admission requires exact origin evidence for the candidate agent and MLS signing key. The model checks device and measurement revocation after the client observes the update. It shows admission with evidence from an issuance interval that later closed.                                                                                         |
| [Memory key release](models/memory_key_release.spthy)         | Key Management Service (KMS) encrypts the data key to the public key in evidence from an approved enclave. The enclave opens a device-sealed person vault under the exact job grant. The host cannot learn either key. The witness opens the vault.                                                                                                  |
| [Authenticated MLS rejoin](models/authenticated_rejoin.spthy) | A fresh device or replacement Jex endpoint needs a matching authorization, current authority, and current group state to publish. Each source epoch can publish at most one successor. An exact retry returns the saved result. The earlier epoch remains confidential even if the replacement reveals its successor key. Both roles have witnesses. |

The KeyPackage model starts with valid package lifetimes and one enforcing
client's current policy view. A signed issuance time selects the trusted
interval. A read after the client observes revocation sees that revocation.
The model checks which proof and leaf can pass that policy.

The Memory model starts with approved runtime measurements and an authorized
private Memory request. A grant binds the complete job and vault envelope.
KMS binds its ciphertext to the recipient key and wrap context. The enclave
checks the job scope and authenticates the vault wrap. The model covers the
device-sealed person vault path while its authorizations are valid.

The rejoin model tracks one arbitrary recoverable source epoch per chat. It
permits concurrent attempts and a competing membership change. It models
OpenMLS-verified commit data and represents epoch changes and expiration as
events. It treats a new epoch key as independent of earlier keys. Existing
history recovery has its own authority and is outside this model.

Each result applies to the specified model and its assumptions. To assess a Jex
release, a reviewer can inspect the corresponding source, runtime artifacts, and
policy to check that the modeled rules apply to that release.
