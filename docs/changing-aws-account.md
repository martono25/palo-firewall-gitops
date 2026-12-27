# Changing the AWS account

*How-to — moving the platform to a new AWS account, end to end. For what each
command does in detail, see [cli-reference.md](cli-reference.md); for day-to-day
operation, [operator-runbook.md](operator-runbook.md).*

The pilot's AWS account is a **time-limited subscription** (about five weeks).
When it ends, the account ID changes, and three things go with the old one: the
Terraform state bucket, the CI role GitHub signs in with, and the firewall VM.

This guide is the procedure that brought the platform back on 2026-09-14/15,
with every step that was manual then either scripted or written down here.

**Do it before the expiry date if you can.** The first time, nothing noticed for
17 days: every nightly run was red, and red was the only signal.

---

## What changes, and what survives

| | On an account change |
|---|---|
| **SCM policy** — rules, zones, routes, objects | **survives.** It lives in Strata Cloud Manager, not AWS |
| **Git** — intents, catalog, evidence | survives |
| Terraform state bucket `fw-gitops-tfstate-<account>` | **lost** — recreated empty, then rebuilt by import |
| CI OIDC role + `AWS_OIDC_ROLE_ARN` | **lost** — recreated, variable re-pointed |
| Firewall VM (and its serial) | **lost** — a new VM gets a **new serial** |
| EC2 key pair, Marketplace subscription, vCPU quota | per account — **redo** |
| SCM registration PIN | survives — valid to **2027-03-15** |
| BYOL licence | survives — expires **2026-11-03** |

---

## Before you start

**Run the checks rather than reading a list:**

```bash
./terraform/preflight.sh
```

It reads and writes nothing, and reports PASS / WARN / FAIL for every
prerequisite that has ever derailed a move — the firewall still registered in
SCM, the Marketplace subscription, the key pair whose *name* matches but whose
key does not, the vCPU quota, a piped stdin that silently cancels every apply,
credentials that will expire mid-run, and the terraform version. Exit 0 means
nothing is blocking. `rebootstrap-account.sh` runs the same checks and refuses
to start if any FAIL.

Everything below used to be a checklist here, and three moves in a row were
derailed by an item nobody checked. What remains is the part no script can do:

- [ ] **The new AWS subscription**, and credentials for it — `aws configure`, or
      an SSO login
- [ ] **Two change tickets:**
  - one to **retire** the old firewall's intents (JIRA-9800 last time)
  - one to **onboard** the new firewall (JIRA-9810 last time)

  They must be different. A removal quoting the ticket that *created* an object
  makes its evidence name the wrong authorisation, and the pipeline rejects it.
- [ ] **The old firewall deleted from CSP** (Assets → Devices). Preflight tells
      you if you have not: it compares the catalog against SCM and names the
      serial.

> **Never paste an AWS key into a chat, ticket or commit.** Enter it only at the
> `aws configure` prompt. If it has been pasted anywhere, rotate it.

**After a firewall is built**, one more check — and do it *before* concluding the
build worked:

```bash
./terraform/preflight.sh --device <mgmt-ip>
```

That asks the device whether the advanced routing engine is on. With it off, SCM
pushes the logical router and the firewall silently ignores it: interfaces
addressed, forwarding `N/A`, no routes, and every pipeline check green. It cost
an hour on 2026-11-16.

---

## Step 1 — Rehearse, while the old account still works

```bash
./terraform/rebootstrap-account.sh --rehearse
```

This rebuilds state against **live SCM** using empty scratch state, and writes
nothing real. You want:

```
   ok  GitOps: Plan: 1 to import, 0 to add, 1 to change, 0 to destroy.
   ok  device-...: Plan: 3 to import, 0 to add, 0 to change, 0 to destroy.
   ok  prod-edge: Plan: 9 to import, 0 to add, 6 to change, 0 to destroy.
── rehearsal PASSED
```

`to change` is expected: an import cannot carry a rule's `position`. **Any
`to add` or `to destroy` is a failure** — fix it before the account ends, while
you still have state to compare against.

The counts grow as intents are added; the zeros must not.

---

## Step 2 — Sign in to the new account

```bash
aws configure
```

```bash
aws sts get-caller-identity --query Account --output text
```

Confirm the number is the **new** account before going further. Everything
after this writes to whichever account you are signed in to.

---

## Step 3 — Run the re-bootstrap

