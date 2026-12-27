# Bug report — VM-Series bootstrap: `init-cfg.txt` documentation is self-contradictory, and silent on comments

**Component:** VM-Series bootstrap (AWS, S3 bootstrap package)
**Page:** *Create the init-cfg.txt File → init-cfg.txt File Components*
(verified against the 11-1 revision at
`docs.paloaltonetworks.com/vm-series/11-1/vm-series-deployment/bootstrap-the-vm-series-firewall/create-the-init-cfgtxt-file/init-cfgtxt-file-components`)
**Severity:** Medium–High — a documented-looking `init-cfg.txt` can fail bootstrap
with no diagnostic. The firewall boots, answers SSH and serves the management
plane while being unlicensed and unregistered, which reads as a tenant or
network problem rather than a bootstrap one.

---

## Summary

Three separate issues, which can be fixed independently:

| # | Issue | Type |
|---|---|---|
| 1 | The page gives **two mutually exclusive syntaxes** for enabling Advanced Routing | Documentation |
| 2 | The page never states whether **comment lines are permitted**; they are not, and they fail bootstrap | Documentation |
| 3 | `Bootstrap process failed` carries **no reason, no line number, no error code** | Product |

Issues 1 and 2 cost us a firewall build and roughly half a day. Issue 3 is why
it took that long instead of thirty seconds.

---

## Environment

| | |
|---|---|
| Product | VM-Series, BYOL |
| PAN-OS | 11.2.12 |
| Platform | AWS, `ap-southeast-1`, `m5.xlarge`, IMDSv2 required |
| Bootstrap | S3 bucket, `config/` + `license/` + empty `content/` + `software/` |
| Devices | `007955000983420` (succeeded), earlier instance `i-0056ec0e9bf44ff4c` (failed) |
| Dates | Failure 2026-12-26, successful rebuild 2026-12-27 |

---

## Issue 1 — two contradictory syntaxes on the same page

The parameter table documents Advanced Routing as a `plugin-op-commands` value:

```
plugin-op-commands=advance-routing:enable
```

This is consistent with every other plugin command the page lists
(`aws-gwlb-inspect:enable`, `numa-perf-optimize:enable`, `set-dp-cores:<#-cores>`),
all of which use `plugin-op-commands=` with colon-separated arguments.

The Strata Cloud Manager sample `init-cfg.txt` on the **same page** instead shows
a different key entirely:

```
plugin-op-commands-advance-routing=enable
```

These cannot both be correct. A reader who copies the sample — the obvious thing
to do when bootstrapping to SCM, since that is the sample for exactly that case —
gets the form that does not match the documented parameter.

