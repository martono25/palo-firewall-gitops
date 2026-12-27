"""`init-cfg.txt` must reach the firewall as bare `key=value` lines.

THE ONLY FILE IN THIS REPOSITORY WHOSE TEST WAS A 12-MINUTE BOOT. Everything
else here is covered by this suite; `init-cfg.txt.tftpl` was rendered by
Terraform at apply time and validated by booting a licensed VM-Series and
waiting. That happens during an account move, roughly every five weeks, so a
defect in it had a five-week detection latency and surfaced in the middle of
rebuilding everything else.

It fired on 2026-12-26. #335 added `plugin-op-commands=advance-routing:enable`
and, reasonably, ~45 lines of `#` comment explaining the spelling it had just
learned from the device. `templatefile()` renders comments like any other text,
so a 2,729-byte init-cfg went into the bootstrap bucket and the firewall
answered:

    INFO: Preparing system of management ready state
    INFO: Bootstrap process failed

with no parse error, no line number and no reason code. The device booted, SSH
answered, the management plane served 443 — and it was unlicensed, unregistered
and useless. The template that built 919340, 935486 and 959850 had carried no
comments at all; #335 moved a directive and its commentary together, and the
attention went to the directive. Palo Alto documents init-cfg.txt as strict
`key=value` and warns that stray characters "could cause failures during parsing
on the mgmtsrvr side"; it documents no comment syntax.

THESE TESTS COST MILLISECONDS AND WOULD HAVE FAILED #335 AT REVIEW. They check
the two halves of the fix independently:

  * the TEMPLATE — once comments and blanks are removed, what is left must be
    well-formed directives, so a malformed line or a stray space fails here
    rather than on a firewall;
  * the RENDERER — `bootstrap.tf` must still strip comments before upload.
    Without this, someone restores the one-line `templatefile()` call, every
    assertion above still passes, and the comments ship again.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
PILOT = REPO_ROOT / "provisioning" / "aws-vmseries-pilot"
TEMPLATE = PILOT / "init-cfg.txt.tftpl"
BOOTSTRAP_TF = PILOT / "bootstrap.tf"

# `key=value`, no spaces anywhere, value non-empty. Terraform placeholders
# (`${pin_value}`) are still present at this point and are part of the value.
DIRECTIVE = re.compile(r"^[a-z0-9][a-z0-9-]*=\S+$")

# Directives the firewall cannot register to SCM without. Losing one is silent:
# the device boots and simply never appears in the tenant.
REQUIRED_KEYS = {
    "type",
    "hostname",
    "panorama-server",
    "vm-series-auto-registration-pin-id",
    "vm-series-auto-registration-pin-value",
    "dgname",
}


def _shipped_lines() -> list[str]:
    """The lines `bootstrap.tf` uploads: comments and blanks removed, trimmed.

    Mirrors the `local.init_cfg_lines` filter. `test_bootstrap_tf_strips_comments`
    is what keeps the two in step — this helper alone would happily pass while
    Terraform shipped something else entirely.
    """
    out = []
    for raw in TEMPLATE.read_text().split("\n"):
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def test_template_exists():
    assert TEMPLATE.is_file(), f"{TEMPLATE} is missing"


@pytest.mark.parametrize("line", _shipped_lines())
def test_every_shipped_line_is_a_bare_directive(line):
    """No comments, no prose, no spaces around `=`.

    Parametrised so a failure names the offending line instead of reporting
    that the file, somewhere, is wrong.
    """
    assert DIRECTIVE.match(line), (
        f"init-cfg.txt would ship {line!r}, which is not a bare `key=value` "
        "directive. PAN-OS parses this file strictly; anything else risks "
        "`Bootstrap process failed` with no explanation (2026-12-26)."
    )


def test_no_spaces_around_equals():
    """Called out explicitly by Palo Alto's documentation."""
    for line in _shipped_lines():
        key = line.split("=", 1)[0]
        assert not key.endswith(" "), f"space before `=` in {line!r}"
        assert "= " not in line, f"space after `=` in {line!r}"


def test_required_registration_keys_are_present():
    keys = {line.split("=", 1)[0] for line in _shipped_lines()}
    missing = REQUIRED_KEYS - keys
    assert not missing, (
        f"init-cfg.txt would ship without {sorted(missing)}. The firewall boots "
        "and never registers to SCM, which reads as a tenant problem."
    )


def test_no_duplicate_keys():
    """A repeated key is a merge artefact; which one wins is not worth learning."""
    keys = [line.split("=", 1)[0] for line in _shipped_lines()]
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    assert not dupes, f"duplicate init-cfg keys: {dupes}"


def test_advanced_routing_stays_enabled():
    """#335's directive, in the spelling the device actually accepts.

    `advance-routing`, no `d`. PAN-OS 11.2.12 rejects the KB's
    `advanced-routing` as invalid syntax, and Palo Alto's own init-cfg page
    contradicts itself — its parameter table gives
    `plugin-op-commands=advance-routing:enable` while its Strata Cloud Manager
    sample gives `plugin-op-commands-advance-routing=enable`. The table's form
    is the verified one: 007955000983420 booted with it on 2026-12-27 and
    `preflight.sh --device` reported the engine ON before anything touched the
    device.

    Without this line a firewall comes up addressed, zoned and policy-bearing
    while routing nothing, and every check in the pipeline reports health.
    """
    assert "plugin-op-commands=advance-routing:enable" in _shipped_lines(), (
        "the advanced-routing directive is gone or has been respelled. SCM will "
        "push the logical router and the firewall will ignore it."
    )


def test_bootstrap_tf_strips_comments():
    """The renderer half of the fix.

    Asserting on HCL text is blunt, but the alternative is no coverage at all:
    the failure this guards against is a well-meaning simplification back to a
    bare `templatefile()` call, which every other test in this file survives.
    """
    hcl = BOOTSTRAP_TF.read_text()
    assert "init_cfg_lines" in hcl, (
        "bootstrap.tf no longer builds init-cfg.txt from a filtered line list. "
        "If `templatefile()` output is uploaded directly, the template's "
        "comments ship to the firewall and bootstrap fails (2026-12-26)."
    )
    assert 'startswith(trimspace(line), "#")' in hcl, (
        "the comment filter is gone from bootstrap.tf's init_cfg_lines."
    )