```bash
./terraform/rebootstrap-account.sh
```

It stops at each of the two applies for you to type `yes`:

| Step | Creates | You check |
|---|---|---|
| 3. state bucket | `fw-gitops-tfstate-<new account>` — versioned, encrypted, TLS-only, public access blocked | plan is 5 to add |
| 4. CI role | GitHub OIDC provider + `fwgitops-ci-*` role, scoped to this repo and the state bucket | plan is 3 to add |

Then, without prompting: re-points `AWS_OIDC_ROLE_ARN`, rewrites every
`backend.hcl`, compiles, and writes `terraform/<root>/imports_recovery.tf` —
**refusing unless every plan adds nothing and destroys nothing.**

**Expect the old firewall's root to be skipped:**

```
device-<old serial>   SKIPPED — firewall <old serial> is not registered in SCM. Retire it: ...
```

That is correct. A dead firewall is retired (Step 4), not imported.

**If it stops**, read the line above the error, fix that, and run it again. Every
step detects what is already done.

> The script's fresh-account path has now run for real: 942035140095 on
> 2026-12-27, creating the state bucket (5 to add) and the CI role, and taking
> the import-existing-OIDC-provider branch — the account already had the
> provider, so Terraform imported it and corrected its thumbprint rather than
> failing on a duplicate. Both applies were clean. If step 3 or 4 fails on a
> fresh account, the Terraform error names the resource.

---

## Step 4 — One PR: re-import state and retire the old firewall

These go in **one** pull request. Merging `terraform/**`, `catalog/**` or
`intent/**` triggers an apply, and an apply before the imports land would try to
create every rule again.

**The old firewall must be retired in the same PR** — `verify-catalog` rejects
every run while the catalog declares a serial SCM no longer has.

```bash
git checkout -b fix/move-to-<new account>
git add terraform/*/imports_recovery.tf
```

Retire the old firewall — `<old>` is its serial:

```bash
git rm intent/prod/edge-fw-<last4 of old>/*.yaml
git rm -r terraform/device-<old>
```

In `catalog/folders.yaml`, delete the `"<old>":` entry under `prod-edge` →
`devices:` (leave `devices: {}` if it was the only one). In
`catalog/interfaces.yaml`, delete each `"<old>": ethernet1/N` line.

Check before committing:

```bash
fwgitops compile intent && fwgitops verify-catalog
```

```bash
python -m pytest -q
```

Open the PR. **The `Removes:` lines go in the PR body** — a squash merge lands the
body on `main`, and that is what the apply reads. One line per deleted intent,
on the **retirement** ticket:

```
Removes: REQ-2026-0910 (JIRA-XXXX)
Removes: REQ-2026-0911 (JIRA-XXXX)
Removes: REQ-2026-0912 (JIRA-XXXX)
```

`pr-validate` reads the body **at push time**. If you edit the body after
pushing, push again (an empty amend will do) or the check reads the old one.

---

## Step 5 — Merge, approve, clean up

Removing interface config classifies **HIGH**, so the apply waits at the
`firewall-apply` gate: **Actions → apply → the waiting run → Review deployments →
Approve and deploy.**

Confirm the apply log shows, per folder:

```
Apply complete! Resources: N imported, 0 added, M changed, 0 destroyed.
```

Then delete the import blocks in a follow-up PR — they are no-ops once imported,
and have no reason to stay:

```bash
git rm terraform/*/imports_recovery.tf
```

**At this point enforcement is back** for rules and objects, with no firewall
behind it. `device-sync` passes because the catalog declares no firewall and SCM
holds none. Dispatch drift-detect and read it — it reports what changed while
nothing was checking:

```bash
gh workflow run drift-detect.yml
```

---

## Step 6 — Prepare the new account for the firewall

Four things only you can do, each once per account, all in **ap-southeast-1**:

1. **Key pair.** EC2 → Key pairs → Create, named **`fwgitops-pilot`**, RSA,
   `.pem`. Move it to the repo root and lock it down:

   ```bash
   chmod 600 fwgitops-pilot.pem
   ```

   Delete the download copy. `*.pem` is gitignored; keep it that way.

2. **Marketplace.** Subscribe to the **VM-Series BYOL** listing. Without it, the
   launch fails. Check without launching anything:

   ```bash
   aws ec2 run-instances --dry-run --region ap-southeast-1 --instance-type m5.xlarge \
     --image-id "$(awk -F'"' '/^vmseries_ami_id/{print $2}' provisioning/aws-vmseries-pilot/terraform.tfvars)"
   ```

   Want: `Request would have succeeded, but DryRun flag is set.`

