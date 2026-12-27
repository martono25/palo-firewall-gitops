# Changelog

All notable changes to `fwgitops` are documented here. This project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- **`init-cfg.txt` shipped its own documentation to the firewall, and bootstrap
  failed.** The template that built 007955000919340, 007955000935486 and
  007955000959850 was seven bare `key=value` lines. #335 added
  `plugin-op-commands=advance-routing:enable` and, with it, ~45 lines of `#`
  comment explaining why — and `templatefile()` renders comments like anything
  else, so all of it went into the bootstrap bucket. The next firewall built, on
  2026-12-26, read a 2,729-byte init-cfg and answered `Bootstrap process failed`
  0.1s after `Preparing system of management ready state`: unlicensed, never
  registered, 33 resources of nothing. Palo Alto documents init-cfg.txt as
  strict `key=value` and warns that stray characters "could cause failures
  during parsing on the mgmtsrvr side"; it documents no comment syntax at all.
  `bootstrap.tf` now strips comments and blank lines at render time, so the
  prose stays in the `.tftpl` where it is worth having and only the directives
  reach the device — 297 bytes, eight lines. The rebuild bootstrapped, licensed
  and registered first time.

  **The lesson is not "no comments".** It is that #335 changed two things at
  once — a directive and the commentary around it — and shipped both to a parser
  nobody had tested them against, in a file whose only test is a 12-minute boot.

- **#335's directive is proven, and the spelling question is settled.** That
  commit said outright: "NOT YET PROVEN: that the init-cfg line works. It cannot
  be, without a fresh boot", because Palo Alto's own page documents
  `plugin-op-commands=advance-routing:enable` in its parameter table and
  `plugin-op-commands-advance-routing=enable` in its Strata Cloud Manager
  sample, and one of them is wrong. 007955000983420 booted on 2026-12-27 with
  the parameter-table form and `preflight.sh --device` reported **advanced
  routing engine is ON** before any hand repair. The table's form is correct;
  the SCM sample's is not. 959850's manual fix is no longer needed by anything.

### Added

- **`docs/demo-script.md`** — the 20-minute demo, in the repository instead of
  somebody's Downloads. Run for the Singapore team on 2026-10-30; two of its
  instructions had already gone stale by the time it was committed, which is the
  argument for keeping it where tests can reach it. Six tests hold it to the
  code: every `fwgitops` subcommand and dispatched workflow must exist, the
  remediate dispatch must carry `-f dry_run=false` (asserted on the command, not
  the page), the restore-only-on-schedule caveat must stay while the workflow
  still says `if: github.event_name == 'schedule'`, the device check for a
  firewall that routes nothing must be present, and the two tickets must stay
  distinct.

### Added

- **`./terraform/preflight.sh` — the account-move prerequisites, executed.**
  Three moves were derailed by five things that were written down and never
  checked: a firewall still registered in SCM, an unsubscribed Marketplace
  listing, a key pair with the right name and the wrong key, a piped `yes` that
  cancels every apply, and an advanced routing engine switched off (which let a
  firewall come up addressed, zoned, policy-bearing and routing nothing while
  every check reported health). Each is now a function in
  `terraform/lib/preflight.sh` with tests, reported PASS/WARN/FAIL;
  `rebootstrap-account.sh` runs the same set and refuses to start on any FAIL.
  `--device <ip>` asks a freshly built firewall whether it is actually routing.
  `docs/changing-aws-account.md` now points at the script instead of repeating
  the list.

### Fixed

- **A firewall could come up addressed, zoned, policy-bearing — and routing
  nothing.** `scm_logical_router` is an advanced-routing object, and with that
  engine off SCM pushes it while the device ignores it: interfaces show
  forwarding `N/A`, the route table is empty, and `show advanced-routing
  logical-router` answers "advanced routing mode is not enabled". Nothing fails.
  Palo Alto documents that Strata Cloud Manager's first push enables the engine
  and restarts the firewall, and that you must enable it by hand when that does
  not happen — so this platform depended on the automatic path without ever
  declaring it. It fired for 007955000919340 and 007955000935486 and did NOT for
  007955000959850 on 2026-11-16. `init-cfg.txt` now carries
  `plugin-op-commands=advance-routing:enable`, so the engine is on at first boot
  and declared in Git. The spelling is the DEVICE's: Palo Alto's KB says
  `set deviceconfig setting advanced-routing yes`, which PAN-OS 11.2.12 rejects
  as invalid syntax — asked for its own completions the firewall answers
  `advance-routing`, with no `d`.

### Added

- **`fw-prod-edge-9850` (`007955000959850`)** — the replacement pilot firewall,
  in AWS account 369676914610 with IMDSv2 required. Registered and licensed on
  first boot (auth code entitlement now runs to 2027-04-30); adopted from SCM
  under JIRA-9810, with three new interface intents (REQ-2026-1120/1121/1122)
  addressed to this VM's ENI IPs — 10.100.3.187, 10.100.2.10, 10.100.1.82. The
  key pair fingerprint was compared against the local `.pem` BEFORE launch this
  time, so SSH worked first try.

### Fixed

- **State rebuilt in AWS account `369676914610`,** after `975239810400` ended on
  2026-11-14 (both nightly jobs failed on `Not authorized to perform
  sts:AssumeRoleWithWebIdentity` the next morning). Bucket and CI role recreated
  by `rebootstrap-account.sh` — which this time exercised its
  import-existing-OIDC-provider branch, the last untested path — and
  `AWS_OIDC_ROLE_ARN` re-pointed. The 12 declared SCM objects are re-attached by
  import blocks: state recovery, not the adoption ADR-0011 forbids.

### Changed

- **`fw-prod-edge-5486` (`007955000935486`) is retired** under JIRA-9800, in the
  SAME pull request as the imports — splitting them on 2026-10-10 left a HIGH
  apply waiting at the gate across an account switch, which only recorded
  correctly by luck. Its VM died with the old account and CSP deletion removed it
  from SCM; removed here with its three interface intents and its Terraform root.

### Fixed

- **`rebootstrap-account.sh` kept the dead account's state and said it was
  fine.** Step 2 decided which account a local state file belonged to by
  grepping for an IAM ARN. `github-oidc` state holds ARNs and archived
  correctly; `bootstrap-backend` state holds none — only a bucket name — so the
  check found nothing, printed "state already belongs to <the new account>", and
  terraform then refreshed the dead bucket: `403 AllAccessDisabled`. Hit by the
  operator mid-move on 2026-11-15. The decision moved to
  `terraform/lib/archive-foreign-state.sh` and now asks the question the other
  way round — *does this state name the account I am applying in?* — so state it
  cannot attribute is archived rather than trusted. Archiving moves the file,
  never deletes it.

### Added

- **`fw-prod-edge-5486` (`007955000935486`)** — the replacement pilot firewall,
  in AWS account 975239810400 with IMDSv2 required. Registered and licensed on
  first boot; adopted from SCM under JIRA-9710, with three new interface intents
  (REQ-2026-0920/0921/0922) addressed to the IPs AWS assigned this VM's ENIs
  (10.100.3.90, 10.100.2.77, 10.100.1.79 — the retired firewall's addresses do
  not carry over).

### Fixed

- **State rebuilt in AWS account `975239810400`.** The previous subscription
  (`475369997213`) ended; its state bucket and CI role went with it. The new
  bucket and role were created by `terraform/rebootstrap-account.sh` — its
  fresh-account path's first real run — and `AWS_OIDC_ROLE_ARN` re-pointed.
  These import blocks re-attach the 10 declared SCM objects to their live ids:
  state recovery of objects this pipeline created, not the adoption ADR-0011
  forbids. Plans: prod-edge 9 to import, GitOps 1, both `0 to add, 0 to
  destroy`.

### Changed

- **`fw-prod-edge-9340` (`007955000919340`) is retired** under JIRA-9700, ahead
  of the AWS account change. Deleting it from CSP removed it from SCM, at which
  point `verify-catalog` rejected every run (interface roles mapping a serial SCM
  no longer has) and `device-sync` refused an empty inventory the catalog
  contradicted — both correct, and both would have failed the nightly run.
  Removed from both catalogs with its three interface intents
  (REQ-2026-0910/0911/0912) and its Terraform root. `prod-edge` has no firewall
  until the replacement registers in the new account.

### Fixed

- **An expired `AUTOMATION_PR_TOKEN` would have stopped records landing,
  silently.** Every workflow used `secrets.AUTOMATION_PR_TOKEN || github.token`,
  which falls back only when the secret is empty — an expired token is not. The
  push or `gh pr create` would fail, so evidence, violation and remediation
  records would not land, and the "not set" warning would never fire. Each job
  that uses the token now probes it against the GitHub API first and uses it
  only if usable; otherwise it falls back and warns which case — unset or
  rejected — it hit. Verified with real `curl` against api.github.com: invalid
  token 401 → fall back; valid token 200 → use.

### Changed

- **The DMZ interface is routed.** `ethernet1/3` was addressed (REQ-2026-0912)
  and zoned `dmz`, but outside every VRF — forwarding `N/A` on the device, no
  connected route. `$eth-dmz` joins the `default` VRF in `catalog/routers.yaml`.
  Membership compiles into REQ-2026-0803's router object, so the change is that
  request's and carries its own ticket (JIRA-9600); the classifier refused it
  under the route's original JIRA-9320. No rule names the `dmz` zone, so this
  permits no traffic.

### Added

- **`terraform/rebootstrap-account.sh` — moving to a new AWS account is one
  command, and rehearsable.** The account holding state is a time-limited
  subscription; its last expiry cost 17 blind days and a day of hand-run steps.
  The script creates the state bucket and CI role, re-points
  `AWS_OIDC_ROLE_ARN`, rewrites every backend, and rebuilds state with import
  blocks — stopping unless each plan adds and destroys nothing. `--rehearse`
  runs the rebuild against live SCM with empty scratch state and writes nothing
  real; it passed against all three roots on 2026-09-15, and failed as it should
  with one import removed.
- **`docs/changing-aws-account.md`** — the whole account move as ten steps,
  including the parts no script can do: the two tickets, the key pair,
  Marketplace, the vCPU quota, launching the VM and adopting its serial. Every
  command in it was run as written against the live account on 2026-09-15.
- **`fwgitops recover-state`** writes those import blocks from what Git
  declares, never from what SCM holds. Refuses (exit 2, nothing written) when a
  declared object is missing; skips a device root whose firewall is not
  registered, because that is a retirement.

### Fixed

- **Nightly enforcement was blind for 17 days, and nothing said so in words.**
  The AWS account holding Terraform state expired; from 2026-08-29 every
  drift-detect and remediate run failed on `Could not assume role with OIDC`.
  State, the CI role and the state bucket are rebuilt in the new account, and
  the 10 declared SCM resources are re-imported by `imports_recovery.tf` — state
  recovery of objects this pipeline created, not the adoption ADR-0011 forbids.
  Plan before apply: `0 to add, 0 to destroy`.

- **`device-sync` refused an empty inventory even when no firewall was
  declared**, and as the first step of drift-detect it skipped every rule, state
  and object detector behind it — so enforcement stayed blind after the AWS
  recovery. An empty inventory now passes only when `catalog/folders.yaml`
  declares no firewall; declared-but-missing, or an unreadable catalog, still
  fails closed.

- **`adopt-device` reported success over a catalog it had not changed.**
  Adopting the first firewall into a folder with none exited 0, printed the port
  map and "OK — scaffolded", and wrote nothing: it could rename a serial or
  update one already listed, never ADD one, and its entry regexes did not match
  an empty `devices: {}`. It now declares a first firewall, and checks its RESULT
  — a catalog that would leave the device undeclared exits 3, nothing written.

### Added

- **`fw-prod-edge-9340` (`007955000919340`)** — the replacement pilot firewall,
  in AWS account 475369997213 with **IMDSv2 required**. Registered and licensed
  on first boot; adopted from SCM under JIRA-9500, with three new interface
  intents (REQ-2026-0910/0911/0912) addressed to the IPs AWS assigned its ENIs.

### Changed

- **The pilot firewall `007955000902404` is retired.** It died with that account
  and left SCM when it was deleted from CSP. Removed from `catalog/folders.yaml`
  and `catalog/interfaces.yaml` on the precedent `007955000893662` set, with its
  device intents (REQ-2026-0801/0802/0805) and its Terraform root. `prod-edge`
  has no firewall until the replacement registers under its own serial; compile
  and `verify-catalog` both say so.
- **Tests no longer depend on which firewall is registered.** Device-scope tests
  borrowed the live one, whose serial has now changed five times — each a
  repo-wide rename through tests that were never about it, and one of which let
  a "should fail" case pass for the wrong reason. Retiring the only firewall
  failed 15 tests on a change that broke no behaviour. They now onboard a
  firewall into a copy of the real catalog (`tests/onboarded_catalog.py`); tests
  whose subject IS this repository's catalog and intents still read the real
  ones. Device-root coverage is kept by scaffolding a root with `scaffold-root`,
  the generator the next firewall will actually use.

## [3.0.0] - 2026-08-17

**Drift is remediated, not just reported.** Config no request authorised is now
deleted, and config Git declares is restored — unattended, nightly, with a record
at both ends.

### BREAKING — read before upgrading

- **Unauthorised config is DELETED automatically**, at 10:00 SGT, one hour after
  detection. Anything created by hand in SCM — an address, a rule, a copy of a
  managed rule — does not survive the day. This is the intended contract
  (ADR-0011), and it means **an emergency change made by hand now has a
  deadline**: raise and apply an AccessRequest before the run, or the fix is
  removed. The runbook states the deadline in local time beside the emergency
  procedure.

- **`fw-manual-action/v1` → `v2`** adds a REQUIRED `provenance` field
  (`workflow` | `reconstructed`), so anything consuming those records breaks
  until it handles it. A `reconstructed` record must also name what it was
  rebuilt from. Both existing records were migrated rather than grandfathered.

- **Managed rules are restored, not left drifted.** A rule edited, deleted or
  reordered in the console is put back by the next run. There is no longer a
  sanctioned way to change one outside the pipeline — use `spec.disabled` to
  switch a rule off, and the intent for anything else.

### Added

- **Three new drift classes** — `modified` (an authorised rule whose live config
  differs from Git), `missing` (a declared rule absent from SCM), `reordered`
  (managed rules out of deployment order). The tag engine could see none of
  them: it asks who owns a rule, never whether it still matches.
- **Object-level drift** (`fwgitops objects drift`) — addresses and services
  were invisible to every engine. Provenance is read live from SCM's own
  `snippet` marker, so there is no allowlist for anyone to edit.
- **Rule order is deployment order**, read from Git history. No manifest: an
  intent carries no position, so the order is a consequence rather than a
  choice.
- **`fwgitops remediate`** — deletes what Git does not declare. Dry run by
  default; `--apply` required to destroy anything.
- **`fw-violation/v1` records** — findings, not events. One record per violation
  identity, resolved rather than deleted, and a scope that was not read can
  never resolve its findings.
- **`spec.disabled`** on an AccessRequest, so a rule can be switched off through
  the pipeline instead of the console.
- **`default_log_forwarding`** per environment, so a rule that declares no log
  profile still DECLARES one and the field becomes enforceable.
- `disabled` and the threat-inspection profile are now compared, having produced
  a red run and no record naming the rule.

### Fixed

- **Every evidence bundle claimed `compiler_version: "1.0.0"`** while the tool
  was 2.3.0 — the constant was hardcoded beside the real one. The package now
  reads its own metadata.
- **A duplicated managed rule passed as clean.** The check tested the tag's
  request against the declared set and never the object's own name, so a console
  copy inheriting both tags was invisible while free to carry any contents.
- **One night, one alert.** Each detector exited on its first finding, skipping
  every check below it — so the night with the most drift reported the least.
- **A deleted rule is no longer also reported as a reorder** — every rule after
  the gap shifted index, blaming five rules nobody had touched.
- A correct rulebase is no longer written to, or recorded: the moves were issued
  unconditionally, filing a false remediation record on every apply.
- Terraform now waits for the state lock rather than failing on it. Remediation
  was racing the `terraform plan` of its own evidence pull request.


### Fixed — the other three guides carried the same two gaps

A pass over `requesting-rules.md`, `building-a-folder.md` and `provisioning.md`
after the rebuild retest, for the findings that were not specific to deletion.

**The deployment gate is a second approval and nothing said so.** Every guide
walked the reader through approving the *pull request*, then described HIGH
changes as "held for an explicit approval step" without saying that this is a
different approval, on a different page, that merging does not release. It has
no timeout: an un-approved run waits indefinitely, the firewall never gets the
change, and from the merged pull request it looks finished. All three now name
the button, the page, and the `pending_deployments` check that says whether an
approval actually registered.

**"Green ✅ = deployed" was not true.** A green run means Strata Cloud Manager
accepted the change; the device follows seconds to minutes later. The requester
guide now says what green does and does not prove, and adds the third case a
first-timer will actually hit — a run still yellow after several minutes is
usually waiting for the approval above, not running slowly.

Both facts are pinned across every guide that can strand a run, rather than in
the one they were noticed in.

**`adopt-device --ticket` is required with `--replacing`**, and neither guide
that shows the command mentioned it. Without it the adoption writes a pull
request that cannot merge, failing a gate its own edit triggered.

### Added — `removing-things.md`, a removal guide for people who do not know this system

The runbook's removal section was written by someone who already knew the
answers. It opened with which dates it broke on, said "delete the intent file"
without saying how to find which file, and explained the risk grades in terms of
`classify_removal`, `NON_ZERO_REFS` and device-scope overrides. Everything in it
was true and none of it was usable by a newcomer.

The new guide walks the whole operation as it was actually performed on
2026-08-12 — four real removals on a real firewall — and quotes that run's real
output. It starts by finding the file (`fwgitops where`, which the runbook never
mentioned, though it prints the exact path), and ends by confirming the change
reached the hardware.

It leads on the three things that cost time on the day rather than the three
that are most interesting:

- **Approving the pull request does not release the deployment.** The gate is on
  the *run* page, and a run stuck there looks finished from the PR. This cost
  twenty minutes on 2026-08-12. The guide gives the one-line check that says
  whether an approval actually registered.
- **An unapproved HIGH removal waits forever** — no timeout, no reminder, and
  the firewall quietly keeps running the thing you believe you deleted.
- **The `Removes:` trailer must be in the PR body**, because squash merge
  discards commit messages.

Grades are DERIVED from `classify_removal` in the test rather than restated. A
beginner's guide is where a wrong tier does the most damage, since its reader
has no way to notice.

### Fixed — two stale claims in the runbook's per-kind removal table

The table still said a zone delete is refused while *anything* references it,
and that a removed route black-holes traffic "~40s" after the push. Both were
corrected elsewhere earlier the same day and missed here: only a **rule**
refuses the delete, and the lag is seconds to minutes.

### Fixed — three claims the rebuild retest measured and found wrong

All three were found by deleting real objects from a real firewall on
2026-08-12, and all three failed in the direction that reassures.

**Zones are not derived from your addresses, and nobody said so.** A request for
`10.100.3.40/32 → 10.100.1.60/32` was created as `local → internet` — the zone
pair configured for the environment — while the destination sat on an interface
in `dmz`. It compiled, applied, pushed and went green, and it cannot match the
traffic it was asked for. Per-IP zone inference is Phase 2; until it lands, the
only control is disclosure, so both requester-facing surfaces now carry it: the
guide, and the Issue Form, whose whole promise is that a requester needs no
PAN-OS knowledge and therefore cannot be assumed to read the guide.

**A zone bound only to an interface deletes without complaint.** The
`zone_removed` reason led with "SCM refuses the delete while a rule still
references it". A rule does produce that 409 — but the binding in the way was an
interface, and SCM removed the zone in two seconds and reported success, leaving
ethernet1/3 addressed, unzoned, and dropping traffic. The reason text now leads
with the quiet outcome and keeps the loud one as the exception.

