# Where the documents and the code disagree

> Every place where a document says one thing and the code at commit `a5e7efa` does another. **Step** is the step of the [build order](../target-design.md#build-order) that closes it. Nothing is fixed in this list itself.

"The brief" is the original project brief from April 2026, which is not in this repository.

## Most serious

A security weakness, or a public claim that anyone reading the repository can disprove quickly.

| | The documents say | The code does | Where | Fix | Step |
|---|---|---|---|---|---|
| 1 | The gateway's key check is the second layer of defence | A blank key is accepted when the key list is empty or ends in a comma. `/metrics` and `/docs` need no key | `llm-gateway/app/middleware/auth.py` | Drop blank keys, refuse to start without a key, compare safely, test it | 1 |
| 2 | Pipelines hold no secrets | All three Terraform workflows use a stored password, `ARM_CLIENT_SECRET` | `.github/workflows/terraform-*.yml` | [Short-lived tokens](../adr/ADR-024-ci-azure-authentication.md) | 3 |
| 3 | Images use exact versions and do not run as root | The gateway runs `latest`, LiteLLM runs `main-latest`, and the containers run as root | `llm-gateway/values.yaml`, `app/Dockerfile`, `templates/` | [Exact versions](../adr/ADR-023-image-registry-and-tagging.md), and the security settings the Cloudflare connector already has | 1 and 8 |
| 4 | Pipelines run Semgrep, Trivy, TFLint and unit, integration and end-to-end tests | None of them run | `CLAUDE.md`, `.pre-commit-config.yaml` | Add the checks, or remove the claims | 8 |
| 5 | "3 of 6 projects complete", in a repository called `BLS-DevOps` | Five are built, in `BLS-platform` | `README.md` | Correct the documents | 2 |
| 6 | The gateway uses Azure OpenAI and DeepSeek, and failover is verified | Only three local models are configured. The failover test did not go through the gateway | `llm-gateway/README.md`, `docs/verification/` | Say what was tested, or add a cloud model as a fallback | 8 |
| 7 | Pipeline actions are fixed to exact versions | Every action uses a tag, which can move | All workflows | Use exact commits | 1 |

## Medium

Something that cannot be rebuilt or relied on, or a claim that says more than was built.

| | The documents say | The code does | Where | Fix | Step |
|---|---|---|---|---|---|
| 8 | The home cluster has Longhorn storage | No trace of it. Prometheus and Grafana keep nothing | `CLAUDE.md` | Correct the documents; see [monitoring storage](../adr/ADR-022-ephemeral-observability-storage.md) | 6 |
| 9 | There is one hardening role | There are two, and they differ | `ansible/`, `02-k3s-platform/ansible/` | Keep one, delete the other | 2 |
| 10 | Hardening runs on each machine itself | It connects over SSH from another machine | `generate-inventory.sh` | Correct the Ansible decision record | 2 |
| 11 | Only Prometheus can reach the gateway | The Cloudflare connector can too, since 30 May | `networkpolicies.yaml` | Correct the network rules record | 2 |
| 12 | Argo CD was installed with Helm | It was installed with `kubectl apply`, with no fixed version | `docs/diagrams/03-k3s-ha-cluster.py` | Correct the diagram and [record the version](../adr/ADR-026-argocd-bootstrap-outside-git.md) | 6 |
| 13 | The tunnel's routes are defined in Terraform | They are defined in Terraform and again in the connector's chart | Cloudflare `main.tf`, connector `configmap.yaml` | Keep one, after checking which is used | 6 |
| 14 | Argo CD is served through the tunnel | That needs `server.insecure`, which is not in Git | connector `values.yaml` | Put the setting in Git | 6 |
| 15 | The tag policy audits missing tags | It [refuses](https://learn.microsoft.com/azure/governance/policy/samples/built-in-policies#tags) untagged resources | `modules/security/main.tf` | Correct the description | 2 |
| 16 | Every firewall rule is reviewed in Terraform | Terraform ignores rule changes made elsewhere | `modules/networking/main.tf` | [Track the rules](../adr/ADR-027-landing-zone-network-shape.md) | 3 |
| 17 | Argo CD cleans up when an application is deleted | Two applications use `resources-finalizer.argocd.io`. The correct name is `resources-finalizer.argocd.argoproj.io`, so deleting them would hang | `k8s/apps/monitoring.yaml`, `sealed-secrets.yaml` | Correct the name, after checking on the cluster | 6 |
| 18 | Checkov fails the build on serious findings | It knows how serious a finding is only when connected to a paid service, so it may never fail | `.checkov.yml` | Test with a deliberate finding, then list the checks by name | 3 |
| 19 | Azure identifiers and home addresses were removed | They were removed from the current files only. Git history still has them, and two old test keys | Git history | **Accepted** on 21 December 2026: they belong to a tenant used for learning, and the platform moves to a [new one](../target-design.md#new-azure-tenant) | |
| 20 | Gateway metrics drive the alerts | Two worker processes each keep their own counts, so the numbers jump between them | `app/Dockerfile`, `main.py` | One process for each pod | 8 |
| 21 | The gateway accepts `stream` | A streaming request fails | `routers/completions.py` | Support it, or refuse it clearly | 8 |

## Minor

Old wording and tidying.

| | The documents say | The code does | Where | Fix | Step |
|---|---|---|---|---|---|
| 22 | Tests keep tenants' data apart | There is no tenant data and no database | `CLAUDE.md` | Remove the claim | 2 |
| 23 | Comparisons with large companies, and "production-like" | Nothing supports them | `README.md` | Remove them | 2 |
| 24 | Two folders are skipped when deploying | Neither exists on `main`; both belong to older open pull requests | `app-of-apps.yaml` | Closes with those pull requests | 6 |
| 25 | The gateway has a Traefik route | Traefik is off | `templates/ingress.yaml` | Turn the route off | 6 |
| 26 | `modules/observability` and `modules/compute` are part of the landing zone | Neither is used, and one is empty | `modules/` | Delete them | 3 |
| 27 | The hub shares its gateway | It has no gateway | `modules/networking/main.tf` | Remove the setting | 3 |
| 28 | One source for everything Argo CD deploys | Its sources mix two branch names and two spellings of the address | `k8s/apps/*.yaml` | Use one of each | 6 |
| 29 | Two documents give different dates for the same milestone | | The brief, the May 2026 plan | Correct the older one | 2 |
| 30 | Azure is limited to £50, or £60 | No budget exists in code | The brief, the home first record | Choose one figure and add a budget | 3 |

## Found on 21 December 2026

As serious as the first table. The two LiteLLM rows were reproduced locally with version 1.114.2, not on the cluster.

| | The documents say | The code does | Where | Fix | Step |
|---|---|---|---|---|---|
| 31 | LiteLLM should have no master key, because a key would need a database | Without a key it refuses to start. With a key and no database it starts, accepts the key and refuses others | `templates/deployment-litellm.yaml` | Give LiteLLM its key | 1 |
| 32 | Redis stores repeated answers | LiteLLM ignores the setting, so nothing was ever stored | `templates/configmap-litellm.yaml` | Remove Redis | 1 |
| 33 | Argo CD and the gateway need a second factor at the edge | That was removed. Access needs only an emailed code | Cloudflare `main.tf` | Entra sign-in with a second factor | 1 |
| 34 | Changes reach the cluster through reviewed pull requests | `main` is not protected, and Argo CD applies it automatically | GitHub settings | Require a pull request and passing checks | 1 |
| 35 | The landing zone is applied by a pipeline | Since 24 May the workflows do not say where the state is, so they fail. The last successful run was on 27 April 2026 | `providers.tf`, `terraform-*.yml` | Pass the state settings from secrets | 1 |

## Found on 23 December 2026

The operator confirmed that the host runs Proxmox 9. Running machines are not affected, but new ones are.

| | The documents say | The code does | Where | Fix | Step |
|---|---|---|---|---|---|
| 36 | The Proxmox role needs `VM.Monitor`, and the provider is 0.66.3 | Proxmox 9 replaced `VM.Monitor` with `VM.GuestAgent.*`, so the role cannot be created. The provider is older than Proxmox 9 | `02-k3s-platform/README.md`, `terraform/versions.tf` | A new role, and the current provider for new machines | 2 |