**What we verified.** `plugin-op-commands=advance-routing:enable` (the parameter
table's form) works. `007955000983420` booted with it and the Advanced Routing
engine was **already enabled at first boot**, with no manual step and no
post-registration reboot:

```
show advanced-routing logical-router   ->  ID  NAMESPACE  LOGICAL-ROUTER
show interface logical                 ->  ethernet1/1  local     lr:default
                                           ethernet1/2  internet  lr:default
                                           ethernet1/3  dmz       lr:default
show advanced-routing route            ->  0.0.0.0/0 static via 10.100.2.1, active
```

**What we did not verify.** We never tested
`plugin-op-commands-advance-routing=enable`, so we are not asserting it fails —
only that the page presents two incompatible forms and that one of them is
confirmed working.

**Related inconsistency**, for whoever owns the naming. The same feature is
spelled differently across four surfaces:

| Surface | Spelling |
|---|---|
| init-cfg.txt parameter table | `advance-routing` |
| init-cfg.txt SCM sample | `advance-routing`, different key structure |
| PAN-OS config mode (11.2.12) | `set deviceconfig setting advance-routing yes` |
| Knowledge base article | `set deviceconfig setting advanced-routing yes` |
| PAN-OS operational mode | `show system setting advanced-routing` |

The KB's config-mode command was rejected as invalid syntax on PAN-OS 11.2.12
when we hit this in November 2026; the device's own tab-completion offered
`advance-routing` (no `d`). That observation is from our operator's earlier
investigation rather than from this incident, so treat it as reported, not
re-verified here. Operational mode keeping `advanced-routing` while config mode
requires `advance-routing` is itself what makes the KB's version read
plausibly enough to copy.

### Request

- Make the SCM sample agree with the parameter table, or state explicitly which
  form applies in which context.
- Consider a note on the `advance-routing` / `advanced-routing` split, since op
  mode and config mode genuinely differ.

---

## Issue 2 — comments are not permitted, and the page does not say so

The page describes `init-cfg.txt` as `key=value` lines, one parameter per line,
and warns:

> There are no spaces between the key and value in each field … they could cause
> failures during parsing on the mgmtsrvr side.

It says nothing about comments. There is no statement that `#` lines are
permitted, and none that they are forbidden.

They are not permitted. A file carrying `#` comment lines fails bootstrap.

### Reproduction

Two builds of the same VM-Series AMI, same bootstrap bucket layout, same auth
code, same registration PIN, same `dgname`. **The only difference in
`init-cfg.txt` was the presence of comment lines** — the eight directives were
byte-identical between them.

**Build A — failed.** 2,729 bytes: eight directives plus ~45 `#` comment lines
documenting why the Advanced Routing directive was added.

```
2026-12-26 08:05:47 INFO: Bootstrap media sanity check passed
2026-12-26 08:05:47 INFO: Bootstrap media detection completed.
2026-12-26 08:05:58 INFO: Starting bootstrap...
2026-12-26 08:05:58 INFO: No valid software image is found on media.
2026-12-26 08:05:58 INFO: Starting device bootstrapping
2026-12-26 08:05:58 INFO: Preparing system of management ready state
2026-12-26 08:05:58 INFO: Bootstrap process failed
2026-12-26 08:05:58 INFO: Collecting bootstrap debug logs
```

Result: no licence installed, never registered to SCM. The instance ran
normally otherwise — SSH answered, management plane served 443.

**Build B — succeeded.** 297 bytes, the same eight directives with comments and
blank lines stripped:

```
type=dhcp-client
hostname=fwgitops-pilot
panorama-server=cloud
vm-series-auto-registration-pin-id=<redacted>
vm-series-auto-registration-pin-value=<redacted>
dgname=prod-edge
dhcp-accept-server-hostname=yes
plugin-op-commands=advance-routing:enable
```

```
2026-12-26 18:47:02 INFO: Bootstrap media sanity check passed
2026-12-26 18:47:13 INFO: Starting bootstrap...
2026-12-26 18:47:13 INFO: Starting device bootstrapping
2026-12-26 18:50:14 INFO: Successfully installed license key using authcode ********
```

Licensed, registered to SCM, Advanced Routing on, device certificate Valid.

Because the directives were identical and only the comments changed, this
isolates comments as the cause.

Note that `Bootstrap media sanity check passed` appears in **both** runs, so the
sanity check does not validate the contents of `init-cfg.txt` — only the media
layout.

### Request

One sentence on the page would have prevented this entirely:

> Comments are not supported in `init-cfg.txt`. Every non-empty line must be a
> `key=value` pair.

The existing warning about spaces shows the parser is strict and that the page
is willing to say so; comments deserve the same treatment.

---

## Issue 3 — `Bootstrap process failed` is not diagnosable (product request)

This one is not a documentation fix.

The bootstrap agent emits a bare `Bootstrap process failed` with no reason, no
offending line, and no error code. The same log happily reports
`Bootstrap media sanity check passed`, so the mechanism for a useful message
exists. The adjacent `No valid software image is found on media` is benign and
expected (the AMI carries PAN-OS), which actively misleads — it is the most
error-shaped line present and it is not the error.

From an operator's seat the failure presents as a healthy firewall: it boots, it
routes management traffic, it accepts SSH. Only the console log reveals that
bootstrap failed at all, and the log does not say why. Diagnosis required
bisecting the file across two 12-minute boot cycles.

### Request

Emit a reason with the failure — at minimum the first line that failed to parse,
as `line N: <text>`. A parse error naming line 1 as a comment would have turned
half a day into thirty seconds.

---

## Impact

A bootstrap file that looks correct by the documentation can fail silently
during an AWS account migration, when the firewall is already gone and the
operator is rebuilding under time pressure. In our case this added roughly half
a day to a recovery, on top of eight days during which policy drift detection
had already been offline for an unrelated reason.

The broader risk is that the two documented Advanced Routing syntaxes produce a
worse failure than ours. A firewall that bootstraps successfully with the engine
**off** comes up addressed, zoned and carrying policy while routing nothing —
SCM pushes the logical router, the device ignores it, interfaces show forwarding
`N/A`, and every status check reports health. We hit that mode on a previous
device in November 2026 and it took an hour to recognise.

## Workaround

Strip comments and blank lines from `init-cfg.txt` before uploading it to the
bootstrap bucket, and use `plugin-op-commands=advance-routing:enable` — the
parameter table's form, not the SCM sample's.

## Questions

1. Which `plugin-op-commands` form is correct for an S3 bootstrap to Strata
   Cloud Manager, and is the SCM sample's form valid in any context?
2. Are comments supported in `init-cfg.txt` in any PAN-OS release? If they were
   ever supported, in which, and when did that change?
3. Is the strict `key=value` requirement expected to hold for all bootstrap
   files (`bootstrap.xml`, `authcodes`), or only `init-cfg.txt`?