3. **vCPU quota.** New accounts start at **5** vCPU. The firewall needs **4**, so
   it fits. The optional traffic-test hosts need 4 more — request **16** under
   Service Quotas → EC2 → *Running On-Demand Standard instances* if you want them.

4. **Management IP.** `mgmt_allowed_cidr` in
   `provisioning/aws-vmseries-pilot/terraform.tfvars` must be your current
   egress `/32`. **Never widen it** — the first pilot took 106 brute-force logins
   in a week with SSH open to the internet.

   ```bash
   curl -s ifconfig.me
   ```

The step 3 script already wrote the pilot's `backend.hcl`. The PIN and auth code
in `terraform.tfvars` carry over.

---

## Step 7 — Launch the firewall

```bash
cd provisioning/aws-vmseries-pilot
terraform init -reconfigure -backend-config=backend.hcl
terraform plan -out=pilot.tfplan
```

Read the plan before applying. You want:

- **33 to add, 0 to change, 0 to destroy**
- `metadata_options { http_tokens = "required" }` — IMDSv2 (see `firewall.tf`)
- `aws_security_group.mgmt` ingress on 443 and 22 **from your `/32` only**

```bash
terraform apply pilot.tfplan
```

---

## Step 8 — Wait, then verify on the device

Boot, bootstrap, licensing and SCM registration take **10–15 minutes**. Watch
the console for the licence — this is also where an IMDSv2 problem would show.
**Run it during first boot:** `--latest` returns only recent console output, and
on a firewall that has been up for hours the bootstrap lines have scrolled away.

```bash
aws ec2 get-console-output --region ap-southeast-1 --latest --output text \
  --instance-id "$(terraform output -raw instance_id)" | grep -iE "bootstrap|installed license"
```

Want: `Bootstrap media sanity check passed` and `Successfully installed license
key using authcode`. If licensing fails, relax IMDSv2 without relaunching:

```bash
aws ec2 modify-instance-metadata-options --region ap-southeast-1 --http-tokens optional \
  --instance-id "$(terraform output -raw instance_id)"
```

Then on the device — **SCM showing it is not proof**:

```bash
printf 'set cli pager off\nshow system info\n' \
  | ssh -T -i ../../fwgitops-pilot.pem admin@"$(terraform output -raw mgmt_public_ip)" \
  | grep -E "^(serial|vm-license|sw-version|device-certificate-status):"
```

Want `vm-license: VM-SERIES-4` and `device-certificate-status: Valid`. **Note the
serial** — every step below uses it.

At this moment `verify-catalog` **rejects** (a firewall the catalog does not
declare) and `device-sync` reports it **out of sync**. Both are correct until
Step 9 lands.

---

## Step 9 — Adopt the new firewall

From the repo root, on a new branch. `<new>` is the serial from Step 8.

Name it in SCM, then write it into the repository from what SCM holds:

```bash
fwgitops onboard <new> --folder prod-edge --name fw-prod-edge-<last4>
```

```bash
fwgitops adopt-device <new> --folder prod-edge --ticket <ONBOARD-TICKET> --check
fwgitops adopt-device <new> --folder prod-edge --ticket <ONBOARD-TICKET>
```

`--check` must list **both** `catalog/folders.yaml` and `catalog/interfaces.yaml`
under `would write`. If it writes nothing but prints OK, stop — that was a real
defect, fixed on 2026-09-15, and the command now exits 3 instead.

Initialise the new device root and **commit its lock file**:

```bash
./terraform/make-backend.sh device-<new>
terraform -chdir=terraform/device-<new> init -backend-config=backend.hcl
```

**Write three interface intents** in `intent/prod/edge-fw-<last4>/`, one per
role. The addresses must be the private IPs AWS gave **this** VM's ENIs — the
old firewall's addresses will not work:

```bash
aws ec2 describe-network-interfaces --region ap-southeast-1 \
  --filters Name=attachment.instance-id,Values=<instance id> \
  --query 'NetworkInterfaces[].[Attachment.DeviceIndex,PrivateIpAddress]' --output text | sort -n
```