**The push-to-device lag was one sample presented as a number.** "About 40
seconds", measured once on 2026-08-06, is now a table of three runs — and the
third, taken while restoring the Day-1 chain an hour after the first two, took
**between 1 m 20 s and 3 m 25 s**, which is why the guidance reads "seconds to
minutes" rather than "tens of seconds". An operator who polls for a minute and
concludes the push failed would dispatch a fix for a change still in flight,
which is how a duplicate or a silent deletion gets made. Originally a table of
two runs — the second
bounded only to between 9 s and 48 s, because the SSH poll left a 39-second gap.
The test pinned the literal string "40 seconds", so re-measuring it more
honestly FAILED the suite; the pin now anchors on the claim ("a successful push
does not mean the device has the change") rather than the figure.

### Fixed — the runbook claimed every removal is HIGH

It is not, and the difference matters in the direction that hurts.

Measured on the rebuild retest: removing an `allow` rule classified **LOW** and
auto-applied with no hold. That is what `classify_removal` intends — withdrawing
access can break what depended on it, but it opens nothing. Only a removal that
can INCREASE effective access (a `deny` rule, a route, a zone, an interface)
is HIGH.

The runbook said "expect HIGH" for all of them. An operator who had been told to
expect a reviewer, and who therefore read a green run as evidence that a human
had seen the change, would have been wrong. Replaced with a per-kind table whose
tiers the test suite DERIVES from the classifier, so the prose cannot drift from
the code again.

### Fixed — a documentation guard was enforced against deployed state

Removing the last `ZoneRequest` — the operation ADR-0008 exists to define — broke
three tests and produced an unmergeable pull request. "This repo demonstrates
every registered kind" is a property of the repository, not of the firewall;
it now lives on permanent `*.example.yaml` fixtures that the real validator
loads. The 2026-08-08 evidence regression the old assertion was written for is
still caught, verified by reintroducing it.

### Fixed — `adopt-device` re-tickets the intents it changes

Found by using it. The command wrote twenty-two files correctly and produced a
pull request that **could not merge**, failing the stale-ticket gate its own edit
had triggered.

A `spec` that changed while `metadata.ticket` did not is rejected — the evidence
bundle would otherwise name the request that authorised the *previous* version.
A replacement changes `spec.device` on every device-scoped intent, so an adoption
trips that gate on every file it touches.

`--ticket` supplies the authorisation, and moves `requested` with it. Optional,
because an adoption that replaces nothing changes no `spec` and needs no new
ticket — re-writing one there would credit a change that did not happen.

Automating the edit and leaving the authorisation was half an answer.

## [2.3.0] — 2026-08-12

`adopt-device` finishes what v2.2.0 started. Adopting a firewall was seventeen
hand edits; it is now one command and one deliberate confirmation.

**Highlights**

- The new Terraform root is **scaffolded**, the old one **removed** — including
  the gitignored files `git rm` leaves behind, which is why the directory
  survived a "complete" replacement before.
- The serial is **followed through `tests/` and the guides**: seventy-six
  references across seventeen files here. They change no behaviour and break CI
  anyway.
- `--prune-state` opts in to deleting the replaced device's Terraform state.

### Upgrading

**`adopt-device` now writes more than it did.** In v2.2.0 it touched the catalogs
and the intents; it now also creates and removes Terraform roots and rewrites
files under `tests/` and `docs/`. If you scripted it expecting catalogs only,
run `--check` first — it prints every path, including the roots.

**Nothing else changes.** `--prune-state` is opt-in and off by default, both
schemas are untouched, and no exit code moved.

> **On the version.** MINOR under the scope recorded in 2.1.0: a new flag and a
> command that does more, with nothing removed and no schema touched. The
> behaviour change is real, which is why it is under Upgrading rather than in a
> footnote.


### Changed — `adopt-device` finishes the job: four of the five manual steps are gone

v2.2.0 shipped it covering the catalogs and the intents, and printing the rest.
The rest is now done:

- **the new Terraform root** is scaffolded (asking first, because `scaffold-root`
  refuses an existing root on purpose — `main.tf` is written once)
- **the old root is removed**, including the gitignored files `git rm` leaves
  behind, which is why the directory survived a "complete" replacement before
- **the serial is followed through `tests/` and the guides** — seventy-six
  references across seventeen files on this deployment. They change no behaviour
  and break CI anyway, so an operator who did everything right still opened a
  pull request that could not merge

**`docs/adr/` and `evidence/` are never rewritten.** An ADR records a decision
made at a time; an evidence bundle records a change that really happened on a
firewall that really existed. A rebuild does not un-happen either, and this is
the exclusion most likely to be lost to a well-meaning "follow the serial
everywhere", so it is asserted rather than commented.

**Deleting the old Terraform state stays manual, deliberately.** It is
irreversible and *remote* — the difference between a command editing your
repository and a command reaching into your cloud account to destroy a record.
`--prune-state` opts in; without it the command prints the one-liner. The bucket
is read from a root's `backend.hcl` rather than guessed, and an unreadable
backend warns instead of deleting from somewhere plausible.

Fixing this also found a bug in the first version: the root work sat behind the
"nothing to change" early return, so a device whose catalog already matched was
left without a Terraform root. The two are independent now.

Four mutations, all caught. Five doc pins fired on the rewrite — one of them
asserted the *opposite* of the new behaviour, and was inverted rather than
deleted, because a stale pin quietly passing is how a guide starts contradicting
its tool.

## [2.2.0] — 2026-08-12

The release an operator walked, found twelve gaps in, and one command replaced.

**Highlights**

- **`fwgitops adopt-device`** — adopting a firewall was seventeen hand edits, each
  transcribing something SCM already knew. Now it reads them.
- **A file name that disagrees with `metadata.id` is rejected.** One did, live:
  the rule deployed under an id nobody would guess from the filename, and
  `fwgitops where` could not find it.
- **The evidence pull request merges itself.** An audit record waiting on a click
  is not in the source of truth.
- **The guides form a path.** Provisioning hands off to the repo re-point, which
  hands off to Day-1, which hands off to requesting a rule — each naming the next
  section and step.

### Upgrading

**One new rejection.** `compile`, `classify` and `evidence` now refuse an intent
whose file name disagrees with `metadata.id`. A repository carrying one goes from
green to exit 2 — deliberately, because the id is what names the rule in SCM and
the evidence file while the file name is what a human searches, and a mismatch
means the rule is unfindable by the id a reader would type.

```sh
fwgitops compile intent --check     # names the file and both ids
```

Rename the file to match the id if the rule is already deployed under it;
otherwise change the id. `*.example.*` files are skipped as before.

**Nothing else requires action.** `adopt-device` is additive, the evidence
auto-merge needs `allow_auto_merge` on the repository (enabled here), and the
4-vCPU instance default only affects a firewall you rebuild.

> **On the version.** MINOR under the scope recorded in 2.1.0: semver covers the
> `fwgitops` CLI, `fw-intent/v1`, `fw-evidence/v2`, the Terraform interface and
> the catalog formats. Both schemas are unchanged and nothing was removed. The
> new rejection is a stricter *validation* of input that was already producing a
> wrong result — a bug fix with a sharp edge, documented above rather than
> discovered.


### Changed — the guides use `adopt-device` instead of walking you through the edits

Shipping the command and leaving the procedure would give the repository two
answers to one question, and the guide is the one people follow.

`operator-runbook.md` § Replacing a firewall: steps 4-5 are now one command, with
what it writes folded into a collapsible block for anyone who wants to read the
diff first. The facts those steps carried are kept — why `display_name` matters,
why `create_in` and the port map must move together, why only `InterfaceRequest`
names a serial — because they explain what the command is doing rather than
merely instructing.

Step 6 is unchanged and now says explicitly that `adopt-device` **prints** the
Terraform steps rather than running them: destroying a root and its state is not
something a command should do on someone's behalf.

`provisioning.md` and `building-a-folder.md` point at it too — the handoff and
the pre-flight serial check are where a reader meets the problem.

Three doc pins fired on the rewrite, which is what they are for: two facts had
been reworded and one moved. All three survive, re-anchored on the new text.

### Added — `fwgitops adopt-device`, because seventeen hand edits is a typo waiting

Adopting a firewall — first build or replacement — was seventeen manual edits
across two catalogs, three intents, a directory name and a Terraform root. The
operator who walked it: *"too many manual task to edit i.e. folders, device scope
and rules which is prone to error and typo."*

Every one of those edits transcribed something **SCM already knew** — the folder,
the display name, and the physical port behind each interface role. They are now
read:

```
$ fwgitops adopt-device 007955000901881 --folder prod-edge --check
SCM says: 007955000901881 in 'prod-edge', display name 'fw-prod-edge-1881'
  dmz        -> ethernet1/3
  internet   -> ethernet1/2
  local      -> ethernet1/1
nothing to change — the repository already matches SCM
```

**It closes a gap as well as saving typing.** Nothing compared
`catalog/interfaces.yaml` to the live tenant, so a wrong port configured the
wrong interface with no error at any stage. A value read from SCM cannot
disagree with SCM — and re-running against the *same* serial is how a drifted
catalog gets corrected.

**The split is the design.** Which logical roles exist is the repository's to
declare; the port each resolves to is SCM's to say.

**It refuses rather than guesses:** a device SCM has not placed, a device in a
different folder (exit 3, naming the folder it actually found), and a role whose
variable SCM cannot resolve — reported unmapped, because a role with no port is
not a role with a default port.

**It edits YAML as text**, deliberately. `catalog/interfaces.yaml` is mostly
comments explaining which ENI sits behind which port and why a role is
site-specific; round-tripping it through a parser would delete all of it.

Verified live against the pilot, including both refusals and the no-op. The first
live run found a bug the unit tests had not: a matching catalog still reported a
file to write, because the entry regex swallowed the newline and the edit was
deleting two blank lines. A tool that silently reformats what it edits is one
people stop trusting.

Not automatic, and it says so: scaffolding the Terraform root, removing the old
one, and following the serial into `tests/` and the guides are printed as next
steps.


### Changed — the evidence pull request merges itself

An audit record that waits for a click is not in the source of truth. One sat
open for a day before an operator asked why, and nothing in it is a judgement
call: the diff is machine-written JSON recording an apply that **already
happened**, and a human "reviewing" sha256 hashes is not reviewing anything.
Meanwhile the record the committed bundle exists to preserve is outside `main` —
the artifact-with-a-TTL problem in a new shape.

`--auto` rather than a plain merge, so it **bypasses nothing**: the required
checks still gate it and the ruleset still applies. A conflict — two runs
disagreeing about one bundle — blocks the merge and leaves the PR for a human,
which is what that case has always deserved. If auto-merge cannot be enabled the
run warns rather than leaving the PR quietly open.

Requires `allow_auto_merge` on the repository, now enabled.


### Fixed — a file name that disagrees with `metadata.id` is now rejected

Found live 2026-08-11. `intent/prod/payments/REQ-2026-0813.yaml` declared
`id: REQ-2026-0812`, and **nothing rejected it** — it compiled, tiered LOW,
auto-applied and pushed as `job=204`.

The id is the identity everywhere downstream: it names the rule in SCM, it is the
evidence path (`evidence/prod-edge/REQ-2026-0812.json`), and it is what
`fwgitops where` searches. The file name is what a human looks under. So the rule
was deployed under an id nobody would guess from the file, and
`fwgitops where REQ-2026-0813` — the id a reader would type, having read the
filename — returned nothing. The incident-response command could not find a rule
this repository had authorised.

Two files could also claim one id, the second silently overwriting the first's
evidence.

Checked in **all three** load loops — compile, classify, and the shared path
behind evidence and drift — with a test that asserts the pattern in the source
rather than exercising three commands and hoping there is no fourth. Fixing one
call site and leaving another has been this project's most repeated defect.

The live file is renamed to `REQ-2026-0812.yaml`, following the deployed id
rather than the other way round: the rule exists in SCM under that name and its
evidence bundle is already on `main`. Renaming the file changes no compiled
output, so the next apply is a no-op.

**Fixture churn was the real cost.** Around fifty test fixtures wrote intents
under short names (`A.yaml` holding `id: REQ-1`) — a state the product now
forbids. They derive the name from the body instead. A fixture that constructs
an impossible state has stopped modelling the system.


### Changed — the pilot drops to 4 vCPU, and the reason is the interface naming

`m5.xlarge`, 4 vCPU, 4 ENIs. The 16-vCPU instance was never about CPU: an ENI
must sit at the matching device index for a VM-Series interface to exist, and
`$eth-internet` / `$eth-local` resolved to `ethernet1/3` and `ethernet1/4` —
index 4 forces a fifth ENI, and a fifth ENI forces 16 vCPU.

Checked rather than recalled: **every** 4-vCPU instance type in
`ap-southeast-1` caps at 4 ENIs — m5, c5, r8i, x2iedn, t3, z1d. There is no
4-vCPU escape hatch, so the ceiling is mgmt plus three dataplane interfaces.
That is exactly what this deployment uses.

The saving is paid twice over: the EC2 delta, and a licence tier that auto-scaled
`VM-SERIES-4 → VM-SERIES-16` with the instance (verified 2026-08-03) and drew
roughly 4x the credits. **Whether it scales back down is unverified** — only the
upward move was observed — so the rationale now carries the command to check it
after a downsize rather than an assumption.

`firewall.tf` drops the spare ENI that existed only to bridge the gap up to
indexes 3 and 4; the three roles now sit contiguously at 1, 2 and 3.

**This cannot be applied before the SCM change it depends on.** `$eth-local` and
`$eth-internet` are defaults inherited from `ngfw-shared` — this platform does
not own them, and `catalog/interfaces.yaml` only mirrors them. Building this
layout against the old defaults gives you zones bound to ports with no ENI
behind them.

### Fixed — the guides now form a path a new operator can walk

Four guides existed and none of them handed off. Someone starting from nothing
had to already know that `provisioning.md` stands a firewall up and configures
*nothing*, and that `building-a-folder.md` is where the interfaces, zones and
routes come from. That is knowledge you only have if you already did it.

`provisioning.md` also opened by describing Day-1 GitOps as a **v2.0 target**.
It has been built and proven on hardware since v2.0.0 — the banner told a new
reader the opposite of the truth, which is the failure mode this project keeps
removing from its own code.

Now: README shows the chain, each guide names the next, and a rebuild is diverted
up front to the procedure that sequences it rather than starting at step 1 and
discovering the ordering the hard way.

**Sizing moved into the prerequisites, where it can still be acted on.** The
licence tier follows the INSTANCE and is fixed at first registration, so a
deployment profile sized for 4 vCPU still licenses at `VM-SERIES-16` against a
16-vCPU instance — silently, and billing that way from boot. The guide now states
it before `terraform apply` and reads the tier back in the verification step,
which is the last moment it is cheap to catch.

### Fixed — `terraform destroy` had no troubleshooting for the way it actually fails

Found by following the guide, not by reading it. `terraform destroy` failed with
`DependencyViolation` deleting the VPC, and `provisioning.md` had nothing for it.

The cause is worth knowing by name: **Cortex Xpanse Active Response creates its
own security group** — a narrowed copy of the mgmt group, described as *"copied
from rule … by Xpanse Active Response module"*. It remediated the exposed
management plane by making that copy, which Terraform never sees. So `destroy`
deleted its own group, left the copy behind, and a non-default security group
blocks `DeleteVpc`.

The guide now has the enumeration commands for every VPC dependency, the
mechanism, and the reason to read the group before deleting it: a security tool
making live changes to this VPC is a fact about the environment rather than a
stuck resource, and the `/32`s in that group may be the only place an operator IP
is written down. One of them was — the address previously logged as a stale
allow-list entry turned out to be part of Xpanse's remediation.

### Fixed — the install step never said where to run it

Found by following the guide. `pip install -e .` was correct read top-to-bottom
and wrong the moment the reader was anywhere else — and `provisioning.md` sends
you into `provisioning/aws-vmseries-pilot/` for the Terraform steps.

A venv created there is a perfectly valid venv. `pip install -e .` then fails
because no `pyproject.toml` sits beside it, and **the error talks about arguments
rather than about location**, so there is no path from the message to the cause.

The install block now states that it runs from the repository root, says the
trailing `.` is the argument, and tells a reader who is already set up to
reactivate rather than reinstall — the venv survives `cd`, so one is all anyone
needs. Two troubleshooting rows added for the exact errors.

### Fixed — the provisioning steps only worked the first time

Found by following the guide. Step 1 is `cp terraform.tfvars.example
terraform.tfvars`, which is first-time setup. On a **rebuild** that file already
holds your values, so the instruction either erases them or gets skipped — and
nothing then tells the reader which fields do not survive a rebuild.

The registration PIN is the one that bites. Time-limited, single-use, written
into the S3 bootstrap package and read **once at first boot**. Expire it and the
firewall comes up, licenses correctly, and never appears in SCM
(`device-certificate-status: None`). Nothing fails loudly; you wait for a device
that is never coming.

The copy step is now marked first-time-only, and a rebuild branch lists every
field that needs refreshing and when — including generating the PIN
*immediately before* `terraform apply` rather than at the start of teardown,
which is how the window gets burned.

Same shape as the install-location fix above: correct read linearly the first
time, silent on the second pass. That is the failure mode of a guide written by
someone who has only ever done it once.

### Fixed — `onboard` was printed without saying what it does

Asked by the operator walking the guide: the command appeared with a bare
comment, *"verifies placement + sets a friendly display name"*. That does not say
it is a **gate**, what exit 3 means, or why a display name would matter.

It also misleads by name. **`onboard` does not onboard the firewall** — the
device registers itself on first boot and the serial-number onboarding rule
places it. This command finalises and verifies:

- **Bounded placement poll, fails closed.** It waits until SCM reports `<serial>`
  in `--folder`, and raises if it never does. Auto-placement is asynchronous and
  silent, so without this a mismatched onboarding-rule regex surfaces much later
  as a confusing Day-1 failure.
- **Sets the display name**, which exists so a re-onboard is *detectable*: a
  re-registration resets it to `PA-VM`, `verify-catalog` compares it, and a
  reverted name is the symptom that device-scope config was silently wiped
  (2026-08-05).

Placement is confirmed before the name is set — naming a device that is not where
you think it is puts a confident label on the wrong thing.

### Fixed — the repo re-point was only findable under "Replacing a firewall"

Raised by the operator mid-rebuild: *"I don't understand why you want to replace
firewall now. I haven't even done the additional day 1 provisioning."*

Fair, and the doc caused it. The repo-side steps — update the serial in four
places — lived only under a heading called **Replacing a firewall**, which reads
as a destructive restart to someone who has just *built* one. They are not a
replacement. They are the bridge between `provisioning.md` and
`building-a-folder.md`, and they apply to a first build exactly as much as to a
rebuild.

The ordering is not arbitrary either, and neither page said why: an
`InterfaceRequest` names its firewall **by serial**, so the Day-1 chain targets a
device that does not exist until the repo is pointed at the real one.

Now the runbook says up front that steps 4-8 apply either way and that nothing is
destroyed, and `building-a-folder.md` opens by checking the serial — because a
reader arrives from either direction, and skipping it fails silently: an intent
naming a stale serial compiles clean and dies at apply.

### Fixed — three corrections found by an operator walking the rebuild

**The serial IS validated, and the runbook said it was not.** `compile` rejects
an intent naming a firewall the catalog does not declare, with the file, the
field and the fix — demonstrated 2026-08-10 by doing step 4 and pausing before
step 5. The docs claimed a stale serial "compiles clean". Overstating a gap
teaches a reader to distrust checks that work, so the claim is now narrowed to
what is genuinely unchecked: the interface **port map** against SCM's real
`default_value`.

**Step 4 named the `devices:` block but not `display_name`.** The obvious edit is
the serial key, which leaves the name pointing at the old firewall.
`verify-catalog` catches it, but reports it in the language of the *dangerous*
reading — a mismatched name usually means a re-onboard silently wiped
device-scope config. The check cannot tell which side moved, and the runbook now
says so, or an operator meets an alarming note for a benign cause and learns to
wave the check away.

**Step 5 did not say which kinds carry a serial.** Only `InterfaceRequest` does:
an interface address belongs to one firewall, while zones and routes are folder
policy every firewall inherits. Three of the five files in that directory change
and two must not.

### Fixed — the replacement procedure stopped short of what a rebuild touches

Found by finishing steps 4-6 and getting eight red tests. The serial is not only
in the catalog, the intents and a Terraform root: **around a dozen test files
carry it**, some as fixtures and some asserting against the real tree, and so do
the live guides — `building-a-folder.md` is pinned by a test that its examples
still match the real intent files, so a stale serial there is a red build rather
than a cosmetic wart.

`git rm -r terraform/device-<old>` is also half the cleanup. It removes TRACKED
files and leaves `.terraform/`, `backend.hcl` and stray `*.tfplan` behind, so the
old root survives on disk and `apply-order` still sees it. The old state object
lingers in the backend describing a firewall that no longer exists.

`docs/adr/` is now explicitly excluded. An ADR records a decision made at a time;
rewriting it is revisionism, the same reason the old evidence bundles stay.

The step also names the fix it wants: a test needing the live serial should READ
it from `catalog/folders.yaml` rather than hard-code it, so a rebuild churns one
file instead of a dozen.

### Added — how to replace a firewall

A new serial is threaded through the catalog, the Day-1 intents, a Terraform
root and the evidence tree, and **nothing in CI catches a half-done
replacement**: an intent naming a stale serial compiles clean.

`operator-runbook.md` now has the ordered procedure, including the two steps that
are outside this repository (deactivate the licence before destroying the
instance; re-point the inherited SCM defaults while the firewall is down) and the
one that is a judgement call — old evidence bundles stay, because they are the
record of changes that really happened on a firewall that really existed.

**Known gap, stated where it matters:** `verify-catalog` checks the folder
hierarchy and does not compare the interface port map against SCM. Nothing else
does either, so a catalog disagreeing with the real `default_value` writes the
wrong port with no error at any stage.

### Fixed — `is_first_push_done` was documented as blocking a push. It does not.

`devicesync.py` claimed SCM refuses an ADMIN-SCOPED push while the flag is
false, and the runbook told operators their first apply on a new firewall "may be
refused" and to reach for `--all-admins`.

**Measured 2026-08-11 and it is wrong.** A freshly provisioned firewall
(`007955000901881`) reporting `is_first_push_done: false` took the pipeline's
normal admin-scoped push first time — device-scope job 202, three interfaces
committed and verified on the device. Earlier admin-scoped pushes on this tenant
had also succeeded with the flag false.

The claim was never measured; it was an inference sitting in a comment, and it
propagated into a runbook entry and a test docstring. A warning for a failure
that never arrives trains an operator to skip warnings — and this one pointed at
`--all-admins`, which commits everything staged in a scope.

The flag is still reported, because SCM exposes it and an operator will see it.
The authoritative signal remains the version comparison beside it.

## [2.1.1] — 2026-08-10

### Correction — the client id was not a credential, and v2.1.0 over-called it

v2.1.0 shipped a commit and a PR describing the service-account identity in the
docs as a **security finding**. It was not. Authentication needs
`SCM_CLIENT_SECRET`, which was never exposed; the identity and the tenant id are
account identifiers.

**The v2.1.0 entry below is left as published.** Editing it would hide that the
release over-called something, which is the same mistake in the other direction
and exactly what was done for v2.0.0's false auto-apply claim.

There were two real problems underneath the wrong label, and both are fixed:

- **The repo asserted both positions at once.** `redact.py` stripped values that
  the docs and six test files printed. It now states one position: the id and
  tenant are identifiers, not secrets. `redact.py` keeps stripping them from
  published CI artifacts as defence in depth, which costs nothing.
- **The examples worked for exactly one tenant**, which makes a runbook useless
  to anyone else. Docs use placeholders and prompts; fixtures use
  `svc@example.iam.panserviceaccount.com` and an all-zero tenant.

A test keeps fixtures fake, asserted **positively** — blacklisting the old value
would mean writing it back into the repository to check for it. Any
service-account identity in a fixture must use the reserved `example.` domain,
and any tenant id must not be plausible as a real one.

**No rotation is needed** and none was performed.

## [2.1.0] — 2026-08-10

The release that made the approval model real, gave app teams a way in, and
found seven defects by running things that had only ever been tested.

**Highlights**

- **A requester can open an issue instead of writing YAML.** Fill in a form, get
  a pull request — validated, tiered, reviewed like anything else.
- **`main` takes no direct push, from anyone, including the pipeline.** A push to
  `main` is what triggers an apply, so this is the difference between a reviewed
  change and a claimed one.
- **The evidence bundle finally says whether the change reached SCM.** Every
  bundle ever written recorded `"push": null`.
- **The risk tier picks the approver.** LOW applies unattended; HIGH and
  CRITICAL wait for a human. Verified in both directions on a live firewall.

### Upgrading

Three things need doing once, and the pipeline degrades quietly without them.

1. **Create the ruleset on `main`** — required checks `pytest` and
   `compile-and-plan`, no bypass actors. `docs/GITHUB-SETUP.md` has the payload
   and the way to test it in the direction that should fail.
2. **Create `AUTOMATION_PR_TOKEN`** — a fine-grained PAT, contents +
   pull-requests write, this repo only. **Not `Issues`.** Without it, PRs the
   pipeline opens have their checks held for manual approval and evidence stops
   landing on its own; the run warns, nothing pages you. See
   `docs/automation-token.md`.
3. **`max_auto_tier` is gone.** `gh workflow run apply.yml -f max_auto_tier=…`
   now fails with "Unexpected inputs provided" — drop the flag. The tier is
   computed from the changeset; the input asked a human to restate it, which is
   two sources of truth for one fact.

> **On the version number.** Point 3 removes an input that existed in the v2.0.0
> tag, and a strict reading of this project's semver rule makes that MAJOR. It is
> released as MINOR under a scope decision made here: **semver covers the
> `fwgitops` CLI, the `fw-intent/v1` and `fw-evidence/v2` schemas, the Terraform
> module interface and the catalog formats — not the internals of
> `.github/workflows/**`.** Under that scope this release only adds CLI flags and
> changes no schema. The exception is written down rather than taken quietly,
> because taking it quietly is the defect this project exists to remove.


### Fixed — the PAT authors the pull request; it does not comment

Verified live on #142, which is how this surfaced. The PAT worked exactly as
intended — the intake PR was authored by a user account and **both required
checks ran unattended**, the first time today that happened. Then the run died
on `Resource not accessible by personal access token (addComment)`, leaving the
requester with an open PR and no word about it.

`AUTOMATION_PR_TOKEN` exists for one thing: authoring the PR so GitHub runs its
checks. The scopes for that are contents + pull-requests. Commenting would drag
`issues: write` onto a long-lived credential to save a variable, when the run's
own default token already holds it for the life of the run — so every
`gh issue comment` now runs under `DEFAULT_TOKEN`.


### Fixed — a bot-opened pull request could never merge

`apply.yml` and `intake.yml` both open pull requests, and both used the default
`GITHUB_TOKEN`. GitHub documents the consequence: a `pull_request` opened by a
workflow using that token "creates runs in an **approval-required** state". With
`pytest` and `compile-and-plan` required on `main`, those checks never start and
the PR can never merge.

Hit four times on 2026-08-10 (#123, #134, #137, #140), each needing a human to
approve the checks first. For evidence that is an audit record waiting on a
click — the artifact-with-a-TTL problem in another form. For intake it is a
requester's change sitting there looking unvalidated.

**No repository setting lifts it.** It is deliberate recursion protection, not a
policy knob: loosening `fork-pr-contributor-approval` did nothing, and the bot
never ages out — three of its PRs had merged when the fourth was still held.

Both workflows now use `AUTOMATION_PR_TOKEN` (a fine-grained PAT, contents +
pull-requests write, this repo only) for the branch push and `gh pr create`, so
the PR is authored by a user account and its checks run. It bypasses nothing:
the ruleset still applies, and the `firewall-apply` reviewer is untouched.

**The fallback to `github.token` announces itself.** Without the secret the
pipeline still works and just needs the click again — which is precisely how
this defect would return unnoticed when the token expires. A secret that expires
is a certainty rather than a risk, so the degradation warns in the run that
suffers it, and a test asserts the warning cannot be tidied away.

Setup and rotation: `docs/automation-token.md`.


### Security — the push record must not carry `SCM_CLIENT_ID`

Caught on the first live run of the change above, before it reached `main`.

`fwgitops push` scopes its commit to `SCM_CLIENT_ID` by default, and
`PushResult.to_evidence()` emitted that identity verbatim. Harmless while
nothing consumed the result — and the moment the evidence bundle started
carrying the push, it was **committed in plaintext to a public repository**.
`.github/scripts/redact.py` lists `SCM_CLIENT_ID` precisely so it never reaches
a published artifact; the new code walked straight past it.

The evidence shape now carries `admin_count` and `all_admins` instead. That
keeps the fact the audit actually needs — was the commit scoped to our own
staged changes, or break-glass over the whole candidate — and discloses no
identity. A digest was considered and rejected: an account name in a known
format is low-entropy enough to confirm by guessing, so hashing it would look
like protection without being any.

`evidence` projects each record through an **allow-list** rather than replaying
it. `push --record` writes no identity, but "the producer is careful" is not a
property of the consumer, and this consumer is the last step before a public
commit.

Exposure: one evidence branch, pushed to a public repo and deleted unmerged
about four minutes later. No bundle on `main` ever carried it.


### Fixed — the evidence bundle now says whether the change reached SCM

**Every bundle ever written recorded `"push": null`.** The field, the
`PushResult` and its `to_evidence()` all existed. Nothing ever passed one.

So the audit record proved a change was applied to Terraform state and said
nothing about whether it reached SCM — the step that can silently not happen.
`devicesync.py` documents applied-but-unpushed as a real state, and on
2026-08-09 a run left the ICMP rule uncommitted at config version 77 while its
bundle read `applied`. A record that cannot distinguish "live on the firewall"
from "staged and abandoned" is not evidence of the change.

`fwgitops push --record FILE` writes the outcome; `fwgitops evidence
--push-record FILE` (repeatable, one per scope) reads them back and attaches
each to the bundles in its scope. Tombstones carry it too — `removed` is
documented as meeting the same bar as `applied`, so a destroy has to name the
push that delivered it.

**Keyed by Terraform root directory, not by the SCM address.** `PushResult.
folder` is a bare serial for a device while evidence groups by
`device-<serial>`; keying on the address would have attached nothing to any
device-scoped change, silently. A folder-scoped test cannot catch that — there
the two strings are identical — so the test uses a device.

An unreadable record **fails the run** rather than recording no push: "nothing
was pushed" and "the record could not be read" produce the same `null`, and that
is the one distinction this field exists to make. A run given no records at all
says so, for the same reason `--baseline`'s absence is announced.


### Fixed — `--max-tier` printed two lines when the changeset had a removal

`--max-tier` exists so a workflow can do `tier=$(fwgitops classify ...)` and
route on the answer. Every per-change line goes to a buffer nobody reads —
**except the `REMOVED` line, which went to stdout**. So a changeset containing a
removal returned two lines, and `echo "tier=$tier" >> $GITHUB_OUTPUT` failed with
`Invalid format 'HIGH'`.

The comment four lines below the bug already promised "the highest tier in the
changeset, and nothing else on stdout". The code had said otherwise for exactly
one operation since the flag was written.

Only a removal reveals it, which is why three earlier applies were fine: the
machine-readable contract was broken for the one operation nobody had run yet.
The test asserts the **parse** — one line, and that line is a tier — because
`"HIGH" in output` would have passed the entire time.


### Fixed — no removal could be applied at all

`REQ-2026-121` was the first rule removed since tier routing landed, and it did
not apply. The `classify` job called `fwgitops classify --max-tier` **without
`--change-message`**, so it could not see the `Removes:` trailer that authorises
a deletion; `classify` exited 2, the job failed, `apply` was skipped.

A removal authorises itself in the commit message — there is nowhere else to put
it, because the change IS the deletion of the file. The evidence step three
hundred lines below had always passed `--change-message`. The tier step, added
with routing, never inherited it.

**A full test suite could not see this**, because nothing had removed a rule
since the routing was written. Both guards are mutation-tested, and one asserts
the tier step and the evidence step derive the authorising text the same way —
a removal that tiers under one message and is evidenced under another would put
a different ticket in the audit record than the one the gate saw.


### Changed — `main` takes no direct push, including from the pipeline

A push to `main` is what triggers an apply. While `main` was directly writable,
this project's central claim — that a change to a firewall is reviewed — did not
hold, and the pipeline itself was the loudest exception: `apply.yml` committed
its evidence bundles straight to `main`.

Closing it means a repository ruleset with **no bypass actors**. On a user-owned
repository the `github-actions` app cannot be one at all (`422: must be part of
the ruleset source or owner organization`), so there is no version of this where
the workflow is excepted. It stops pushing instead: the bundles now reach `main`
through a pull request, one branch per run.

That also removes the rebase-and-retry loop, which existed only to survive two
runs racing for `main`. Two runs that genuinely disagree about the same bundle
now surface as a PR conflict — visible, resolved by a human, which is what that
case always deserved.

**`compile-and-plan` lost its `paths:` filter**, and that is not incidental. It
is a REQUIRED status check, and GitHub treats a required check that never runs
as pending forever — so an evidence PR, touching only `evidence/`, could never
have merged. A required check behind a paths filter is a class of pull request
that is unmergeable by construction.

The cost is real and recorded so nobody optimises it away: evidence lands minutes
after the change it records rather than in the same push, and each apply leaves a
small PR to merge.


### Fixed — the intake no longer hides why it could not open a PR

Found on the **first live run**, which is the point of running one. The intent
generated correctly and the branch pushed; `gh pr create` then failed because the
repository had not enabled *Allow GitHub Actions to create and approve pull
requests*. The step sent stderr to `/dev/null` and fell back to `gh pr edit`,
which reported only `no pull requests found for branch` — a symptom with no
trace of the cause.

**A fallback that discards the error it is falling back from is worse than no
fallback**: it converts one clear failure into a misleading one. The real error
now reaches the run log, and the requester gets a comment saying the branch and
the intent both exist, what to ask an admin for, and a link to open the PR by
hand. A request that is recoverable should never look lost.

`git checkout -b … 2>/dev/null || git checkout …` went the same way, replaced by
`git checkout -B`: a re-run after an edited issue must regenerate from `main`,
not stack a commit on what the previous run left behind.


### Added — the broad-requester intake actually exists

**[Open an issue](../../issues/new?template=rule-request.yml), fill in a form, get
a pull request.** The platform generates the intent YAML, validates it, opens the
PR and comments back with the link. A requester never writes YAML and never needs
to know what a zone or a folder is — which is what "app-language intent" was
supposed to mean.

This is the piece README, `DESIGN.md` and `intent/README.md` all claimed existed
from 2026-07-19 while `.github/ISSUE_TEMPLATE/` was empty. Without it the
platform was a platform-team tool: a requester had to hand-write YAML with a
valid ticket, a resolvable environment and catalog-correct app names — exactly
the knowledge the abstraction exists to remove.

**The parsing is Python, not workflow shell.** An Issue Form arrives as RENDERED
MARKDOWN, so the round trip is where the bugs are. `fwgitops from-issue` is
testable and runnable locally; a shell implementation would have been neither,
which is how an empty directory went unnoticed for three weeks.

**Rejections are written for a requester**, naming the form field they filled in
and what to write instead — not `spec.service[0].protocol`. A bare IP is refused
rather than guessed: assuming `/24` would silently widen the rule to 254 hosts
nobody asked for. All problems are reported at once, so it takes one edit rather
than three failed PRs.

**The requester is the issue author**, not a typed field — a field someone types
is one they can type wrongly, and the audit chain hangs off who actually asked.
The request id is `REQ-<year>-<issue number>`: unique by construction, and it
traces a rule on the firewall back to the conversation that asked for it.

**It opens a PR and applies nothing.** Same validation, same tiering, same
tier-routed approval as any other change. A test asserts the workflow runs no
`terraform`, `push`, `enrich` or `tags`.

Only `AccessRequest`. Zones, interfaces and routes stay platform work — a form
that let anyone request a default route would be a form that lets anyone
black-hole the estate (ADR-0008).

Mutation-tested three ways: a bare IP silently becoming a CIDR, a form label
dropping out of the parser, and the issue body spliced into the shell (it arrives
via `env:`, because an issue body is attacker-controlled text from anyone who can
open one).

### Fixed — a docs edit no longer applies to production

`intent/README.md` gained a paragraph; `intent/**` matched; a full apply ran
against the live tenant. It was harmless in itself — `0 added, 0 changed, 0
destroyed`, push correctly skipped — but it held the S3 state lock for 80
seconds and **failed the `terraform plan` of an unrelated pull request** that
happened to be running. A green PR went red for a reason that had nothing to do
with the PR.

A markdown file cannot change compiled Terraform; nothing in the compiler reads
one. So every run a `.md` starts is either a no-op or a collision. `!**/*.md`
subtracts prose from the trigger — after the includes, because a `paths:`
negation only subtracts from what precedes it.

This narrows WHAT STARTS a run, not what a run applies: a push touching both a
`.md` and an intent still matches on the intent, and an apply always reconciles
the whole tree.


### Changed — the risk tier picks the approver; the human-entered ceiling is gone

**BREAKING for the apply workflow.** `max_auto_tier` is removed, and so is the
`Risk gate (fail-closed)` step. The `classify` job computes the tier and the
`apply` job selects its environment from it:

```
LOW           -> firewall-apply-auto  (no reviewer)      -> applies
HIGH/CRITICAL -> firewall-apply       (required reviewer) -> applies once approved
```

**Why the ceiling had to go.** It asked a human to RESTATE the tier the
classifier had already computed — two sources of truth for one fact. Picking LOW
on a HIGH change failed the run for no reason; habitually picking CRITICAL made
the gate mean nothing. It existed only because tier routing did not.

**Why routing had to arrive now.** A required reviewer was added to
`firewall-apply` on 2026-08-10 to make CM-5 evidenceable. GitHub environment
protection is JOB-level and cannot be conditional on a tier, so it gated LOW too
— and **v2.0.0 shipped with README, DESIGN.md and its own release notes all still
saying low-risk changes auto-apply. They did not, for the length of that
release.** The approval policy is now a property of the pipeline instead of a
claim in a document.

**A HIGH change now applies from a push once a human approves it**, where before
it could not apply from a push at all. That is a deliberate loosening: it is what
"high-risk human-gated" was always specified to mean, and it removes an approval
prompt that was requested three steps BEFORE the gate that rejected it — a
prompt that routinely led nowhere is how people learn to approve without reading.

Human touchpoints, merge to live: LOW **1** (merge), HIGH **2** (merge, approve).
Previously HIGH took four, one of them wasted.

**CRITICAL IS NOT DUAL-CONTROLLED**, and the workflow now says so. It routes to
the same reviewer as HIGH. GitHub environment reviewers are "any one of these
people approves", so a separate environment would give a different approver LIST,
not two approvers. Recorded rather than claimed.

**The tier is computed from the CHANGESET, not the tree** — added, modified and
removed intents only. The first version maximised over every intent that exists,
which made the whole feature inert: `REQ-2026-0803` is a default route and
permanently HIGH, so every apply routed to the reviewed environment including a
changeset that was entirely LOW. LOW auto-apply was unreachable on any repo that
had ever declared a default route. Found by running the demonstration, not by
reading the diff.

"How risky is this change?" is the question the approver is being asked. "Does
anything risky exist anywhere?" is a different one, and the answer is
permanently yes.

Fail-safe direction throughout: anything that is not exactly `LOW` routes to the
reviewed environment, and a run with no resolvable baseline tiers the whole tree
— which over-reports, and says so. A failed classify, an empty output or an
unknown tier all land on "a human looks at it". Mutation-tested.


### Added — `docs/building-a-folder.md`, the Day-1 walkthrough

The platform-team counterpart to `requesting-rules.md`. `ZoneRequest`,
`InterfaceRequest` and `RouteRequest` had reference documentation as of 2.0.0,
but nothing showed the **chain**: what order they go in, why, and the
prerequisites that appear in no intent file — the Terraform root, the folder
interface variables, the catalog entry.

**Written as a reconstruction of a real build**, not an imagined one: how
`prod-edge` and the pilot firewall were actually brought up. A tutorial is the
format most prone to describing a system instead of reading it, which is the
defect this project has removed from `expires`, from `apply.yml`, from
`BUILD_STATUS.md` and from `intent/README.md` — so it is pinned rather than
trusted.

**A test asserts each `spec:` still matches the intent file it cites**, and that
all three Day-1 kinds appear. Metadata is abbreviated for reading and the guide
says so; behaviour is verbatim. Every `fwgitops` command and every relative link
was checked against the CLI and the filesystem.

It also records the two things that went wrong the first time — three spikes that
wrongly concluded device scope was unsupported (the control was the one resource
still working on a broken registration), and the re-onboard that silently wiped
every device-scope override. Those are the parts you would otherwise rediscover
against a production firewall.

Discoverable from `README.md`, `intent/README.md` and `requesting-rules.md`.

### Correction: v2.0.0 claimed low-risk auto-apply it did not have

> Drafted as `2.0.1` and never tagged. A release is a tag; a heading is not one,
> and leaving a version in this file that does not exist in `git tag` is the same
> claimed-versus-actual defect the entry below is about. It ships here.

**v2.0.0 shipped documentation that was false at the moment it was tagged.**
README, `docs/DESIGN.md` and the v2.0.0 release notes all described low-risk
changes applying automatically. Earlier the same day a required reviewer had been
added to the `firewall-apply` environment to make NIST CM-5 evidenceable — and
GitHub environment protection is JOB-level, so it gated every apply, LOW
included. Nothing auto-applied for the length of that release.

The gate change and the release notes were written in the same session and the
claim was never re-checked against it. That is the exact defect this project
removes from its own code — `expires`, the approval gate in `apply.yml`,
`BUILD_STATUS.md`, the requester guide — reintroduced in the release that was
supposed to correct them.

**The v2.0.0 entry above is left as published.** Editing it would hide that the
release made a false claim, which is worse than the claim.

**Fixed in this release** by tier routing (below): `classify`
computes the tier from the changeset and the apply job picks its environment from
it, so the approval policy is a property of the pipeline rather than a sentence
in a document. Demonstrated both ways on hardware before any doc was written —
LOW applied with no human, HIGH held for a reviewer.

Docs corrected: README, `docs/requesting-rules.md`, `docs/DESIGN.md` and
`BUILD_STATUS.md` now describe tier routing. `DESIGN.md` also stops stating the
Issue-Forms intake as built — `.github/ISSUE_TEMPLATE/` is empty, and it said
otherwise from 2026-07-19.

This entry exists so the false claim is on the record rather than quietly
removed.

## [2.0.0] — 2026-08-10

First release since **v1.25.0**. The version number is the point of this release:
several changes below are **breaking**, and shipping them under minor bumps made
the version understate its own blast radius. `CHANGELOG.md` claims this project
follows Semantic Versioning; 1.36.0 through 1.42.1 did not. Corrected here rather
than carried further.

Nothing new is built in 2.0.0. It is 1.42.1 with an honest number, the upgrade
notes that should have accompanied each step, and **a user guide that finally
matches the system**.

---

## ⚠ BREAKING CHANGES — read before upgrading

### 1. Terraform no longer manages tag objects (1.42.0, ADR-0009)

**Requires Terraform ≥ 1.7** (was `>= 1.6`) for `removed` blocks, and a state
migration on first apply.

`scm_tag` left the module because Terraform ran a tag DESTROY before the rule
UPDATE that released it and SCM refused with `409 NON_ZERO_REFS` — measured, not
inferred (`spike/tag-destroy-ordering`). Tags are now created by
`fwgitops tags ensure` before apply and removed by `fwgitops tags sweep` after
push.

**What an operator must do:** nothing manual — a `removed { lifecycle { destroy
= false } }` block makes Terraform forget the existing tags rather than destroy
them. **Verify before applying**: the plan must read
`will no longer be managed by Terraform, but will not be destroyed` and
`0 to add, 0 to change, 0 to destroy`. If it shows destroys instead, stop: it
would 409 on every tag at once.

**Known gap:** nothing enumerates tag objects, so if the sweep stops running,
the accumulating garbage is unreported. Deliberate, and recorded in ADR-0009.

### 2. Evidence schema `fw-evidence/v1` → `v2` (1.36.0)

Every consumer of a bundle is affected. `request` now carries **paperwork only**
— `action` and `environment` moved under `compiled`; the path is keyed on
**scope**, so a device-scoped change lands in `evidence/device-<serial>/`; and
the object is the compiled dataclass serialised whole rather than a hand-listed
subset. Bundles now exist for **every kind**, not just `AccessRequest`.

### 3. `spec.position` no longer defaults to `bottom` (1.41.0)

An unspecified position is now `None` and stays null to the provider. This
**changes compiled output for every rule that did not name a position** —
`relative_position` moves from `"bottom"` to `null`, which changes
`object_sha256` and therefore rewrites those evidence bundles once.

It is what makes ordering safe to wire: writing a concrete position MOVES the
rule, and a blanket default would have re-stacked live rulebases silently.

### 4. `Service.port` is optional (1.40.0)

`protocol: icmp` carries no port, and a `port` alongside it is now **rejected**
rather than ignored. Mixing `icmp` with tcp/udp in one request is also rejected.

### 5. Controls are evidenced, not assumed (1.38.0)

`CM-5` is no longer in `BASE_CONTROLS`. A bundle claims it only when an approver
is named, and states the omission in a new `controls_not_evidenced` block when it
cannot. Anything asserting "every bundle claims CM-5" will stop being true.

### 6. A removal must carry its own change ticket (1.37.0)

Deleting an intent now requires a `Removes: <REQ-id> (TICKET)` trailer in the
text that lands on `main`. Without it `classify` exits 2. The intent's own ticket
authorised CREATING the object; it cannot authorise removing it.

### 7. `KindHandler.has_evidence` removed (1.36.0)

Every kind produces evidence, so the capability flag is gone. Anything reading it
breaks at import.

---

## Documentation — brought back in line with the code

The requester guide had drifted badly, and shipping a release on top of it would
have put the same claimed-versus-actual defect in front of every new user:

* **`expires` was documented for three weeks after the schema started REJECTING
  it** (removed v1.23.0). A requester following the guide would have had their PR
  fail on a field the guide told them to write.
* **`intent/README.md` described an Issue-Forms intake that does not exist** —
  `.github/ISSUE_TEMPLATE/` is empty. It said so from 2026-07-19 until now.
* **Three of the four kinds were undocumented.** `ZoneRequest`,
  `InterfaceRequest` and `RouteRequest` had zero mentions, including the one
  whose removal black-holes traffic with nothing refusing it.
* `position`, the `Removes:` trailer, ICMP, the approval pause, the risk gate and
  `fwgitops where` were all missing or wrong.

All corrected, with a worked example per kind — and **pinned by tests**: every
complete YAML example in the guide must load against the real loader, all four
kinds must be shown, and removed fields must not appear in the field reference.

That test earned itself immediately: it rejected an `InterfaceRequest` example
this release added, because it used `interface: "$eth-dmz"` where the field takes
a ROLE (`dmz`). A requester copying it would have hit the error, not me.

## What else changed since v1.25.0

**Audit trail.** Evidence bundles for every kind, committed to Git rather than
uploaded as an expiring artifact; a bundle is rewritten only when its change
actually changed, so `git log evidence/<scope>/<REQ>.json` is a change history
rather than an apply history; removals leave a tombstone carrying both tickets;
approvers are recorded with the route they exercised.

**Incident response.** `fwgitops where` maps an address, name or ticket back to
the intent that authorised it — by CIDR containment, because a log line holds a
host and an intent holds a range.

**Correctness on the apply path.** A scope with no rules is applied rather than
skipped; a dispatched apply records removals; an empty push no longer mints a
config version; the push decision reads what the apply DID rather than a
prediction.

**Honesty fixes.** `apply.yml` claimed a human-approval gate that had never been
enabled; `BUILD_STATUS.md` described a system three weeks gone; the OIDC backend
was documented as unbuilt while working. All corrected against measurements.

**Day-1 and Day-2 verified on hardware**, including the first successful
production apply, ICMP end to end, and a real removal.

## [1.42.1] — 2026-08-10

### The nightly drift run is gated on the firewall being up

The pilot is now suspended in AWS between test sessions to stop the EC2 draw.
With it stopped, every nightly `drift-detect` fails on `device-sync` and the SCM
reads — and a red run each morning for a known-absent firewall is exactly how a
real alert gets ignored. **This job's failure IS the alert**, so protecting that
signal is worth more than keeping the cadence.

```yaml
if: github.event_name == 'workflow_dispatch' || vars.FIREWALL_ONLINE == 'true'
```

A manual dispatch still runs unconditionally: you only dispatch when you mean to,
and needing to flip a variable first would put friction in front of the check at
the moment someone wants it. The cron stays; only the job is gated, so a skipped
run is visibly skipped rather than silently absent.

`FIREWALL_ONLINE` is set to `false` to match reality. Set it `true` when the
pilot comes back up.

## [1.42.0] — 2026-08-10

### Terraform creates tag objects; it no longer destroys them (ADR-0009)

Changing a tag VALUE on a live rule failed the apply. MEASURED 2026-08-10
(`spike/tag-destroy-ordering`): Terraform planned the rule update, the new tag
and the old tag's destroy correctly — then ran the **destroy before the update**,
and SCM refused with `409 NON_ZERO_REFS`. The rule update never ran, with
`-parallelism=1`, so it is ordering and not a race. Once the rule's config stops
referencing the old tag, nothing orders the destroy after the update: the edge
that existed for creation is gone exactly when destruction needs it.

Narrow, and confirmed narrow — it fires only where the rule is UPDATED in place.
Removing a whole rule orders correctly (measured 2026-08-09). The trigger is a
**corrected ticket number**.

**The halves are now separated in time:**

```
fwgitops tags ensure <scope>    before apply — create what is missing
terraform apply + push
fwgitops tags sweep  <scope>    after push   — remove what nothing references
```

`scm_tag` leaves the module. Existing tags are dropped from state with a
`removed { lifecycle { destroy = false } }` block, so Terraform **forgets** them
rather than destroying them — without it the first apply would try to destroy
every tag at once and 409 on all of them. Verified against the real S3 state:
`Plan: 0 to add, 0 to change, 0 to destroy`, twelve tags reading *"will no longer
be managed by Terraform, but will not be destroyed"*. Both roots plan clean.

**Two fail-safe rules in the sweep, both mutation-tested:**

* Only `gitops:` tags are ever touched. A tag this platform did not create is not
  ours to tidy, whatever references it.
* A tag is removed only when NOTHING references it, and references are read from
  SCM rather than inferred from the intent tree — an object created outside
  GitOps can reference a `gitops:` tag, and deleting it would break their config
  to tidy ours. A failed reference read sweeps nothing: a partial set makes a
  referenced tag look unreferenced.

A tag the NEXT apply wants is also protected, covering the window between
`ensure` and the apply that references it.

**The sweep cannot fail the apply.** By the time it runs the firewall is already
updated, so a failure warns rather than reddening a change that succeeded.

### A claim in the ADR that did not survive checking

The first draft said drift must be taught that an unreferenced `gitops:` tag is
expected. It does not: nothing in `drift.py` or `catalogcheck.py` enumerates tag
OBJECTS — the tag-based engine reads the `tag` ATTRIBUTE of rules, and the object
list is never fetched. So an orphan was always invisible.

Which cuts the other way, and the ADR now says so: **if the sweep stops running,
nothing reports the accumulating garbage.** No check covers it and this change
adds none. Accepted deliberately, recorded as a gap rather than left implicit.

764 tests.

## [1.41.1] — 2026-08-09

### Correction: `scaffold-root --check` does not ignore defaults

v1.41.0 said the check "compares attribute NAMES and not DEFAULTS", called that a
hole in ADR-0004's guard, and recorded it in `TODOS.md`. **That is wrong.**

`--check` compares the root's `variables.tf` against a freshly rendered one in
FULL — `current.read_text() != render_variables(module_dir, …)` — and
`render_variables` copies the module's variable blocks verbatim, types and
`optional(...)` defaults included. It strips only the top-level `default` and
substitutes the map/folder defaults a root needs.

So the root was never drifting. The **module** carried
`optional(string, "bottom")` and the root mirrored it faithfully. A mirror cannot
detect that its subject is wrong, and the guard never claimed it could.

The `relative_position` test added in v1.41.0 is still right and still useful —
it asserts the VALUE across the module and every root, which is a different
property from agreement — but its stated reason was wrong. Docs, TODOS and the
test docstring corrected; no behaviour change.

## [1.41.0] — 2026-08-09

### Rule ordering is wired — because "unspecified" is finally a value

`spec.position` defaulted to `"bottom"`, so *"I did not ask"* and *"put it at the
bottom"* were the same value. That is what blocked ordering from reaching
Terraform: writing a concrete `relative_position` MOVES the rule, and
`spike/ordering-existing` measured a first-time write re-stacking a live rulebase
into an order that was not even the for_each order —

```
before: charlie, bravo, alpha
after:  alpha, charlie, bravo
```

— while the plan showed only `+ relative_position = "bottom"`. Rule order is
policy; a permissive rule above a deny is a different firewall.

**An unspecified position is now `None`, and stays null all the way to the
provider.** A rule nobody positioned sends nothing and is never moved. Only a
rule whose intent explicitly says `position:` carries a value.

`top`/`bottom` are wired into the module. **`before`/`after` deliberately are
not** — they need a UUID anchor, and resolving one inside the rules' own
`for_each` is a self-reference Terraform rejects with `Error: Cycle`, so relative
ordering stays with `enrich`, which resolves it over REST after apply. The
compiled rule still carries `before`/`after` for enrich and for evidence; only
the tfvars emission is filtered.

### The plan caught what 748 passing tests could not

With the compiler already emitting null, a plan against the live folder **still**
showed `+ relative_position = "bottom"` on all five rules.

`optional(string, "bottom")` substitutes its default when the value is **null**,
so the null was being turned back into `"bottom"` at the variable boundary — in
the ROOT's `variables.tf` as well as the module's.

`scaffold-root --check` passed the whole time **and was right to**: it compares
the root against a freshly rendered one in full, and `render_variables` copies
the module's blocks verbatim, defaults included. The root was not drifting — the
MODULE carried the bad default and the root mirrored it faithfully. A mirror
cannot detect that its subject is wrong, and no guard here claimed it could.
(v1.41.0 shipped saying the check ignored defaults. It does not; corrected in
v1.41.1.)

Both roots now plan clean against live SCM — `No changes` — which is the property
that makes this safe: nothing moves.

### One more that shipped invisibly for a commit

Making `position` optional left `None` falling through to `raise EnrichError`
in `_apply_ordering` — which would have failed EVERY apply, since almost no
intent specifies a position. The whole suite passed, because nothing exercised
enrich with an unspecified position. Fixed, with the test that should have caught
it.

**Not fixed, and not claimed:** Terraform still cannot SEE ordering drift.
`relative_position` is a create/update instruction, not a stored property, so a
rule reordered out-of-band produces `No changes` on the next plan.

Mutation-tested three ways: the position default restored, `before`/`after` sent
to Terraform, and the module's `optional(string, "bottom")` put back. 752 tests.

## [1.40.1] — 2026-08-09

### The push-skip logic skipped a push it should have made

v1.39.3 decided whether to push from `terraform plan -detailed-exitcode`. On the
first apply that actually had something to do (run `31308877939`), it got that
decision **wrong in the dangerous direction**:

```
Plan: 3 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
nothing staged for prod-edge (plan: no changes, enrich: no moves)
  — skipping push
```

The ICMP rule was created in SCM and **never committed** — the
applied-but-unpushed state `devicesync.py` documents as invisible to every check
in this repo. `config-versions` stayed at v77 while the rule sat in the
candidate. Recovered by pushing manually (job 184, v78); the rule is live and
correct.

**The mechanism was never reproduced.** The construct returns 2 correctly in
isolation, the line continuation is clean, there is exactly one assignment to
`plan_rc`, and the decision is inside the loop. So the dependency was REMOVED
rather than patched around — a fix nobody can explain is not a fix, and this one
guards a step that writes to firewalls.

**The decision now reads what the apply DID**, not a prediction made before it
ran: `Apply complete! Resources: 0 added, 0 changed, 0 destroyed.` is terraform's
own report of the run that just happened. Absent entirely — unexpected output, a
format change — means UNKNOWN, and unknown pushes.

Two lessons carried into the code comments: the earlier version's fail-safe was
in the right place for the *enrich* branch and missing entirely for the *plan*
branch, and I verified only that it declined to push, never that it still pushed
when it should. A one-sided verification of a two-sided decision.

Decision matrix re-run against fixtures including the exact failing case
(3 added → PUSH), plus changed-only, destroyed-only, a move with no resource
change, an unparseable summary, and a rule-less scope. 747 tests.

## [1.40.0] — 2026-08-09

### ICMP — ping is requestable

`Service` was `protocol` + `port`, tcp/udp only, so *"let the monitoring host
ping this segment"* could not be written as an intent at all. Ping is the first
thing anyone reaches for to establish whether a path works, and the cheapest
smoke test for this platform's own changes.

```yaml
service:
  - protocol: icmp        # no port — ICMP has none
```

compiles to `service: [application-default]` + `application: [ping]`, and creates
**no `scm_service` object**: the resource requires a port, so ICMP cannot be one.

**Built on a measurement, not an inference** (`spike/icmp-service-shape`). SCM
accepts `application-default` and `any`; they are NOT equivalent — `any` matches
the `ping` App-ID on any protocol/port, while `application-default` restricts it
to ICMP echo, which is what was asked for and nothing else. Omitting `service`
entirely is REJECTED (400, `"service" is required`) even though the provider
schema marks the attribute optional.

**Two things are refused rather than accommodated:**

* **A `port` alongside `icmp`.** ICMP has no ports, so accepting one would let a
  requester write a number that reads like a restriction and enforces nothing —
  the silently-dropped-field trap `_reject_unknown` exists to close.
* **Mixing icmp with tcp/udp in one request.** `service` is a RULE-LEVEL list, so
  an ICMP entry forces the whole rule to `application-default`, which would
  silently re-interpret the tcp/udp entries beside it as their App-ID defaults
  rather than the ports actually requested. Two requests, two rules, each
  meaning what it says.

**Module change, kept narrow.** `main.tf` mapped every service name through
`scm_service.this[...]` — the lookup that creates the dependency edge ordering
object-before-rule. Literal values now pass through unresolved, but *only* those
in an explicit set; anything else still resolves, so a typo'd service name fails
loudly on the lookup instead of reaching SCM as a literal.

Verified end to end: a real ICMP intent compiles to the measured shape, and
`terraform plan` against live SCM accepts it (`service = ["application-default"]`,
7 to add). **Not applied** — so what the DEVICE enforces for an
`application-default` ICMP rule is still untested, and that is the natural first
use of the feature.

Mutation-tested four ways: `any` substituted for `application-default`, the
port-alongside-icmp rejection disabled, the mixing rejection disabled, and the
module's literal passthrough removed. 745 tests.

## [1.39.3] — 2026-08-09

### An empty push is not free — three of them minted three config versions

`push_folder` has a `noop` path that has never fired: SCM returns a normal job
with `OK` for a push with nothing staged, so every push looks like it worked.
TODOS proposed deriving noop by diffing config versions instead.

**That cannot work, and it is now measured rather than assumed.** Three
consecutive pushes with NOTHING staged each minted a version — v75 at 08:51, v76
and v77 at 09:29–09:30 — while `terraform apply` reported
`0 added, 0 changed, 0 destroyed` and enrich reported `moved: false` for every
rule. A version is created either way. Neither can the job record distinguish
them: the empty job and the real one are byte-identical apart from the id.

So the direction is retired, and the fix comes from the other side. **What SCM
cannot tell us, the pipeline already knows: whether *we* staged anything.**
`terraform plan -detailed-exitcode` (2 = changes) plus enrich's move count now
decide whether to push at all — and because the push is admin-scoped it can only
ever commit our own changes, so "we staged nothing" is sufficient.

Enrich's move count is counted separately on purpose: a reorder is applied
through the SCM API, which `terraform plan` cannot see, so deciding on the plan
alone would skip the push that commits it.

**The fail direction is the part that matters.** An unreadable enrich output
**pushes** rather than skipping. Leaving a move staged and uncommitted is the
applied-but-unpushed state `devicesync.py` documents as invisible to every check
in this repo — an unnecessary push costs a version entry, a missed one costs a
silent divergence between SCM and the firewall.

Why it is worth fixing: an empty push appends to the tenant's version history,
which is the record an assessor is being asked to trust, and it makes "did my
push commit anything?" unanswerable from the job.

The decision matrix was executed against fixtures before shipping (changes/no
moves, no changes/a move, neither, rule-less scope, unreadable output) rather
than read. Mutation-tested three ways: push made unconditional, the move count
ignored, and the unreadable case flipped to skip. 738 tests.

## [1.39.2] — 2026-08-09

### The first successful apply skipped a whole scope and reported success

Two defects, both found by RUNNING the pipeline rather than reading it. The apply
itself was correct — `0 added, 0 changed, 0 destroyed`, push `job=178`, device on
`v75`, drift clean — and it still exposed these.

**A scope with no RULES was never applied.** The loop guarded on
`rules.auto.tfvars.json`, so `device-007955000894453` — three InterfaceRequests,
no rules — printed *"no rules in … — skip"* and Terraform never ran against it.
Nothing broke, because those interfaces had already been applied by hand. But any
LATER change to a device-scoped interface would silently never reach the
firewall, and interfaces are the FIRST link in ADR-0002's ordered chain, so the
ordering the loop exists to honour was not being executed for that scope at all.

Same defect class as `_compile_intents` returning `AccessRequest` only and
evidence bundles being rules-shaped: a rules-keyed guard inside a multi-kind
pipeline. The guard now tests for ANY compiled tfvars; the rules check moved onto
`enrich`, which genuinely is rules-only.

`fwgitops push` gained `--scope-dir`, so the loop passes the Terraform root
directory and `Scope.from_dirname` resolves it — `device-<serial>` is a directory
name, and SCM rejects it as a folder. Stripping the prefix in YAML would have put
a second copy of that mapping outside the one function that owns it, which is
what broke the drift job in v1.34.2.

**A dispatched apply recorded no removals.** The baseline step was
`if: github.event_name == 'push'`. That condition is inverted against how
removals actually reach production: a route or zone removal classifies HIGH, and
HIGH *requires* a manual dispatch to clear the risk gate — so the one case that
most needs a tombstone was the one case that could not produce one. The first
dispatched apply duly printed *"no --baseline, so REMOVALS were not examined"*,
which is the note doing its job and the workflow not doing its own.

The baseline now resolves from `github.event.before` on a push and `HEAD^` on a
dispatch, and the `Removes:` trailer falls back to the tip's own commit body.

Both scripts were executed against fixtures before shipping — a simulated
`terraform/` tree (device root now applies; a root with nothing compiled is still
skipped) and a throwaway git repo (dispatch resolves `HEAD^` and reads the
trailer; push uses the event values). Reading the shell had already misled me
twice today.

Mutation-tested three ways: the rules-only guard restored, the baseline made
push-only again, and push given the bare dirname. 735 tests.

## [1.39.1] — 2026-08-09

### The repo documented an approval gate it has never had

Preparing the first apply, `GET /environments/firewall-apply` returned
`"protection_rules": []`. `apply.yml` claimed, in its header and beside
`environment: firewall-apply`, *"human approval on EVERY change via the
environment's required reviewers"*. README said high-risk changes "wait for
human approval".

**None of it was true, and none of it could have been.** Environment protection
rules require a paid plan on a PRIVATE repository; this repo is private on a
personal account. The claim named a feature the plan does not include, and
nothing said so.

Same shape as `expires`, as `DESIGN.md`, and as the bundle's unconditional CM-5 —
and it is the CAUSE of that CM-5 gap: bundles record no approver because nothing
requires an approval.

**What is actually enforced** is the fail-closed risk gate, which works on any
plan and has been holding since 2026-08-05: `REQ-2026-0803` classifies HIGH
(`default_route`), so every push-triggered apply stops there. But it BLOCKS
rather than ROUTES — a human cannot approve a HIGH change, only re-dispatch at a
higher tier, which is an override, not an approval.

Docs now say that. The gap is filed in TODOS.md with four options and none
chosen, rather than annotated and forgotten.

**Also corrected: the AWS OIDC backend is working.** `apply.yml` carried
`⬜ SETUP REMAINING: create the GitHub-OIDC IAM role … until then this step
fails`. A dispatched `pr-validate` ran `Configure AWS credentials (OIDC)` and
`terraform plan` against both roots successfully. The note outlived the setup by
weeks and made a working backend read as a stub — the mirror image of the same
defect: documentation disagreeing with reality, in the safe direction this time.

No behaviour change; comments, README and TODOS only.

## [1.39.0] — 2026-08-09

> Developed in parallel with 1.37.0 and 1.38.0 and independent of both, so it was
> numbered ahead of them rather than colliding on a version. Nothing is missing
> from the sequence.

### `fwgitops where` — the query an incident responder actually makes

A firewall log gives an IP and an hour. The question is *which request permitted
this, who asked for it, under what ticket, and is it still supposed to exist?*
Every field for that answer already lived in this repository — spread across
`intent/`, the compiled desired-state and `evidence/` — and nothing joined them.

**`grep` answers this WRONG, not slowly.** The log says `10.20.9.10`; the intent
says `10.20.9.0/24`. Grep returns nothing, and nothing is the worst available
answer, because it is indistinguishable from *"no rule permits this"* — the
conclusion someone will draw at 3am with a firewall in front of them. So matching
is by CONTAINMENT, in both directions: a host from a log lands inside an
intent's range, and a subnet from a change request contains one.

Accepts an IP, a CIDR, a zone/app/interface name, a request id, a ticket, or a
requester. `--json` for an incident timeline.

**What PERMITS and what CARRIES are separate questions.** This is the trap the
command is built around: a default route matches EVERY address, so a flat match
count reports "1 match" for traffic nothing permits — the opposite of the truth,
delivered to someone under pressure. Rules and routes are reported separately,
and when no rule mentions the address that is STATED rather than implied by
absence. Among routes, the longest prefix per scope is flagged as the one that
carries it; for a range query no effective route is named at all, because a /16
has no single answer and inventing one is exactly the confident-wrong-answer this
is meant to prevent.

**It searches the COMPILED state, not the YAML.** An intent may name an app whose
addresses live in the catalog, so the CIDR appears nowhere in the intent file.
Searching the text would miss precisely the indirection the catalog exists to
provide.

**Nothing found is an ANSWER** (exit 4), not an error — it means the config came
from somewhere else — and it points at `fwgitops drift`, which is the tool for
config GitOps did not put there.

**The walk is generic.** Every compiled kind is a dataclass, so the searchable
surface is `asdict()`: a new kind is searchable the day it is registered, with no
matcher to remember. A per-kind list of "fields worth searching" is the shape
that let `ZoneRequest` ship wired into three stages and missing from four
(ADR-0004).

Name matches are EXACT, not substring — `dmz` must not hit `dmz-legacy`, because
a responder acting on the wrong zone is worse off than one who got no answer.
Each hit also names its evidence bundle, and reports it as a finding when the
file is absent: a live object with no audit record is what an assessor wants
flagged, and hiding the path would hide that.

Mutation-tested five ways — containment replaced by text search (7 tests fail),
exact-match relaxed to substring, longest-prefix marking dropped, an effective
route invented for a range query, and rules/routes flattened into one list.
702 tests.

## [1.38.0] — 2026-08-09

### Every bundle claimed CM-5 and named nobody

`BASE_CONTROLS` listed `CM-5` unconditionally. CM-5 is *access restrictions for
change* — **who may approve versus who did**. Meanwhile `CIContext.from_env`
hard-coded `pr_url=None` and `approvers=()`, and no caller passed either. There
was no code path that could have filled them.

So every evidence bundle this project has ever written asserted a control whose
entire content was `"approvers": [], "pr": null`. Claimed-but-empty is worse than
absent: an assessor reads the claim, and the empty list beside it looks like a
change nobody needed to approve rather than a field nothing populated.

**Controls are now evidenced, not assumed.** `CM-5` is claimed only when an
approver is named, and when it is not, the omission is **stated** in a new
`controls_not_evidenced` block — a silently shorter list reads as an older
schema rather than a gap.

**A protected environment is not approval evidence.** `gate` is only the
environment's *name*: it says a restriction was configured, not that a human
exercised it, and a required-reviewers rule nobody has answered yet looks
identical in the env var. `has_approval_evidence` requires a named approver.

**Approvers record the route, not just the name.** `pull_request_review` and
`deployment_gate` are different acts — reviewing the proposed change is not
releasing the deployment — and one person doing both is a finding, not a detail.
Flattening them to a list of logins would hide exactly that. A bare login is
recorded as `unspecified` rather than guessed.

`apply.yml` collects both from the GitHub API (`pulls/<n>/reviews` and
`runs/<id>/approvals`), resolves the squashed merge commit back to its PR with
`commits/<sha>/pulls` rather than parsing `(#123)` out of a subject line, and
gains `pull-requests: read` + `actions: read`. Collection lives in the workflow
because the record builder takes facts and does not discover them — a network
call there would make every bundle depend on API availability.

### Two things caught by testing the shell, not by reading it

**A stray API line would have become an approver's name.** `sed 's/$/:deployment_gate/'`
appends the route to whatever arrives, so an error string, a warning, or an
empty `[]` from a filter that did not apply would be recorded as a person who
approved a firewall change. A *fabricated* approver is far worse than a missing
one. Output is now filtered to well-formed GitHub logins.

**Zero approvers must be loud.** An unapproved auto-apply of a LOW change is the
designed path, so this is not a failure — but a bundle silently losing CM-5 is
indistinguishable from a broken token, so the step emits a warning naming the
control it is about to drop.

`CIContext.__post_init__` coerces `approvers` however the context is built;
`from_env` was not the only door, and a bare tuple of strings previously survived
until serialisation, failing far from its cause.

Mutation-tested four ways: CM-5 restored to the baseline set, a bare environment
counting as approval, the login filter removed, and the permissions dropped —
each fails a specific test. 716 tests.

## [1.37.0] — 2026-08-09

### A removal now leaves a record — and carries its own change ticket

`classify` has tiered removals since v1.30.0. Nothing recorded them. **Assessed
but unrecorded** is a strange place to stop: the gate could refuse a route
deletion, and if it passed, the deletion happened and left nothing behind. ADR-0008
listed this as open pending a decision about what "applied" means for a deletion.
Three decisions, now taken (ADR-0008 amended 2026-08-09):

**A removal TOMBSTONES the object's own record, in place.** `status: removed`
over `evidence/<scope>/<REQ-id>.json`, with the removed object **embedded from
the baseline tree** — so the record says WHAT went without anyone reading git
history. One file per request keeps `git log evidence/<scope>/<REQ>.json` that
request's whole life: created, changed, removed. A separate `evidence/removed/`
tree was rejected (it forks a request into two files, and a re-created id would
collide with its own tombstone); deleting the bundle was rejected outright — an
audit trail that vanishes when you look for it is the `expires` failure again.

**`removed` means destroyed in SCM AND pushed.** The same bar `applied` meets. A
destroy whose push is refused is `failed`. Not theoretical: on 2026-08-06 the
route test destroyed the logical router in SCM and had the push refused, leaving
SCM reporting no default route while the device still forwarded on one. A record
claiming `removed` on a successful `terraform destroy` alone would have been
false for that window.

**A removal carries its OWN ticket, via a `Removes: REQ-2026-0727 (JIRA-31555)`
trailer.** This is the sharp one. A MODIFIED intent proves its own
authorisation — v1.33.0 made `metadata.ticket` move with the spec. A REMOVAL
cannot, because the fix is deleting the file, so there is nowhere left to write
the new ticket. Left alone, an August deletion would have been recorded against
`ticket: JIRA-20727, requested: 2026-07-26` — the request that authorised
*creating* the object. Exactly the false CM-3 statement v1.33.0 removed, reached
through deletion instead of modification.

The trailer is read from the text that lands on `main`. With squash merges that
is the PR title + body, so `pr-validate` checks the **PR body** — deliberately
not the individual commit messages, which would pass a PR whose trailer never
reaches main, a real-looking check in front of an unauthorised apply. Missing
trailer → exit 2 on the PR, while the author is still there. A trailer naming a
different request does not authorise this one.

### Two defects found while building it

**An empty current tree produced no tombstones.** `run_evidence` returned early
on "no intent files found", so deleting *every* intent recorded nothing and
exited 0 — the same early-return that once let an empty tree bypass the risk
gate, one stage further along. Caught by a test, not by reading.

**Both workflows interpolated untrusted text into a shell script.** Reading the
trailer meant getting a PR body into a file, and `${{ github.event.pull_request.body }}`
inside `run:` substitutes *before* bash parses the line — so a body containing
`$(...)` would execute in a job holding the SCM credentials. Both now pass it
via `env:` and quote `"$VAR"`.

Mutation-tested four ways: trailer check disabled, tombstone forked to a separate
path, removal reusing the intent's own ticket, and the early return restored —
each fails a specific test. `apply.yml` gains `fetch-depth: 0`; without it there
is no baseline and a removal has nothing to build a record from. A run with no
baseline now SAYS removals were not examined, because "none" and "did not look"
must not be the same output. 705 tests.

## [1.36.1] — 2026-08-09

### Every apply rewrote every evidence record, and claimed the wrong run made it

`fwgitops evidence` regenerates all bundles on every apply, and `generated_at`
always moves — so every file differed from its committed version and the
workflow committed all of them, each stamped with that run's `run_url` and
`merge_commit`. A record for a request nobody touched claimed to have been
applied by a run that applied something else.

That is the CM-3 misattribution already fixed for stale tickets in v1.33.0,
arriving through the WRITER instead of the intent: same false statement in a
compliance artifact, different route in. v1.36.0 doubled its blast radius by
taking the bundle count from five to ten.

It also silently broke a property this project states out loud, in
`test_evidence_durability`: *one file per request, so each commit to it is one
change, carrying the ticket that authorised it.* With every apply rewriting
every file, `git log evidence/<scope>/<REQ>.json` was a log of APPLIES — not of
changes to that request, which is the audit question the layout exists to
answer. The path was only ever half of that property; the writer is the other
half, and nothing had asserted it.

**An unchanged record is now left exactly as committed**, byte for byte.
Identity is `schema · kind · status · intent_sha256 · object_sha256`. Two
deliberate exclusions:

* **The risk verdict.** A later classifier re-tiering config nobody touched is
  real, but it is policy drift and belongs in its own report — backdating it
  into a change record would claim this apply evaluated a ruleset that did not
  exist yet.
* **`tfvars_sha256`.** It hashes the whole FILE, and requests share files: every
  rule in a folder writes `rules.auto.tfvars.json`, and every route for a VRF
  aggregates into one router. Keying identity on it would rewrite every rule's
  record whenever any neighbour changed — the same churn through the back door.

So `object_sha256` is new: this request's own compiled contribution, hashed. It
is what "did this change?" actually means here, and it is worth having on its
own as tamper-evidence independent of what shares the file.

`status` IS in the identity, so `applied` → `failed` for identical config still
rewrites — failures are evidence too.

`fwgitops evidence` now reports written vs unchanged rather than a single count.
A run that says nothing about files it deliberately did not touch looks like a
run that lost them.

Mutation-tested three ways: unconditional write, identity keyed on the shared
tfvars file, and `status` dropped from identity — each makes a specific test
fail. 694 tests.

## [1.36.0] — 2026-08-09

### Evidence bundles for every kind — half the changes had no audit record

`fwgitops evidence` filtered to `AccessRequest`, so the shipped tree's ten
intents produced **five** bundles. Changing a default route, an interface
address or a zone left no audit record at all — while the command printed
`wrote 5 evidence bundle(s)` and exited 0, and the workflow committed the five
it had. Nothing anywhere said the other five were missing.

That gap was *declared*, via `has_evidence: False` on three of four kinds, on
the reasoning that `build_bundle` reaching into `SecurityRule` fields made a
kind-agnostic bundle impossible. Declaring a gap honestly is not the same as
the gap being acceptable, and the flag made it look like a design decision. A
`RouteRequest` decides where every unmatched packet goes; ADR-0008 measured its
removal as a silent black-hole with no backstop. It is the change an incident
responder reaches for first.

**Schema `fw-evidence/v2`.** The bundle is assembled from the kind registry —
`kinds.evidence_object`, which defaults to the compiled dataclass serialised
whole. Three consequences:

* **`kind` is recorded.** v1 had no such field because there was only ever one.
* **`request` is paperwork only.** `action` and `environment` moved under
  `compiled`, where they are derived from the spec and cannot silently disagree
  with it. This is the same metadata-vs-spec split that
  `removal.stale_ticket_problems` enforces — mixing them is what let an edited
  rule keep the ticket authorising its previous version.
* **The path is keyed on scope.** A device-scoped change lands in
  `evidence/device-<serial>/`, mirroring the Terraform roots. Building the path
  from a `folder` field would have put it under a directory named for a serial
  that SCM rejects as a folder — the folder-vs-device confusion that broke the
  drift job in v1.34.2.

**Serialising the object whole is the durable part.** The v1 bundle listed rule
fields by hand and the list fell behind the compiler twice: `application`,
`profile_group` and `log_setting` were on the compiled rule for a release before
anyone added them here, so bundles claiming to be *"the effective rule an
assessor sees"* omitted the threat-inspection profile. An audit record that has
to be remembered separately from the thing it records eventually will not be.

The pairing guard is now per kind and says what it cannot check: a rule and a
route are named for their request, so the bundle verifies it; a zone is named
`dmz`, so there is nothing to verify and `evidence_id_of` returns `None` rather
than inventing an assertion.

**Regression pinned against the TREE, not a number.** The new test counts
bundles against `discover_intents`, so an intent of a kind nobody wired into
evidence fails CI instead of shipping silently. Mutation-tested by restoring the
`AccessRequest` filter: the test fails.

`has_evidence` removed. 687 tests.

## [1.35.0] — 2026-08-08

### State drift had never actually worked for anything but rules

Fixing the device-scope snapshot (v1.34.2) let the scheduled job get further,
and it kept failing — each time on a different, real defect underneath. Four in
one chain, each hidden by the one before it:

**1. `_compile_intents` returned `AccessRequest` only.** Shared by evidence and
drift; right for evidence (bundles are rules-only), wrong for drift — the
declared set contained no interfaces, zones or routes, so every locally-defined
Day-1 object in SCM was reported as *"present in SCM, neither declared nor a
known baseline object"*. Callers that want one kind now filter for themselves;
`run_enrich` already did.

**2. `declared_state` assumed one object per intent.** A `RouteRequest` is not an
SCM object — routes aggregate into a logical router — so `tfvars([one_route])`
returns a router keyed by the ROUTER name, and indexing by the request id raised
`KeyError: 'REQ-2026-0803'`. Now grouped by scope with one `tfvars` call per
group, which also stops a router holding one route being compared against SCM's
router holding all of them.

**3. Drift compared the whole declared set against a PARTIAL snapshot.** The job
checks one root at a time, so a device snapshot says nothing about `prod-edge` —
and every other scope's objects were reported as *"declared in Git, absent from
SCM"*. Only the scopes a snapshot actually covers are compared now; the queried
scope is on every row, so the snapshot itself says what it covers.

**4. Nested nulls read as modifications.** `_flatten` does not descend into
lists, so a router's `vrf` is compared whole while the compiled form carries
explicit nulls where SCM omits the key. An untouched router reported `modified`
every run. *"A None in the declaration means we did not ask for this"* was
already the contract for top-level fields; it now holds at depth.

**Also: folder interface variables are declared config.** `$eth-dmz` is written
by `fwgitops folder-interfaces` and managed by Terraform — declared in the
catalog rather than in an intent — so drift reported it as unexpected forever.
One catalog method now builds the shape for both the writer and the checker.

Verified against the live tenant: all six checks clean across both roots.

```
prod-edge                device-007955000894453
  InterfaceRequest: no drift    InterfaceRequest: no drift
  RouteRequest:     no drift    RouteRequest:     no drift
  ZoneRequest:      no drift    ZoneRequest:      no drift
```

- 681 tests (+6).

## [1.34.2] — 2026-08-08

### Fixed: the drift job could not read a DEVICE-scoped root

With the read timeout fixed, the next drift run failed differently — and this one
was a real bug, not a hiccup:

```
error: SCM read failed: 400 API_I00013
"Folder device-007955000894453 doesn't exist. Please create it before running the command"
```

The job iterates `terraform/*/` and passed each directory name to `snapshot` as a
FOLDER. For the device root that name is `device-<serial>`, which SCM rejects —
**the folder-vs-device confusion this project keeps meeting, arriving through a
workflow instead of an intent.** So state drift has never actually been checked
for the device root.

`Scope.from_dirname()` is the inverse of `Scope.dirname`, and `snapshot` gains
`--scope-dir` so a caller can iterate `terraform/*/` without re-implementing the
convention. The `device-` prefix is now defined once, in `Scope`; a test fails if
the workflow reintroduces it or drops `--scope-dir`.

Verified against the live tenant: snapshots now succeed for both `prod-edge` and
`device-007955000894453`.

- 675 tests (+3).

## [1.34.1] — 2026-08-08

### Fixed: a slow SCM read failed the scheduled drift job

The first drift run after v1.34.0 failed with:

```
error: reading SCM config versions failed: The read operation timed out
```

Not drift — a transport hiccup. SCM's `config-versions` endpoints time out
intermittently under load; the same thing happened locally on 2026-08-06 during a
burst of pushes, and succeeded on the next attempt. A scheduled check that fails
because the API was slow is one people stop reading, which is the failure mode
this project has argued against for `targetable: false` and `is_first_push_done`.

**A timed-out GET is now retried** (3 attempts, linear backoff), with the token
re-read between attempts in case a slow call outlived it.

**A timed-out WRITE is never retried.** Repeating a POST could create a second
object after the first quietly succeeded; repeating a DELETE could destroy
something recreated in between. A write that times out is ambiguous, and guessing
is worse than failing.

**Retries are exhausted, not infinite** — after three attempts it still fails.
The point is to survive a hiccup, not to turn an unreachable API into a pass.

Mutation-verified in both directions: retrying writes fails the write test;
removing retries fails the read tests.

*(Found while writing the tests: the OAuth token fetch is also a `POST`, so
counting HTTP methods alone conflated it with the API call under test. The tests
filter by URL.)*

- 672 tests (+3).

## [1.34.0] — 2026-08-08

### Evidence bundles are committed, so the audit trail stops expiring

`evidence.py` has always declared the design property:

```
evidence/<folder>/<REQ-id>.json   (committed; Git = SSoT)
```

The apply workflow only UPLOADED them as a run artifact, with no
`retention-days` set — so the audit record expired on GitHub's default retention
and never entered the source of truth. A stated design property the pipeline did
not keep, which is the same class of defect as `expires` claiming an enforcement
nothing performed.

Now committed back to `main` after a successful apply, with the run URL in the
commit body.

**Safe against a trigger loop by construction:** this workflow's `paths:` filter
lists `intent/`, `catalog/` and `terraform/` only, so a push touching `evidence/`
matches nothing and starts no run. A test asserts `evidence/` never appears in
that filter — adding it would make every apply commit, retrigger and re-push to
the firewall.

**A push race is retried; a rebase CONFLICT is not swallowed.** Applies queue on
a concurrency group, so two runs can race. A conflict means two runs disagree
about the same bundle, which is worth a human rather than an auto-resolve that
silently drops one change's record.

### What this makes possible

Because the bundle path is one file per rule, overwritten each apply, a rule's
change history is now its bundle's git history:

```
git log evidence/prod-edge/REQ-2026-0727.json
```

one commit per change, each naming the ticket that authorised it (enforced in
v1.33.0), the risk tier, and the intent/tfvars hashes. That answers "how many
times has this rule been changed, and by whose request" from the repository
alone.

### Still not covered, and stated rather than implied

**Bundles exist for `AccessRequest` only.** Interface, zone and route changes
produce none — verified against the live tree: 5 bundles for 10 intents. A route
change is arguably more audit-relevant than a rule, since it decides where all
unmatched traffic goes. Filed.

Nothing is seeded into `evidence/` by this change: bundles generated locally
would carry `status: applied` with null approval and apply provenance, which is
worse than absent. The first CI apply writes the real ones.

- 669 tests (+5).

## [1.33.0] — 2026-08-08

### A modified intent must carry its own change ticket

`metadata` describes a REQUEST — a one-time event. The file is a RULE — a
long-lived object whose name on the firewall IS the request id. Editing the
object never updated the event record, so nothing stopped a rule being changed
under the ticket that authorised its previous version.

**Measured on `REQ-2026-0727`:** widening the source from `10.20.3.0/24` to
`10.20.0.0/16` — materially more permissive — produced an evidence bundle
reading:

```
ticket         JIRA-20727        <- authorised the /24, six weeks earlier
requested      2026-07-26        <- not this change
justification  "App tier resolves names via the internal DNS resolver"
intent_sha256  e6a4dd09…         <- the only field that moved
```

The bundle claims NIST **CM-3** (request → review → approve → implement) and
named the wrong request. That is a false statement in a compliance artifact, not
a missing field — so a PR that changes `spec` while reusing the ticket is now
**rejected** (exit 2), not annotated.

Two deliberate limits, so the rule fires on real changes only:

- **Only a `spec` change requires a new ticket.** Rewording a justification or a
  comment alters nothing on the firewall.
- **The comparison is SEMANTIC, not textual** — it diffs the loaded spec, so
  reformatting, key reordering and whitespace are not changes. A guard that
  fires on nothing is one people route around.

Mutation-verified both ways: disabling the check fails the rejection test;
comparing raw documents instead of specs fails the semantic tests.

Answers a question the model could not previously answer — *how many times has
this rule been changed?* — once bundles are committed: each change carries its
own ticket, so `git log` over the rule's bundle is its change history.

- 664 tests (+5).

## [1.32.0] — 2026-08-06

### ADR-0008 — what removing an intent means, per kind

Deletion worked, in the sense that objects disappeared. It worked as a BEHAVIOUR
nobody had written down: no test asserted it, nothing said what removal was
supposed to mean, and the per-kind differences — which are large — were unknown
until measured.

They are measured now, on the live pilot, and the ADR states the contract those
measurements support. The asymmetry is the point: a **route** deletion is an
outage with no error and no backstop, while a **zone** deletion is refused
outright while anything references it. Two kinds, opposite failure modes, and
nothing in the platform distinguished them until v1.30.0.

**The stance it decides: the platform guarantees a VISIBLE deletion, not a SAFE
one.** The only thing that ever refused a deletion was SCM's reference check,
which exists for referenced objects and nothing else — incidental protection, not
designed. Claiming safety would be claiming a control that does not exist, which
is the failure already removed from `expires` and from `DESIGN.md`. What IS
guaranteed: a removal is tiered, reported and reviewable before it applies.

**A new kind must have its removal behaviour measured before it ships.** Until
then its removals are CRITICAL — so `NatRequest` removals are CRITICAL by
default, which is the rule working rather than an oversight. This mirrors the
existing requirement that a kind be checked for tag support before drift coverage
is promised for it.

Two gaps recorded as gaps rather than papered over: `AccessRequest` removal is
still INFERRED rather than measured, and `device-sync` cannot see the window
between "destroyed in SCM" and "delivered to the device".

## [1.31.2] — 2026-08-06

### `RouteRequest` deletion, device half — it black-holes traffic silently

The half that was blocked is done. **Nothing refuses it at any layer**: SCM
destroyed the logical router without complaint (a referenced zone returns `409
NON_ZERO_REFS`), the push was accepted, the device applied it. No error anywhere.

On the device, ~40s after the push job reported success:

```
before:  0.0.0.0/0  static  10.100.2.1  metric 10  ethernet1/3
after:   (absent)
```

**Connected routes and VRF membership survived** — `ethernet1/3` and
`ethernet1/4` kept `lr:default` — because destroying the `prod-edge` override
reverts to the inherited `ngfw-shared` router, which declares the same interfaces
and no routes.

So the failure is precisely scoped and precisely silent: intra-subnet traffic
keeps working, everything off-subnet is black-holed, and the config is valid at
every layer. That is why the removal classifier tiers a route removal HIGH — it
is the only Day-1 kind whose deletion is an outage with no error and no backstop.

Restored; the route came back with age `00:00:28`, proving a real reinstall.

### Correction: `device-sync` cannot see an applied-but-unpushed change

Found by using it during the test. The router was destroyed in SCM and
`device-sync` still reported `running=v72 committed=v72` — current.

Terraform writes to SCM's CANDIDATE; only a push commits it and creates a
version. There is nothing to compare, so the case the module header was written
around is the one it misses. It does catch "committed but not delivered" — a
device offline during a push — which is real, just narrower than claimed.

Largely covered elsewhere by construction: `apply.yml` pushes immediately after
applying, so a refused push fails the job loudly. It bites out-of-band applies,
which is exactly how it arose here. Docstring corrected, gap filed.

## [1.31.1] — 2026-08-06

### Correction: `is_first_push_done` is not a sync signal

v1.31.0 treated it as one and blocked on it. **Measured, and it is wrong.**

On this tenant the flag stayed `false` across TWO successful pushes — folder-scoped
job 170 and device-scoped job 172, both `CommitAndPush` / `FIN` / `OK`, with the
running version advancing v70 → v71 → v72 — while the firewall was verified over
SSH to be running exactly the intended config. `last_device_update_time` never
moved either.

So a device can be demonstrably current and still report `false`. Blocking on it
is a **false positive on a healthy firewall**, which is how a check gets ignored —
the same reasoning that keeps `targetable: false` an acknowledgement rather than a
failure in `verify-catalog`.

Now a NOTE, exit 0, because it does correlate with something real: SCM refuses an
**admin-scoped** push while it is false, so this pipeline's normal push fails until
a full `--all-admins` push runs. That is worth saying and is not the same as "the
firewall is running stale config".

**The version comparison is the authoritative signal**, and a genuinely behind
device still fails — a test pins that the flag cannot downgrade a stale firewall
to a note.

- 659 tests (+2).

## [1.31.0] — 2026-08-06

### `fwgitops device-sync` — is the firewall running what SCM holds?

Drift detection compared Git against SCM. **Nothing compared SCM against the
DEVICE.** So a change could be applied in SCM and never reach the firewall, with
Git and SCM agreeing while the device runs something else — silent, persistent,
and the next successful push by anyone applies it, including someone pushing an
unrelated change.

Observed for real on 2026-08-06: a logical router destroyed in SCM, the push
refused, and the device still forwarding on the deleted route. Nothing in the
pipeline reported it.

Uses the documented endpoints (pan.dev → Configuration Operations → Config
Versions): `/config-versions/running` gives each device's running version,
`/config-versions/candidate` gives the folder's committed history. In sync means
running == newest committed.

**`is_first_push_done: false` is a third state, not a version mismatch.** A
re-onboard resets it while the old running version remains, so a version-only
comparison would call that in-sync. It is not: SCM has no per-admin baseline for
the device and refuses an admin-scoped push, which is precisely what blocked the
route-deletion test.

Exit 2 on behind / never-pushed / unreadable — not a note. Config that exists in
SCM and is not enforced on the firewall is the platform's core claim being false.
Wired into the scheduled drift job.

### Retraction: nobody had staged changes in the way

`config-versions/candidate` returns **committed version history**, not pending
edits — `push.py` documents this from a previous encounter with the same trap,
where a "detect-drift" guard refused forever because it read that list as
pending. Reading it the same way produced a false claim that other admins had
uncommitted work blocking the push, and very nearly led to discarding a candidate
that contained nothing of the sort.

What the data shows: `msetiawan`'s version 70 was COMMITTED, and the device's
running version is 70, four seconds later.

- 657 tests (+10).

## [1.30.1] — 2026-08-06

### `RouteRequest` deletion tested — nothing refuses it, and the device never heard

The prediction held. SCM destroyed the logical router **without complaint**,
where the same operation on a referenced zone returns `409 NON_ZERO_REFS`. A
route has no reference-based backstop: a router with one fewer route is still a
valid object.

Better than feared on one point: `prod-edge` held an OVERRIDE router, and
destroying it reverted to the inherited `ngfw-shared` router with **VRF interface
membership intact** — `$eth-local` and `$eth-internet` survive because the parent
declares them. The failure mode is "loses its default route", not "loses its
VRF".

**The device half was blocked, and how it blocked is the finding.** The push was
refused by SCM's admin-scope guard because other admins have staged changes on
this firewall. So the deletion sat applied in SCM while the device kept
forwarding on the old route.

**That gap is the real result.** SCM's reference check protects the API layer.
NOTHING protects the SCM-vs-device layer: a destroy can succeed in SCM and never
reach the firewall, leaving Git and SCM saying "no default route" while the
device still has one — silently, persistently, and the next successful push by
anyone applies it, including someone pushing something unrelated.

Restored immediately; both roots plan clean and the device kept its route
throughout.

## [1.30.0] — 2026-08-05

### Deletions are visible to the classifier

A deletion was invisible to the entire risk pipeline. `classify` reads the intent
TREE, and a deleted intent is simply absent — so nothing classified it, the gate
never saw it, and no evidence was produced. Terraform was the only stage that
knew, and only at plan time.

So removing a rule that permits traffic and removing a route that carries it were
both **unclassified, unaudited and auto-appliable** — not because anyone judged
them low risk, but because nothing judged them at all.

`fwgitops classify --baseline <tree>` now classifies removals alongside
additions, in the same report and the same gate. Tree-vs-tree rather than git, so
the classifier stays pure and testable without a repository; CI materialises the
base revision with `git archive`.

**The tiers are not the mirror of creation, and that is the point:**

| removal | tier | why |
|---|---|---|
| `allow` rule | LOW | withdraws access — can break what depended on it, opens nothing |
| `deny` rule | HIGH | traffic it blocked may now match a permissive rule below |
| route | HIGH | stops forwarding; nothing refuses it — a router with one fewer route is still valid |
| zone | HIGH | interfaces lose their zone; PAN-OS drops traffic on an unzoned interface |
| interface | HIGH | a device override reverts to the inherited object, which carries no addressing |
| unknown kind | CRITICAL | a default that permits is how a class of change goes unassessed |

**Found building it:** an empty intent tree returned early with "no intent files
found" and exit 0, so a PR deleting EVERY intent bypassed the gate — the largest
possible removal was the one case that could not be blocked.

Fails closed on an unreadable baseline: reporting "no removals" because the
comparison broke is the exact blindness this removes.

Mutation-verified: forcing every removal to LOW fails seven tests.

**Not included, and filed:** evidence bundles for removals (the baseline tree has
the request object, so it is buildable — it needs a `removed` status and a
decision about what "applied" means), and the per-kind deletion contract as an
ADR.

- 647 tests (+12).

## [1.29.0] — 2026-08-05

### ADR-0007 — rule targeting decided

`AccessRequest` targets `environment:` only. No code path changed: `folder:` and
`device:` were already rejected. What changed is that the exclusion is now a
DECISION with its reasoning attached, rather than a behaviour inherited from a
constraint that turned out not to exist.

**The line that decides it:** device scope is for CONFIGURATION; the unit of
POLICY is the folder. An interface address is genuinely per-firewall — two
firewalls cannot share `10.100.2.142/24` — so `InterfaceRequest` must be able to
name a device. A rule that applies to one firewall and not its neighbours is a
policy override, and per-firewall divergence is something an operator reasons
about for as long as it exists.

The rejection message now names the reason, the alternative and the ADR, because
a generic "unknown field(s)" tells an author their field is wrong and nothing
about why — and for a targeting field, why is the whole question.

Two things found while writing it:

- a **second** targeting rejection already existed further down the loader; the
  new block duplicated it and both fired. Consolidated into the original, which
  was better placed.
- with the specific message added, the generic unknown-key sweep reported the
  same key again and buried it. `folder`/`device` are now excluded from that
  sweep, the same treatment `expires` gets in `_load_metadata`.

**Not added:** `folder:` for platform-authored rules. Plausible future need, no
current one, and this repo has deleted three fields in a week that were declared,
stored and never read.

- 635 tests (+2).

## [1.28.0] — 2026-08-05

### `verify-catalog` compares the device's display name

The pilot's SCM display name reset to `PA-VM` during the re-onboard and nothing
noticed. It is cosmetic in itself — and it is a reliable SYMPTOM of a
re-registration, which is not cosmetic at all: the same event destroyed every
device-scope interface override and set `is_first_push_done` back to false, so a
push in that window would have stripped the addressing off a working firewall.

Reported as a note, not a failure. It breaks nothing by itself, and failing a
pipeline over a label is how a check earns the reputation that gets real findings
ignored. The message says what to check: that the device root still plans clean
before pushing.

### `hostname:` renamed to `display_name:` in catalog/folders.yaml

It never held the hostname — the firewall's is `ip-10-100-0-51`, DHCP-assigned
and undeclared. It held the label SCM shows. And it was **parsed by nothing**: a
third decorative field, after `app.folder` and `expires`, sitting in a file that
otherwise drives behaviour.

Now parsed, stored on `FolderHierarchy.device_display_names`, and compared. The
old key is **rejected**, not silently accepted — renaming it quietly would leave
the old spelling looking meaningful while doing nothing, which is the state it
was already in. Declaring one stays optional: absence means "not tracked", not
"mismatched".

Mutation-verified: disabling the comparison fails the test.

### Correction to a claim made earlier today

`PUT /config/setup/v1/devices/{serial}` with `{display_name, folder}` works with
this service account. Earlier attempts sent `display_name` alone and came back
`403 Access denied` — **a missing required field presenting as a permissions
error** — from which the conclusion was drawn that renaming needed the SCM UI or
a device-management role. It did not.

Two notes on the pan.dev page for that endpoint: the path parameter is the
SERIAL, not "the UUID of the resource" as documented (passing the real UUID
returns `500 ... failed to get the device details with serial <uuid>`), and
`folder` is effectively required despite being listed as optional.

- 633 tests (+4).

## [1.27.0] — 2026-08-05

### Model A: an app does not choose the folder

`catalog/apps.yaml` declared `folder:` on every app, `AppDef` stored it, and the
compiler **never read it** — `_target()` has always taken the folder from
`env_map.resolve(environment)`. An app whose folder contradicted its environment
loaded without complaint and the contradiction did nothing.

Removed, and **rejected rather than ignored**: deleting the field alone would
have left every shipped app file looking correct while quietly changing nothing,
the same silent-drop the `expires` retirement had to guard against.

The reason it belongs to the environment: **a rule's folder is a property of the
traffic path, not of either endpoint.** A rule between apps in two folders
traverses both firewalls, so asking an app which folder to use is ambiguous for
most rules. Zone stays on the app, where it genuinely varies — `web-tier` is
`local` and `payments-gateway` is `internet` in the same folder.

### A folder that no firewall inherits is now surfaced

The quietest failure this pipeline can produce: objects compiled into a folder
with no devices beneath it. Compile succeeds, apply succeeds, the push succeeds
*trivially because there is nothing to push to*, and not one packet is filtered.
Every signal green, the rule enforced nowhere.

- `fwgitops compile` prints a WARNING naming the folder.
- `fwgitops verify-catalog` reports it as a note.

**A warning, not a rejection.** ADR-0002 creates the folder BEFORE the firewall
registers to it (the firewall names it as `dgname`), so an empty folder is the
normal state during bring-up and failing would break the documented Day-1 order.
A parent folder is not reported — `ngfw-shared` has no firewall of its own but
inherits down to `prod-edge`, and a warning that fires on the normal case is one
people stop reading.

- 629 tests (+7).

## [1.26.0] — 2026-08-05

### RETRACTION: device scope works for every resource

Three spikes concluded that zones, logical routers and security rules were
folder-scope only. **All three were wrong.** The firewall was in a broken
registration state; after it was offboarded and re-onboarded into SCM, every
resource accepts a device-scope write — interface, zone, logical router, address,
tag and security rule. Reproduced three times with readback and cleanup.

`_load_zone_spec` and `_load_route_spec` rejected `device:` on the strength of
that conclusion, so valid intents were being refused at PR time. Both now accept
it. The `allow_device` mechanism is removed rather than left as dead code
carrying a wrong rationale; it can return if a resource is ever shown to be
folder-only, with evidence gathered against a healthy device.

**Why the control did not catch it.** Every probe used `scm_ethernet_interface`
as a positive control and it passed every time — because it was the one resource
still working while the device was broken. "Interface works, zone does not" read
as *resource-specific* when it was *device partially broken*. A positive control
proves the path is alive; it does not prove the environment is healthy, and it is
worth least when the passing case is itself the anomaly.

**The error message was literally true.** `"Device <serial> doesn't exist"` meant
the device was not registered for configuration. It was dismissed as misleading
because the device reported `is_connected: true` and every GET worked — read and
config-write paths do not share that registration.

The three spike READMEs carry retractions at the top with the original text left
intact below, so the reasoning that produced the wrong answer stays legible.

### Also: the re-onboard wiped SCM's device-scope overrides

The firewall's running config was untouched (interfaces still addressed and
zoned), but SCM lost all three device-scope interface objects — `device=` scope
showed only the inherited folder objects with `layer3={}` and no addressing, and
`is_first_push_done` was back to `false`.

**A push in that state would have stripped the IPs off a working firewall.**
`terraform apply` on the device root recreated the overrides first; only then is
a push safe.

- 622 tests.

## [1.25.0] — 2026-08-05

### Unknown `spec:` keys are rejected

The sharper half of the metadata guard, and the reason it was worth doing
separately. `metadata:` is paperwork — a dropped key there costs an audit trail.
`spec:` is FIREWALL BEHAVIOUR, so a dropped key is a rule that does not do what
it says, and looks fine doing it:

```yaml
spec:
  logging: true      # compiled clean, logged nothing — the field is `log`
```

No plan diff, no warning, no failed apply. Just a rule weaker than the one that
was approved.

All four loaders (AccessRequest, Zone, Interface, Route) now reject unknown
fields and name the ones they accept.

### The allow-lists are pinned to the loaders by an AST test

Both directions are bugs, and they are different bugs: a key the loader READS but
that is missing from the list REJECTS a valid intent — blocking legitimate work,
with an error that blames the author. A key listed but never read is a dead
allowance that lets exactly the typo this guard exists to catch straight through.

**This is not hypothetical.** The first version of the extractor hard-coded the
accessor helpers it knew about, missed `_opt_positive_int`, and produced a
`_ROUTE_SPEC_KEYS` without `metric` — which would have rejected the shipped
default route, whose `metric: 10` has always reached the firewall correctly
(confirmed against live SCM). It was caught by the every-shipped-intent test
added in v1.24.0, not by review.

The test now DISCOVERS accessors instead of listing them: any
`helper(sp, "key", ...)` counts, and helpers taking `sp` are followed. A new
accessor cannot drop out of the audit by being unknown to it.

- 622 tests (+6).

## [1.24.0] — 2026-08-05

### Unknown `metadata:` keys are rejected

They were silently ignored. That is how a field stops working with nobody
noticing: a typo like `justifcation:` at least fails, because the required field
then reads as missing — but `tickets:`, or a field retired in a later version,
reads as ACCEPTED and does nothing.

The `expires` retirement made it concrete. Removing that field from the schema
alone would have turned every existing `expires:` into a no-op, which is why it
needed an explicit rejection. This closes the class rather than that instance.

```
metadata: unknown field(s) ['tickets']; expected ['id', 'justification',
'requested', 'requester', 'ticket']. Unknown keys are rejected rather than
ignored — a silently dropped field looks exactly like one that works.
```

`expires` keeps its OWN message naming the device-enforced alternative; folding
it into a generic unknown-key list would throw that away exactly when someone
needs it.

A test pins `_METADATA_KEYS` to the `Metadata` dataclass, because a field added
to one and not the other would make every intent using it fail — with an error
blaming the author rather than the schema. Another loads every shipped intent, so
a validation change that rejects this repo's own tree fails here rather than on
the next PR someone opens.

**Not covered, and filed:** `spec:` blocks still ignore unknown keys. That is the
larger surface — `spec` is where firewall behaviour lives, so a dropped key there
is a rule that does not do what it says (`logging: true` compiles clean and logs
nothing; the field is `log`). Five loaders, each needing its own allowed set
derived from its dataclass, and getting one wrong rejects a currently valid
intent.

### Fixed: `terraform plan` lacked the provider's concurrency guard

`apply.yml` has passed `-parallelism=1` from the start, with a comment that the
scm provider cannot handle concurrent token acquisition. Neither plan step did.

A plan REFRESHES every resource, so a folder with ~19 tag objects plus rules,
zones and routers issues exactly that concurrent burst. It surfaces as an
intermittent `403 Forbidden {"msg":"Access denied"}` reading an `scm_tag` — which
reads as a permissions problem and is not one, and which passes on a re-run, so
it looks like flakiness rather than a missing flag. Caught in CI on this PR;
`pr-validate` and `drift-detect` now match `apply`.

- 616 tests (+5).

## [1.23.0] — 2026-08-05

### `expires` removed from the intent schema entirely

v1.22.0 stopped writing it to the firewall. This removes the field: from
`Metadata`, from `ManagedMeta`, from evidence bundles, and from all four intent
files that set one.

It modelled a lifecycle this platform does not run. The date never reached a
device, no job ever removed an expired rule, and on a Day-1 kind it was parsed
and dropped entirely because evidence bundles are `AccessRequest`-only. A field
that means nothing is worse than a missing one — a reader assumes it means
something, and the evidence bundle asserted a date nobody honoured.

**REJECTED, not ignored.** The loader drops unknown metadata keys silently, so
deleting the field alone would have turned every existing `expires:` into a
no-op — the "compiles clean, does nothing" failure this codebase treats as a bug.
An intent still carrying one now fails at PR time with a message saying why and
pointing at the device-enforced alternative.

A leftover `gitops:expires:` TAG is now ignored rather than parsed. No live rule
carries one, and treating it as malformed would fail closed loudly — turning a
stale label into an incident.

Follow-through in `docs/DESIGN.md`, which promised things that now cannot happen:

- the expiry-auto-rollback section is replaced by a statement that expiry is not
  modelled, and why
- the rollback table's `Expiry` row is gone
- **task T11 (scheduled expiry job) is marked DROPPED** rather than left looking
  merely unstarted
- the classifier signal *"permanent rule (no expiry) above a sensitivity
  threshold"* is dropped — every rule is permanent now, so it would fire on all
  of them and mean nothing

PAN-OS keeps real device-enforced expiry (`scm_security_rule.schedule` →
`scm_schedule.non_recurring`) if the requirement ever returns. Noted with the
catch: a lapsed *allow* stops matching and traffic falls through to whatever is
below it, so it is fail-closed only if rule ordering says so.

- 611 tests (+1).

## [1.22.0] — 2026-08-05

### The expiry tag is no longer written to rules

`metadata.expires` used to become `gitops:expires:<date>` — a real `scm_tag`
object, attached to the rule, pushed to the firewall. It is now not written at
all.

**It is CI expiry, not rule expiry.** Nothing on the device acts on it: PAN-OS
stores the tag and ignores it. So it shipped a date that LOOKED like a control
and was not one, which is the expensive kind of metadata — a reader in the SCM UI
reasonably assumes something enforces it, and the evidence bundle asserts an
expiry nothing honours.

A rule's tags describe what the rule IS. Expiry describes what this pipeline
intends to do with the request later: a property of the request, not of the
firewall object. It stays in the intent YAML and the evidence bundle.

Real device-enforced expiry does exist — `scm_security_rule.schedule` pointing at
an `scm_schedule` with `non_recurring` date ranges. A tag was never going to be
it. Not wired; a separate decision.

`parse_managed_meta` still READS the tag, so rules tagged before this change are
understood rather than treated as malformed — which fails closed loudly and would
turn a cosmetic change into an incident.

Applied to the live pilot: three rules lost the tag, both tag objects are gone
(21 -> 19), and the device confirms zero `gitops:expires` with `managed`, `req`,
`section` and `ticket` all still present.

**Consequence, accepted knowingly:** an expired-rule check can no longer be
answered from live state alone. It must read intent YAML, which says what SHOULD
be there rather than what IS.

### Found doing it: tag removal and tag destruction are unordered

Terraform destroyed the `scm_tag` before updating the rules that referenced it,
because after the change the rule's config no longer references it — the edge
that ordered creation vanishes exactly when destruction needs it. SCM refused
(`409 NON_ZERO_REFS`), so nothing was corrupted, but the apply failed and
`-target` does not help. **This is latent for any tag VALUE change**, e.g. a
corrected ticket number; it has never been hit only because no tag value has ever
changed on a live rule. Filed with the analysis, including why the obvious
`depends_on` fix is the pattern this module already removed once.

- 610 tests (+3).

## [1.21.1] — 2026-08-05

### `007955000893662` removed from both catalogs

It left SCM and was fenced off with `targetable: false` as a stopgap. Now
deleted from `catalog/folders.yaml` and `catalog/interfaces.yaml`, so
`verify-catalog` reports **zero** notes.

That is the point of removing it rather than leaving it acknowledged: a check
that prints a known-stale entry every run is one people stop reading, and this
entry was the only reason it was ever noisy.

The `site_specific` marking on `dmz` stays. With one firewall it changes nothing
and looks removable; it earns its keep when a second firewall arrives without a
DMZ port, where the alternative is a coverage-test failure or a guessed port. The
test asserting that marking is meaningful is now conditional on there being more
than one firewall — it was vacuous on a one-firewall estate and would otherwise
have failed merely because the estate shrank.

## [1.21.0] — 2026-08-05

### `fwgitops verify-catalog` — the catalog can no longer lie quietly

`catalog/folders.yaml` is a hand-maintained mirror of a hierarchy that changes
underneath it. It is declared rather than read live on purpose, so the compiler
and classifier stay pure — but purity buys determinism, not truth, and nothing
was checking the truth.

It had already gone wrong twice, in opposite directions: device serials listed as
targetable child FOLDERS (v1.11.0), and a firewall that left SCM entirely while
the catalog kept listing it as targetable with port mappings (2026-08-05). Both
produce the same failure — an intent that compiles clean and dies at apply,
having passed every compile-time check, because none of them look here.

Read-only, wired into the PR gate and the scheduled drift job. Catches:

- declared but **absent** from SCM
- declared as a FOLDER where SCM reports `on-prem` (a DEVICE) — `folder=<serial>`
  is rejected on write
- a folder under a different **parent** — config inherits down the tree, so the
  blast radius this repo records would be wrong
- a firewall under a different parent — its zones, routes and rules come from a
  folder this repo is not managing

Two judgement calls, both about staying worth reading:

- **`targetable: false` is an acknowledgement, not a failure.** An entry the
  operator has already fenced off is reported and exits 0. Failing anyway trains
  people to ignore the check, which is how a real divergence gets waved through.
- **Objects in SCM the catalog does not mention are not reported.** Prisma Access
  built-ins are deliberately unmanaged; flagging them every run would make this
  noise.

**Verified against the live tenant by mutation:** with `catalog/folders.yaml`
restored to its pre-2026-08-05 state, it exits 2 and names all three stale
entries. It would have caught the bug that motivated it.

Fails closed on an empty read and on a transport failure — a check that passes
when it could not reach what it checks is worse than no check.

This also **unblocks v2.0 re-parenting**: a move surfaces as a parent divergence,
which is now blocking, so an out-of-band re-parent is caught rather than believed.

- 608 tests (+12).

## [1.20.0] — 2026-08-05

### `fwgitops scaffold-root` — the last manual step in greenfield

A new folder needed ~260 lines of `variables.tf` hand-copied with every nested
attribute right. Getting one wrong does not fail: Terraform DISCARDS an
undeclared object attribute at the module boundary silently — no warning, exit 0
(ADR-0004, HOLE 3) — so a drifted root quietly stops delivering part of every
intent.

So `variables.tf` is now GENERATED FROM THE MODULE, types copied verbatim, with
only two deliberate differences: maps default to `{}` so `plan` works for a scope
with nothing compiled into it yet, and `folder` defaults to the scope's SCM
folder.

`--check` (wired into both workflows) and `--sync` close the other half. Adding a
module variable used to break every root by hand — it happened on 2026-08-05,
when the module gained `folder_interfaces`. The contract tests DETECT that;
generation PREVENTS it. **The tests were left untouched on purpose**: they are
the independent verification, and a generator marking its own homework is worth
little.

Details that are load-bearing rather than decorative:

- The provider pin is read from the module's `versions.tf`. Roots and module
  drifting apart has broken CI here before (roots on `1.0.12-beta.4`, module on
  `~> 1.0`, which cannot even *select* a pre-release). A naive `version = "..."`
  search matches `required_version` first and pins the provider to the Terraform
  constraint — a valid-looking string that nothing downstream complains about, so
  the block is scoped and a test asserts the result is not `>= 1.6`.
- A DEVICE root's `folder` variable is its CONTAINING folder, never the serial:
  the module scopes `scm_tag` with it, tags are folder objects even when the
  interface is a device override, and SCM rejects `folder=<serial>` outright.
- `main.tf` is written ONCE, never regenerated. It carries hand-written
  reasoning, and a root's backend points at real state — silently rewriting one
  is how a state file gets orphaned.
- `default` inside `optional(...)` is not a variable default. Stripping one would
  truncate a TYPE, which is the exact damage this prevents. Tested.

Verified by scaffolding a real root: `terraform fmt`, `init` and `validate` all
clean, and the contract tests picked it up automatically. Both existing roots
were `--sync`ed and still plan clean against live SCM.

**Greenfield is now:** create the folder in `bootstrap-scm-folder` (it must
precede the firewall's `dgname` registration), `scaffold-root`, add the folder's
roles to `catalog/interfaces.yaml`, open a PR.

- 596 tests (+9).

## [1.19.0] — 2026-08-05

### Folder interface variables move out of bootstrap — greenfield, mostly

A folder-scope zone can only bind an interface object that exists at that scope
(binding a literal port is refused as an invalid reference). `$eth-local` and
`$eth-internet` exist only because they are SCM defaults inherited from
`ngfw-shared`, so a NEW role — or a new folder wanting one — had nothing to bind.

`$eth-dmz` was created by hand in `bootstrap-scm-folder` in v1.18.0. That was
wrong, and the reason is CADENCE, not ownership: bootstrap is run-once with local
`.gitignore`d state, so its state lives on exactly one machine. Every later
interface addition would have been a manual apply from that machine — no PR plan,
no risk classification, no evidence bundle, invisible to drift.

Now: declared in `catalog/interfaces.yaml` under `create_in: {folder: port}` and
materialised by **`fwgitops folder-interfaces`** into the folder's CI-owned root,
sharing the remote state its zones and rules already use. The permission boundary
is unchanged — the catalog is platform-maintained and changed by PR, so a
requester still cannot conjure a port by filing an intent.

`$eth-dmz` moved by `state rm` + `import`, NOT destroy-and-recreate: a live zone
binds it, and destroying it would have taken `dmz` off the firewall. The only
resulting diff was the management comment.

Two constraints fall out of the data model, both fail-closed:

- **Opt-in, never inferred.** Listing an inherited SCM default under `create_in`
  would SHADOW the shared object with a per-folder copy, silently re-pointing the
  interface every firewall in that folder resolves that role through. A test
  forbids `local` and `internet` appearing there.
- **One folder variable cannot be two ports.** If a folder's own firewalls map
  the role differently, `folder-interfaces` reports and writes NOTHING rather
  than picking one — choosing would send the other firewall's traffic out the
  wrong wire while every check stayed green.

### `007955000893662` is gone from SCM, and the catalog did not notice

It vanished from `GET /config/setup/v1/folders`; `catalog/folders.yaml` went on
listing it as targetable with port mappings. An intent naming it compiled clean
and would have died at apply. Marked `targetable: false` as a fail-closed
stopgap — but nothing DETECTS the next one, and a catalog-vs-SCM check is now
filed as the prerequisite for folder moves (v2.0), since re-parenting is exactly
this kind of hierarchy change.

Two tests silently depended on that firewall being targetable and were rewritten
against synthetic fixtures — they asserted properties of the loader, so they
should never have leaned on the shipped catalog to stay in a particular state.

### Also

- The module merges `folder_interfaces` with `interfaces` into one `for_each`.
  They are separate VARIABLES because both arrive as auto-loaded tfvars and
  Terraform REPLACES a variable set twice rather than merging it — one name would
  let whichever file loads last erase the other, with no diagnostic. The merge is
  safe because folder variables are `$`-prefixed and device interfaces are not;
  `folder-interfaces` asserts that rather than assuming it.
- The root/module contract tests caught the first attempt (which merged in the
  root) and were left untouched — the wiring was wrong, not the guard.
- `default_value` is now wired in the module; it was previously unwired, so a
  folder variable would have been created pointing at no port.
- **Not closed:** a brand-new folder still needs its Terraform root scaffolded
  before `compile` emits into it. Greenfield is closer, not finished.
- 587 tests (+9).

## [1.18.0] — 2026-08-05

### ZoneRequest reached a firewall — the last unverified Day-1 kind

Built since v1.2.0, never once seen on hardware: this tenant's zones pre-exist in
`ngfw-shared` and self-attach, so every green apply proved the CHAIN, not the KIND.
Zone `dmz` is a name that existed nowhere on the tenant, so its presence in the
device's pushed config is attributable to GitOps and nothing else.

```
ethernet1/2   17   1   dmz   N/A   0   10.100.1.110/24

dmz { network { layer3 ethernet1/2;
                log-setting log-best;
                zone-protection-profile best-practice; } }
```

Full field fidelity, and the `$eth-dmz` variable resolved to the physical port on
the way down.

### Zones are folder-scope only — `device:` now rejected at PR time

`spike/zone-device-scope`. SCM refuses a device-scope zone with "Device <serial>
doesn't exist" while the SAME device-scope write of an ethernet interface on the
SAME firewall succeeds — the control that makes this resource-specific rather
than a property of the device. The provider documents `device` for `scm_zone`;
the API disagrees. NOT a provider defect: the identical raw REST call fails
identically with no Terraform involved.

Second of four Day-1 resources to behave this way (after `scm_logical_router`),
so folder-only is now the default assumption for a network resource.

### `site_specific` interface roles

`dmz` exists on one firewall, not both. The coverage test asserted every role
maps every targetable firewall — right for `local`/`internet`, wrong for a port
that is one site's wiring. A role may now declare `site_specific: true`, which
changes what the test EXPECTS and nothing about what is ENFORCED: `resolve()`
still fails closed for an unmapped firewall, and a test asserts exactly that.

### Zone deletion tested end to end — it fails closed

Run for real against the pilot, with the zone AND a referencing rule committed on
the device first. Deleting a REFERENCED zone is refused by SCM at the API:

```
409  NON_ZERO_REFS
"Another entity is currently referencing this object ... Reference:
 container -> prod-edge -> pre-rulebase -> security -> rules
 -> handmade-refs-dmz -> from"
```

The destroy fails loudly, the zone survives in SCM and on the device, and the
half-applied candidate config the TODO feared never happens — the delete never
reaches the firewall. This is the backstop for the case
`check_zone_consistency` cannot see, since it only covers rules in Git.

Unreferenced, it deletes cleanly and the interface survives ADDRESSED BUT
UNZONED. PAN-OS drops traffic on an unzoned interface, so that fails closed too.

The push job reported `success` ~90s before the device reflected it — the same
false-signal window as ever.

### Compile now deletes tfvars it no longer produces

Removing the last intent of a kind left the previous `*.auto.tfvars.json` on
disk; Terraform auto-loaded it and silently re-asserted the deleted object. CI
was always correct (files are gitignored, clean checkout), so this only bit
someone verifying a deletion locally — with a confident wrong answer. Only a
registered kind's exact filename is removed; a hand-maintained file is left
alone.

### Also

- `$eth-dmz` declared in `terraform/bootstrap-scm-folder` — a folder-scope zone
  can only bind a variable that exists at that scope, and no Day-1 kind creates
  one. Boundary recorded in TODOS.
- `RouteRequest` deletion is still untested, and a route is what an outage runs
  through — the same experiment is worth repeating there.
- 578 tests (+7).

## [1.17.0] — 2026-08-04

Cross-kind ordering — the last unbuilt piece of ADR-0002.

### Declared in the registry, not hard-coded
`KindHandler.depends_on_kinds` states each kind's requirements, and
`kind_apply_order()` topologically sorts them, tie-broken alphabetically so two
runs agree. A build that is not reproducible is not ordered, it is lucky.

```
InterfaceRequest -> ZoneRequest -> RouteRequest -> AccessRequest
```

### It exists because the chain SPANS ROOTS
Inside one root Terraform orders by resource reference and does it better —
`scm_security_rule` already references `scm_zone.this[z].name`. But interfaces
are DEVICE-scoped while zones, routes and rules are FOLDER-scoped, so they live
in separate states no single graph covers. That is the whole gap this fills.

### `fwgitops apply-order`
Prints Terraform roots in dependency order; the apply workflow consumes it.
Previously it ran `for dir in terraform/*/` — alphabetical. On this tenant
`device-<serial>` sorts before `prod-edge`, so interfaces happened to apply
before what depends on them: **correct by accident**, and it would have inverted
silently on a rename.

### Fails closed, three ways
A dependency cycle; a dependency naming an unregistered kind; and kinds
**interleaved across roots** such that no whole-root order satisfies them — that
last needs per-kind applies, so it exits 2 naming the conflict rather than
picking a sequence that looks like success.

`fwgitops kinds --order` exposes the chain for scripting. The default remains
alphabetical, unchanged.

571 tests (+10).

## [1.16.0] — 2026-08-04

`enrich` narrows to ORDERING only. Terraform owns the fields.

### One writer per field
v1.15.0 wired `application`, `profile_setting`, `log_setting`, `source_user`,
`category`, `negate_*`, `log_start` and `description` into the module, on
provider 1.0.12-beta.4. `enrich` was still writing all of them too.

Two writers for one field is the ambiguity that produced the `profile_setting`
P1 in the first place. And the redundant write is not harmless: it would
**silently repair a field Terraform failed to set**, so a regression in the
module would never surface — the pipeline would stay green while the mechanism
that is supposed to be authoritative had stopped working.

Pass 1 of `enrich_folder` no longer PUTs. `_merged_body` is deleted rather than
left as authoritative-looking dead code.

### What stays, and why it cannot move
Before/after ordering. An anchored move needs the anchor's UUID —
`scm_security_rule.this[<key>].id` — which inside a single `for_each` block is a
self-reference Terraform rejects with `Error: Cycle`. A Terraform limitation,
not a provider one: the SCM move endpoint works when given the UUID.

`top` / `bottom` need no anchor and are honoured through `relative_position`.

### Kept deliberately
The fail-closed existence check. `enrich` must never run against a folder whose
skeleton did not apply, and that guard is independent of what it writes.

561 tests — six that asserted `enrich` PUTs those fields are replaced by three
asserting it does NOT, that it still orders, and that it still fails closed.

## [1.15.0] — 2026-08-04

Adopts scm provider **1.0.12-beta.4**, which writes the security-rule fields
1.0.11 silently dropped — closing a live security gap.

### The gap
Every `prod-edge` plan wanted to change five rules with no pending intent
change. `source_user` is optional-NOT-computed, so absent config meant REMOVE,
and `REQ-2026-07302` carried `profile_setting={group: [best-practice]}`. An
untargeted apply would have cleared it: the rule keeps allowing `ssl`/
`web-browsing` outbound and **stops inspecting it**. The plan called that
`(known after apply)`.

### The fix came from the provider's own example
It sets `category = ["any"]` and `source_user = ["any"]` EXPLICITLY. Omission is
not "leave alone". The intent model already carried both; the compiler simply
did not emit them.

Now wired: `log_setting`, `profile_setting`, `description`, `log_start`,
`source_user`, `category`, `negate_source`, `negate_destination`. `prod-edge`
plans clean — `0 to change` on the rules, verified on the device that
`best-practice` and both log profiles survived.

### Pinned EXACTLY, because it is a pre-release
`version = "1.0.12-beta.4"`, not `~> 1.0`. A floating constraint would drift off
a pre-release in either direction without anyone choosing to.

### Still with `enrich`, and why
Before/after ordering. An anchored move needs `target_rule` as the anchor's
UUID, which inside one `for_each` block is `scm_security_rule.this[<key>].id` —
a self-reference Terraform rejects with `Error: Cycle`. `enrich` resolves it
over REST after apply.

`position` / `relative_position` are honoured by the provider but deliberately
NOT wired yet: the compiler defaults every rule to `bottom`, so wiring them
would move five live rules at once, and rule order is policy. Needs its own
probe of "move an EXISTING rule".

564 tests.

## [1.14.0] — 2026-08-03

`interface:` names a ROLE, resolved per scope by `catalog/interfaces.yaml`.

### A port number does not belong in an intent
The same interface has two names in SCM and which is correct depends on the
scope being written (ADR-0005):

```
folder=ngfw-shared   $eth-local (default_value: ethernet1/4)   35479f59-…
device=<serial>      ethernet1/4                               35479f59-…
```

An intent hardcoding either is wrong somewhere: `ethernet1/4` breaks when it
targets a folder, `$eth-local` breaks when it targets a firewall. Worse, the
physical name is a property of the AWS topology — it changed during this
release and would have silently invalidated every intent naming it.

So an intent now says `interface: local` and the catalog resolves the role for
whichever scope it targets, at LOAD time, exactly as `catalog/routers.yaml`
supplies VRF membership. The compiler stays pure and the requester never types
a port.

Fail closed throughout: an unknown role is rejected with the known ones listed,
a role with no mapping for the target firewall is rejected rather than guessed,
and a **missing** catalog makes `interface:` unusable rather than falling back
to the literal — that fallback would have been the hardcoded-port problem
wearing a catalog.

### The mapping is the cost driver
Recorded in the catalog itself. Naming `ethernet1/3` and `ethernet1/4` forces
ENIs at device index 3 and 4, hence a 5th ENI, hence a 16-vCPU instance — which
also auto-scaled the licence from `VM-SERIES-4` to `VM-SERIES-16`. Mapping the
same roles to `ethernet1/1` / `ethernet1/2` would fit 1 mgmt + 2 dataplane on
`m5.xlarge`, which is what a production firewall here actually needs.

Changing that is now a catalog edit rather than a rewrite of every intent —
which is the point.

564 tests.

## [1.13.0] — 2026-08-03

`fwgitops push --device <serial>` — and the **first GitOps-managed data-plane
change applied and pushed to live hardware**.

### Pushing a firewall
pan.dev documents `devices` on the push body ("The target devices for the
configuration push") alongside `folder`. A device-scope override belongs to the
firewall, so pushing its folder would be the wrong instrument — it would commit
whatever else is staged there rather than the one change intended. Exactly one
of `<folder>` / `--device`, and the wire shape is asserted in a test because a
wrong key would fail as a silent no-op push.

### First hardware change
`intent/prod/edge-fw-4453/REQ-2026-0801.yaml` — `ethernet1/4` on
fw-prod-edge-4453 addressed `10.20.0.1/24`, targeted with `device:`, classified
**HIGH `interface_becomes_addressed`**, applied and pushed (job 126,
`CommitAndPush` FIN/OK, "Configuration committed successfully").

Isolation held exactly as `spike/device-override-probe` predicted: the firewall
got a new override object, while the other firewall and `ngfw-shared` were
byte-identical to a baseline captured before the apply. `terraform plan` reports
converged.

The existing inherited zone `local` already references `$eth-local`, so no
`ZoneRequest` was needed — the Day-1 gap on this tenant is addressing and routes,
not zones.

### Known gap found doing it
Pushing a device with nothing staged returns a normal success job rather than the
no-op SCM reports elsewhere, so `status="noop"` is unreachable on this path and
repeat pushes mint empty commit jobs. Tracked in `TODOS.md` (P2).

557 tests.

## [1.12.1] — 2026-08-03

**Fixes a fail-open the v1.12.0 Scope change introduced.** Found while preparing
the first hardware change, before it was applied.

### A device-scoped change was reported LOW with no checks
`interface_becomes_addressed` (HIGH) distinguishes "puts the interface on a
network" from "edits an existing address" by looking it up in live state. It
keyed on `.folder`, which is **None** for a device-scoped object — so the lookup
always missed, the check never fired, and putting a production firewall's
interface on a network for the first time classified LOW.

v1.12.0 moved grouping, drift keys and the output path onto `Scope` and left the
classifier keying on `.folder`. All three now build the same key
(`_scope_key` == `Scope.key`), asserted by a test, because that is the seam where
a silent miss is invisible.

### `fwgitops snapshot --device <serial>`
Without it the classifier had nothing to compare a firewall's objects against, so
the check could never fire on real hardware regardless of the fix above. Rows are
stamped `scope: device:<serial>`, matching what drift and the classifier look up
by. Exactly one of `<folder>` or `--device` is required.

### Folder fan-out is deliberately skipped for a firewall
Targeting one firewall is the narrowest act available — a device write creates a
per-device override and reaches nothing else. `_blast_radius` now returns nothing
for a device scope on purpose, rather than by accident via `folder=None`.

Verified against the live tenant: `classify` reports the first hardware change
`HIGH interface_becomes_addressed`, where before the fix it read `LOW -`.

554 tests.

## [1.12.0] — 2026-08-02

`device:` targeting — a Day-1 intent can name **one firewall**. ADR-0006
addendum.

### The firewall is the last level of the hierarchy, addressed differently
In SCM config inherits `All → ngfw-shared → prod-edge → <firewall>`, so a
firewall IS a hierarchy member — but it is addressed `device=<serial>`, never
`folder=<serial>`. v1.11.0 conflated the two; v1.11.1 over-corrected by deleting
firewalls from the hierarchy. Both halves are now modelled: `catalog/folders.yaml`
lists firewalls under `devices:` beneath their folder, and the Day-1 kinds take
**exactly one** of `folder:` / `device:` / `environment:`.

Putting a serial in `folder:` — or a folder in `device:` — is rejected with a
message naming the right field, so the v1.11.0 mistake is caught at the
requester's door rather than at apply.

### A firewall gets its own Terraform root
Probed, not assumed (`spike/device-override-probe`): a device-scope write to an
inherited object creates a **per-device override** with its own id, leaving the
shared object and the other firewall untouched. Two objects means two states, so
a `device:` intent compiles to `terraform/device-<serial>/`. Sharing a root would
let one scope's plan destroy the other's overrides.

Compiled objects now carry a `Scope` (folder **or** device) rather than a bare
folder string; grouping, the output path, drift keys and `routers.yaml` keys all
follow it.

### `tests/test_tfroots.py`
Every Terraform root is checked against the module: same variables, declared
**structurally** identically (attribute paths via `declared_object_attributes`,
so comments may differ but types may not), and every variable wired into the
module call. The roots are copies, and that duplication is where HOLE 3 returns —
`prod-edge`'s own `security_rules` block carries a comment recording exactly that
happening. Mutation-proven against both a dropped attribute and an unwired
variable, and it covers a new root the moment one exists.

549 tests.

## [1.11.1] — 2026-08-02

**Corrects a wrong claim shipped in v1.11.0.** A device is not a folder.

### Device entries removed from `catalog/folders.yaml`
`GET /config/setup/v1/folders` returns two kinds of entry, told apart by `type`:
`container` is a real folder, `on-prem` is a **device** (carrying
`serial_number` and `model`). v1.11.0 read the two `on-prem` entries parented to
`prod-edge` as per-device folders, listed them as children, and marked them
`targetable: true`.

They are not folders:

* `folder=007955000894453` → **400 API_I00013, "Folder … doesn't exist"**
* the same serial works as `device=`, returning `ethernet1/3` / `ethernet1/4`
* pan.dev documents `folder` / `snippet` / `device` as three separate query
  params; the Terraform provider says "exactly one of" on every resource

An intent naming a serial **compiled clean and would have failed at apply**. It
is now rejected at compile time, and a test asserts device serials stay out of
the catalog.

### v1.11.0's "blast radius fix" was itself the bug
That release claimed to fix an understated blast radius by giving `prod-edge`
two child folders. The original `children: []` was correct — `prod-edge` has no
child containers. Its two firewalls are devices attached to it, and a change
there reaching both of them is the folder's purpose, not a hidden fan-out. The
catalog and its test are restored.

### Still unsolved: targeting one firewall
It needs a `device:` scope. The resources support it (`scm_zone`,
`scm_ethernet_interface`, `scm_logical_router` all take `folder`/`snippet`/
`device`); this platform does not implement it. A design decision, not a catalog
entry.

Everything else in v1.11.0 stands: `folder:` on the Day-1 kinds, `environment:`
on `AccessRequest`, exactly one of the two, targetability enforced at compile
time, and the `AccessRequest`-ignores-`folder:` fix.

540 tests.

## [1.11.0] — 2026-08-02

The Day-1 kinds now name their target folder directly. See ADR-0006.

### `folder:` on InterfaceRequest / ZoneRequest / RouteRequest
`environment:` resolves 1:1 to a folder, so it could not name a DEVICE folder at
all — and SCM parents one under `prod-edge` per onboarded firewall, which is the
tightest scope that still reaches real hardware. Worse, the only way to express a
new target was to edit `catalog/environments.yaml`, turning a one-off targeted
change into a platform-config PR.

`AccessRequest` is unchanged and keeps `environment:` — app teams should never
need to know SCM topology. Different author, different addressing; ADR-0001's
principle is that kinds declare capability rather than fake uniformity.

Day-1 kinds take **exactly one** of `folder:` / `environment:`.

### Guarded by the catalog, not the classifier
`catalog/folders.yaml` gains `targetable: true|false`. An intent naming an
unknown or non-targetable folder is **rejected at compile time** — not tiered up.
The `folder_with_children` check still fires HIGH, but HIGH is *approvable*, and
a write to a shared parent like `ngfw-shared` should not be one rubber-stamp away
from reaching every device at once. Fail closed throughout: unknown folders are
not targetable, and a **missing** catalog makes `folder:` unusable rather than
unchecked.

### ~~Fixed: the shipped folder hierarchy understated production blast radius~~
> **RETRACTED in v1.11.1.** This "fix" was itself the bug — the entries taken for
> per-device folders are `on-prem` DEVICE entries, and `prod-edge: children: []`
> was correct all along. See v1.11.1 above.

`catalog/folders.yaml` declared `prod-edge: children: []` while SCM has had two
device folders under it all along. The classifier reads that file, so **changes
to the production folder scored as reaching no descendants when they in fact
reach both firewalls.** Understating blast radius on the production folder is the
worst direction to be wrong in. A test asserted the stale shape; it now asserts
the live one.

### Fixed: `AccessRequest` silently ignored `folder:`
It was an unknown key, so an AccessRequest that copied `folder:` from a Day-1
example landed in whatever `environment` resolved to while its author believed
otherwise — a silently wrong target. Now rejected with a message naming
`environment:`.

538 tests.

## [1.10.0] — 2026-08-02

`RouteRequest` (ADR-0001 kind #4) closes ADR-0002's ordered Day-1 chain:
`InterfaceRequest → ZoneRequest → RouteRequest → AccessRequest` is now
expressible end to end.

### HOLE 3 was passing VACUOUSLY for every list-of-object attribute
Found while building this kind, and the more important half of the release.
`_emitted_paths` recursed into dicts but **not into lists**, so a
`list(object(...))` attribute contributed only its own path and nothing beneath
it was ever compared against the declaration. For `routers` the check looked at
`{name, folder, vrf}` and **never once at a static-route field** — four levels of
type that Terraform would have discarded silently, which is precisely the hole
the check exists to close. It also applied to `interfaces` as shipped in v1.8.0.

`declared_object_attributes` collapses the list level (`vrf.name`, not
`vrf.*.name`), so the emitted side now collapses it too and the two line up.
Mutation-proven: deleting `admin_dist` four levels deep from the declaration is
caught. Re-run against the shipped kinds, `zones` and `interfaces` are clean —
the gap hid no live defect, but it was hiding it by not looking.

### One intent per route; the compiler aggregates
Unlike every other kind, one intent does **not** map to one object. A static
route lives at `vrf[].routing_table.ip.static_route[]` inside
`scm_logical_router`, and that same object also carries the VRF's **interface
membership**. Terraform manages whole objects, so writing a router without that
membership would strip the interface list off the object every packet traverses.

`catalog/routers.yaml` declares membership; it is resolved at **load** time into
`RouteSpec.vrf_interfaces`, so the compiler stays pure (no live reads — the same
intents always compile to the same output). `route_tfvars` re-asserts it and
rejects folder-spanning routers, disagreeing membership, and duplicate route ids.

### Risk
`classify_route` adds `default_route` (HIGH — a `0.0.0.0/0` route decides where
all unmatched traffic goes) and `router_becomes_locally_owned` (HIGH — the first
route against an inherited router creates a local override, moving ownership).
Routes are the first kind whose failure mode is an **outage** rather than a
no-op.

### Provider fidelity: probed, faithful
`scm_logical_router` was probed against the live tenant before this kind was
declared safe to apply — created in `GitOps` (zero devices, nothing inherits),
read back over the SCM API, destroyed. **All seven checked paths honored, four
levels deep**, and a re-plan showed no phantom diff (which is how the
`scm_security_rule` problem first surfaced). So `RouteRequest` needs no `enrich`
subsystem. Kit and results: `spike/router-probe/`.

The record is four for four at catching what inference would have got wrong or
merely guessed — `scm_security_rule` drops fields; `scm_zone`,
`scm_ethernet_interface` and `scm_logical_router` do not. Fidelity is per
resource type: probe before building the next kind, do not extrapolate.

524 tests.

## [1.9.0] — 2026-08-02

Closes the gap v1.8.0 shipped with: the registry declared `drift_engine="state"`
for `InterfaceRequest`, but the drift engine only knew about zones. **The
registry made a claim the code did not keep.**

### State drift is registry-driven
`declared_zone_state` → `declared_state(handler, objs)`, built from the kind's
own registered `tfvars` emitter. A kind declaring `drift_engine="state"` is
covered the moment it registers — no per-kind function, and the drift comparison
cannot disagree with what Terraform applies about what an object should look
like.

`fwgitops drift` takes `--state-snapshot` (repeatable) in place of
`--zones-snapshot`, and reports per kind.

### Snapshots stamp their kind
`fwgitops snapshot` records `kind` on every row, and drift **refuses** a snapshot
without it rather than guessing — mis-attributing a snapshot would compare it
against the wrong declared set entirely.

### `fwgitops kinds`
Lists registered kinds, `--state-drift` for those that cannot carry tags. Lets
`drift-detect.yml` enumerate them, so **adding a kind needs no workflow edit**.

**Tests: 491 → 496.**

## [1.8.0] — 2026-08-02

**`InterfaceRequest` — intent kind #3**, and the first kind added since the
registry landed. Designed in ADR-0005, built once all four of its prerequisites
were met.

### What it does
CONFIGURES an existing interface rather than creating one. On the pilot tenant
the interfaces already exist as folder-scope variables (`$eth-local`) with
`layer3` empty on every one — what an `InterfaceRequest` supplies is the
addressing.

```yaml
kind: InterfaceRequest
spec:
  environment: prod
  interface: "$eth-local"
  ip: ["10.20.0.1/24"]     # or: dhcp: true — exactly one
  mtu: 1500
```

Exactly one addressing mode is required. The provider says so, and the loader
rejects violations at PR time rather than letting the device commit do it.

### The registry paid off
Adding this kind was **one `REGISTRY` entry** driving compile, tfvars emission,
classification, report labelling and snapshotting — plus a Terraform variable and
resource. It is the first kind not wired by hand into eight places.

`run_classify` and the snapshot command are now generic over the registry, so a
future kind is classified and snapshottable the moment it is registered.
`snapshot-zones` becomes `snapshot <kind> <folder>`; `classify --zones-snapshot`
becomes `--state-snapshot` (repeatable).

### Risk
- `interface_becomes_addressed` (HIGH) — assigning addressing where `layer3` was
  empty puts the interface **on a network**. Editing an existing address changes
  something already live. Not the same act.
- `folder_with_children` (HIGH) — shared with every kind. The env map decides
  which folder an interface change targets: `prod` → `prod-edge` is a local
  override affecting production only, while pointing an env at `ngfw-shared`
  reaches the sandbox too and is tiered up accordingly.

### Known gap
`fwgitops drift`'s object engine is still zone-specific, so interfaces have no
drift coverage wired even though the registry declares `drift_engine="state"`.
Tracked in `TODOS.md`.

**Tests: 470 → 491.**

## [1.7.0] — 2026-08-02

Security hardening of the CI path. No functional change.

### Credentials can no longer reach a published artifact or PR comment
`pr-validate` folds terraform's stderr into `plan-*.txt`, uploads it as an
artifact, and pastes it into a PR comment — while `SCM_CLIENT_SECRET` sits in the
job env. **GitHub masks the live log stream but not artifact contents or
`gh pr comment` bodies**, so a provider or auth error echoing a credential would
land somewhere durable and public while the visible log looked clean.

Not observed — structural, and open since the plan-step fix in v1.1.0 introduced
the `2>&1`.

`.github/scripts/redact.py` strips secret values before either publish step, with
`if: always()` because a failing plan is exactly when such an error is most
likely. Literal substring replacement, not regex: a secret can contain any
character.

One test asserts **every secret the workflow injects** appears in `SECRET_VARS`,
so adding a secret to the job env without redacting it fails the suite.

### `spike/zone-probe` refuses production folders
It carried the warning in prose only, while `interface-probe` enforced it in a
`validation` block. Prose is not a guard. Now refuses `prod-edge`,
`ngfw-shared` and `All`; verified all three rejected and `GitOps` accepted.

**Tests: 458 → 470.**

## [1.6.0] — 2026-08-02

**ADR-0001's registry promise, finally kept.** Adding an intent kind is now one
registry entry instead of ~8 hand-edited sites.

### `fwgitops.kinds.REGISTRY`
Each kind registers a `KindHandler` carrying its compile function, tfvars
filename and emitter, folder/name accessors and classifier. Replaces:

- `compile_any`'s isinstance chain (moved out of `compiler.py`, which now owns
  the per-kind compile *functions* while the registry owns choosing between them)
- **eleven** isinstance filters in `cli.py`
- a hand-written tfvars emission block per kind — now one loop over the registry

If a kind's Terraform side is missing, the compile fails closed (ADR-0004)
instead of emitting data nothing reads. That is the failure `ZoneRequest` shipped
with for an entire release.

### What it deliberately does NOT unify
A protocol with optional members for stages a kind cannot support would be an
interface with holes. Two stages are genuinely not uniform, so capability is
**declared**:

| Field | Why |
|---|---|
| `drift_engine` | `"tag"` for rules (they carry `gitops:` provenance), `"state"` for zones (`scm_zone` has no `tag` attribute). Same word, different mechanism. |
| `has_evidence` | `build_bundle` is rule-shaped; there is no kind-agnostic bundle today. |

### Tests
New `tests/test_kinds.py` asserts the registry is **complete and
self-consistent**, not merely that dispatch works: every handler fully populated,
kinds matching the intent loaders exactly, tfvars filenames unique, every
filename covered by the gitignore glob, compiled types distinct and
non-overlapping. Verified by mutation — registering a kind under the wrong name
fails five of them.

**Tests: 442 → 458.**

## [1.5.0] — 2026-08-02

ADR-0005's prerequisite 2, generalised beyond interfaces and shipped exercised
on a kind that exists today.

### New check — `zone_becomes_traffic_bearing` (HIGH)
Populating a previously-empty security-relevant field is **not the same act** as
editing a populated one. Assigning an IP to an unaddressed interface puts it on a
network; binding an interface to an empty zone starts carrying traffic through
it. Editing either changes something already live.

This is not hypothetical: **four of the seven zones on the pilot tenant sit at
`layer3: []`** — the normal state, not an edge case. A change moving one out of
it alters what the firewall passes, and now will not auto-apply at a LOW gate.

`_becomes_populated` is the shared helper; interface addressing plugs into it
when `InterfaceRequest` lands.

### `fwgitops classify --zones-snapshot`
State-aware checks need current state, so `classify` accepts the snapshot
produced by `snapshot-zones`. Absent snapshot **disables** those checks rather
than guessing — the classifier says what it can prove.

Keys on the snapshot's `scope` (the folder QUERIED), not the folder SCM reports
an object as defined in. Getting that backwards would mean an inherited zone
never matches its declaration and the check silently never fires.

**Tests: 434 → 441.**

## [1.4.0] — 2026-08-02

Two of ADR-0005's four blocking prerequisites for `InterfaceRequest`. Both close
gaps that exist today rather than only mattering later.

### HOLE 3 now applies at any depth
The object-attribute check inspected only the TOP level of an `object({...})`
type — a documented limitation. Terraform discards an undeclared attribute at
**any** depth, and both `network` (zones) and `layer3` (interfaces) are nested,
so a root whose nested type was narrower than the module's would drop fields
while the top-level key looked perfectly wired.

The check now recurses and compares dotted paths
(`network.zone_protection_profile`). A `null` nested object asserts nothing about
its children, so an unset `optional(object(...))` is not a false positive.

### New check — `folder_with_children` (HIGH)
A change scoped to a folder that has child folders reaches every one of them. On
this tenant `ngfw-shared` parents both `prod-edge` (production) and `GitOps`
(sandbox), so one change there lands on both — the largest blast radius this
platform can produce.

Driven by a new `catalog/folders.yaml`. The classifier stays **pure**: the
hierarchy is declared config, not a live SCM read. Applies to every kind, so an
env map pointing at a parent folder tiers up its *rules* too, not just
interfaces. Absent hierarchy disables the check rather than inventing a verdict.

**Tests: 421 → 434.**

## [1.3.0] — 2026-08-02

**Drift detection now covers objects that cannot carry tags.**

The existing engine keys entirely off `gitops:` tags. That works for security
rules and covers nothing else: `scm_zone` and `scm_ethernet_interface` have no
`tag` attribute, and only **14** of the provider's resources do. Zones — shipped
in v1.2.0 — were invisible to drift detection, in a product whose deliverable is
NIST-mapped compliance evidence.

### New — state-based drift
Without a provenance marker you cannot ask "did *we* create this?". You can still
ask what matters:

| Class | Meaning |
|---|---|
| `UNEXPECTED` | Present in SCM, neither declared nor a known baseline object |
| `MISSING` | Declared in Git, absent from SCM |
| `MODIFIED` | Declared and present, but a field differs |

The `baseline_zones` allowlist (v1.1.0) is what makes `UNEXPECTED` meaningful
rather than noise — it names the objects that legitimately pre-date GitOps.

Only fields the declaration actually **sets** are compared: a `null` means "we
did not ask for this", so SCM's value is not drift. Desired state is built from
the compiler's own tfvars emitter, so drift and what Terraform applies cannot
disagree about what a zone should look like.

### New — `fwgitops snapshot-zones`
Read-only SCM read producing the snapshot, wired into `drift-detect.yml`. This is
the only check that can see a zone **added by hand**: `terraform plan` sees only
changes to resources already in its state, and zones carry no tags.

### Inheritance
SCM returns the folder an object is **defined in**, not the folder queried. Every
zone on the pilot tenant is defined in the shared parent, so keying on the
returned folder reported all seven as unexpected. Inherited objects are platform
config the child folder does not own — they are counted and reported as context,
never as drift. Found by running against the live tenant, not by reasoning.

### Known limit
`UNEXPECTED` cannot distinguish an orphan ("we made it, the intent was deleted")
from an unmanaged object ("someone made it by hand"). The tag-based engine can,
because a rule carries its own provenance. Here there is nothing to read, so both
collapse into one class and the report does not claim to know the cause.

**Tests: 408 → 421.**

## [1.2.0] — 2026-08-02

**`ZoneRequest` reaches the firewall.** Kind #2 has existed since #18 but never
had a Terraform resource behind it — v1.1.0 made that failure loud instead of
silent; this closes it. Zones now carry a full security posture, not just a name
and an interface list.

### Zones reach the device
- `scm_zone` resource + `zones` variable + module wiring. The root and module
  object types are byte-identical and the compile-time contract check
  (ADR-0004) enforces that per-attribute, so HOLE 3 cannot recur here.
- Rules **order after the zones they reference**: a rule's `from`/`to` resolves
  through `scm_zone.this[...]` for zones this module manages, while baseline
  zones (`local`, `internet`, `proxy`) pass through as plain strings. The
  predicate reads `var.zones`, not the resource, so the branch stays decidable
  at plan time — and it is deliberately not a blanket `depends_on`, which
  previously caused a destroy-cascade on address objects.

### Zone security posture (the ADR-0003 lesson, applied to zones)
A zone is not just a name and a port list. `ZoneRequest` now accepts:

| Field | Why it matters |
|---|---|
| `protection_profile` | Absent = **no** flood, reconnaissance or packet-based-attack protection |
| `user_id` | Off = any rule matching `source_user` **silently never matches** |
| `log_forwarding` | Otherwise local logs only |
| `device_id`, `dos_profile`, `dos_log_forwarding`, `user_acl`, `device_acl` | Full provider parity |

`protection_profile` is a **zone**-protection profile — flood/recon, bound to a
zone. Not the same thing as a rule's `profile`, which is a security profile
*group* giving IPS/AV/URL inspection. A zone with neither has neither. New
catalog: `catalog/zone-protection.yaml`.

### Risk classification for zones
`fwgitops classify` covers zones, having previously dropped them on the floor
("policy stages: rules only"):

- `zone_without_protection` (**HIGH**) — the `allow_without_inspection` lesson
  for zones: the absence of a security control is a finding, not a default.
  A LOW gate now refuses to auto-apply an unprotected zone.
- `user_id_disabled_on_zone` (LOW note) — the rule model has supported
  `source_user` since v1.0, and the failure is silent: the rule is skipped and
  traffic falls through to whatever is next.

### Fixed
`_load_zone_request` built its collector **without catalogs**, so a ZoneRequest's
reference names were never validated at all. A typo'd profile now fails at PR
time, as ADR-0003 requires for rules.

### Known limits
Zones cannot be drift-tracked: `scm_zone` has no `tag` attribute, so the
`gitops:` provenance markers `drift.py` relies on cannot be attached. Only 14 of
the provider's resources are taggable — this is a general limit of the
tag-based model, not a zone quirk. Tracked in `TODOS.md`.

**Tests: 392 → 408.**

## [1.1.0] — 2026-08-02

Closes a class of bug where the compiler produced config that **silently never
reached the firewall** while every check stayed green. Four distinct instances
were found and fixed; three of them were invisible to the 327-test v1.0 suite by
construction, because every test asserted the compiler wrote the right JSON and
stopped exactly where the failure began.

### ⚠ Behaviour change
`fwgitops compile` now **rejects** (exit 2, nothing written) when it would emit
into a folder that has no Terraform root. This previously succeeded silently.
Pass `--allow-missing-root` if you genuinely mean a scratch or scaffold
directory.

### The silent-drop holes

| # | Hole | Terraform's signal |
|---|---|---|
| 1 | tfvars key with no matching `variable` | warning, **exit 0** |
| 2 | `variable` declared but never referenced | **no diagnostic at all** |
| 3 | object attribute the target type omits | **silently discarded** |

**Hole 1** shipped for a full release: `zones.auto.tfvars.json` was written on
every compile while `terraform/prod-edge` declared no `zones` variable and the
module had no `scm_zone` resource. Compile, plan, apply and CI all green; the
zone never reached the device.

**Hole 3** was live in v1.0. The root module's `security_rules` type omitted the
six ADR-0003 attributes the module declares and the compiler emits —
`application`, `profile_group`, `log_setting`, `rulebase`, `relative_position`,
`target_rule` — so the module received its own defaults instead of the intent's
App-ID and profile. Root and module types are now identical.

### New — `fwgitops.tfcontract`
Checks holes 1 and 2 in pure Python, with no Terraform binary and no cloud
credentials, at compile time (fail-closed) and in CI. Hole 3 needs a
schema-level check; tracked in `TODOS.md`.

The parser is string-literal aware, which is load-bearing: a `}` inside a string
used to collapse brace depth and let an unwired variable pass, and a `//` inside
a URL was read as a comment and falsely rejected a valid module. Line breaks are
never masked — dropping one desynced the comment pass and truncated
`module "n" {` to `mo`.

### Fixed — CI guards that were not guarding
- `pr-validate` piped `terraform plan` through `tee` and appended `|| true`, so
  **every** plan failure was swallowed and `-detailed-exitcode` was meaningless.
  Exit 2 (changes present) is correctly treated as normal for a PR.
- `apply.yml` had no undeclared-variable check at all — the backstop guarded the
  preview but not the path that touches the device.
- Both workflows now fail when a folder has emitted tfvars but no Terraform root,
  instead of `continue`-ing past it.
- Plan artifacts upload with `if: always()`, so they survive the failure that
  makes them worth reading.

### Fixed — zone handling
- `catalog/environments.yaml` gains an optional `baseline_zones` list. It
  declared two baseline zones while the folder carries seven, so a rule
  referencing a real zone such as `proxy` was **rejected at compile time as
  undeclared** — fail-closed machinery producing a false negative.
- A `ZoneRequest` naming a zone that already exists on the device is rejected.
  The consistency check unions baseline and declared zones, so such a request
  looked maximally valid while Terraform would have created over a live zone.
- A valueless `baseline_zones:` key no longer errors — commenting out the list
  under its comment block is the natural edit and it used to brick compile.

### Security
`ScmCredentials.client_secret` is `repr=False`; the dataclass `__repr__`
rendered the live tenant secret in cleartext.

### Verified live (provider v1.0.11)
`scm_zone` writes its fields **faithfully** — the computed-attribute drop that
breaks `scm_security_rule` (ADR-0003) does not apply, so zones need no `enrich`
workaround. SCM also reference-validates zone fields fail-closed. Probe
committed at `spike/zone-probe/`; fidelity varies per resource type, so re-run it
before scoping `InterfaceRequest`.

**Tests: 327 → 382.** See [ADR-0004](docs/adr/0004-compiler-terraform-contract.md).

## [1.0.0] — 2026-07-29

First production release. **Day-2 security-rule provisioning is complete and
proven end-to-end on live hardware** (VM-Series, PAN-OS 11.2.12): a rule intent
flows `intent → compile → classify → risk-gate → terraform apply → enrich → push`
and lands in the firewall's running config, verified on-device via SSH.

### Rule model — full standard-policy expressiveness
A compiled rule now carries the complete set of common security-rule fields:
- **Match:** zones, source/destination addresses, **service**, **App-ID**
  (`application`), **User-ID** (`source_user`), **URL category** (`category`),
  and **negation** (`negate_source` / `negate_destination`).
- **Action:** `allow` / `deny` / `drop` / `reset-client` / `reset-server` /
  `reset-both`.
- **Inspection & logging:** security **profile group** (`profile`), external
  **log-forwarding** (`log_forwarding`), session **log_start** / **log_end**.
- **Placement:** rulebase + ordering (`top` / `bottom` / `before:<rule>` /
  `after:<rule>`).
- **Metadata:** `description`, provenance tags.

### The `enrich` step (provider-gap workaround)
The `paloaltonetworks/scm` Terraform provider silently drops `application`,
`profile_setting`, `log_setting`, ordering, and other rule fields (v1.0.11 and
v1.0.12-beta.3; see `docs/scm-provider-securityrule-bug.md`). `fwgitops enrich`
sets them via the SCM REST API after `terraform apply` and before `push`, so the
push commits skeleton + enrichment as one atomic change. Terraform owns the rule
skeleton + state/drift/rollback; enrich owns the fields the provider can't write.

### Safety & governance
- **Fail-closed everywhere:** invalid intent, unresolvable object, or unclassifiable
  change never produces a partial result.
- **Risk classifier** with a fail-closed tier gate (LOW auto / HIGH / CRITICAL);
  checks include broad match, any-any, internet exposure, novel zone-pair,
  shadowing, `allow_without_inspection`, and `negated_match`.
- **Name catalogs** validate App-ID / profile / log-forwarding names at PR time.
- **NIST-mapped evidence bundle** per change (records the full effective rule).
- **CI:** `pr-validate` runs tests + compile + classify + enrich preview + plan;
  `apply` auto-triggers on merge (fail-closed at LOW).

### Deferred to a later release
Day-1 provisioning (interfaces / IP / zones / virtual router), `schedule`, HIP
(`source_hip` / `destination_hip`), `policy_type: Internet`, and
`tenant_restrictions`.