| Device index | Port | Role | Subnet |
|---|---|---|---|
| 1 | ethernet1/1 | `local` | 10.100.3.0/24 |
| 2 | ethernet1/2 | `internet` | 10.100.2.0/24 |
| 3 | ethernet1/3 | `dmz` | 10.100.1.0/24 |

Copy the shape of an existing InterfaceRequest from Git history, with a **new**
`id`, the onboarding `ticket`, and `spec.device: "<new>"`. Use ids never used
before — an evidence bundle is keyed by id.

Check, then open the PR:

```bash
fwgitops compile intent && fwgitops verify-catalog && python -m pytest -q
```

Addressing new interfaces classifies **LOW**: merging **applies and pushes with
no reviewer**. That is the platform's policy, not an oversight.

---

## Step 10 — Verify the firewall is enforcing

A green apply is not proof. On the device:

```bash
printf 'set cli pager off\nshow interface logical\nshow running security-policy\nshow advanced-routing route\n' \
  | ssh -T -i fwgitops-pilot.pem admin@<mgmt ip> \
  | grep -E '^ethernet1/|^"REQ-|^0\.0\.0\.0/0'
```

You want:

- **three interfaces**, each with its ENI address and zone
- **every `REQ-` rule** in deployment order — the device-scope push also delivers
  the inherited folder config (verified 2026-09-15)
- **a default route** via `10.100.2.1`

Then the platform's own checks:

```bash
fwgitops device-sync
fwgitops verify-catalog
gh workflow run drift-detect.yml
```

`device-sync` may print `first-push-pending`. That note is harmless — see the
[runbook](operator-runbook.md#first-push-pending-on-a-new-firewall-is-not-a-problem).

**Done** when drift-detect is green and reports `No drift of any kind`.

---

## If an apply fails with `403 Access denied`

Once, on 2026-09-15, a plan read of the logical router returned `403 Forbidden
{"msg": "Access denied"}` and succeeded seconds later with the same credentials.
Re-run the **workflow** — never `terraform apply` locally:

```bash
gh workflow run apply.yml
```

If it repeats, it is not transient: stop and investigate.

---

## Dates to keep

**Last reconciled 2026-12-27**, after the move to 942035140095. Two of the four
rows below had been wrong for weeks — the account named was two accounts out of
date, and the token row claimed an expiry that had passed while the token still
worked. A date here that nobody checks is worse than no table, so each row now
says where its date comes from.

| What | Expires | Source | Consequence |
|---|---|---|---|
| AWS account 942035140095 | **2027-01-23** | subscription started 2026-12-19, runs five weeks | this whole procedure |
| BYOL licence (`PA-VM`) | 2027-09-15 | `request license info` on 007955000983420, read 2026-12-27 | renew in CSP first — confirm with Palo Alto what an expired PA-VM term licence does before relying on it |
| Subscriptions (Threat, WildFire, URL, DNS) | 2027-09-15 | same; Logging Service runs to 2027-12-15 | inspection features lapse |
| SCM registration PIN | 2027-03-15 | CSP; survives an account change | a new VM cannot register — generate a new PIN in CSP |
| `AUTOMATION_PR_TOKEN` | unknown — **verified working 2026-12-26** | the probe every PR-opening workflow runs | evidence PRs stop merging — [runbook](operator-runbook.md#automation_pr_token-expired) |

> **The account row is the one that matters and the one nobody can look up.**
> These subscriptions run about five weeks, and the last two both ended with
> every nightly job red and nobody noticing — 17 days the first time, 8 the
> second. Put the end date here the day you get the account, and set a reminder
> before it, because the failure is silent: both scheduled workflows die at
> `Configure AWS credentials (OIDC)` with `Not authorized to perform
> sts:AssumeRoleWithWebIdentity`, and red is the only signal.
>
> **So: start Step 1's rehearsal by 2027-01-16**, a week out. Rehearsing is the
> only step that needs the OLD account alive, and it is the one you lose by
> waiting. On 2026-12-26 it was already gone, so the move ran with no dry run
> and the script's fresh-account path executed for real, untested, for the
> first time.

## Related

- [operator-runbook.md § The AWS account expired](operator-runbook.md#the-aws-account-expired) — the short version
- [provisioning.md](provisioning.md) — the VM in depth: sizing, bootstrap, teardown
- [cli-reference.md](cli-reference.md#recover-state) — `recover-state`, `adopt-device`
- [removing-things.md](removing-things.md) — the `Removes:` contract
