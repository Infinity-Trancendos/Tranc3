# Archived 2026-12-27: Safety CLI pin and its tripwire test

For human review. Safety had already been removed from
`.forgejo/workflows/security-scan.yml` as "no longer free for commercial use".
It could also no longer be installed beside `filelock` 4.x, which is where the
`filelock` advisories are fixed. `pip-audit` remains the CVE scanner.

## Removed from requirements-security.txt

```
safety==3.8.1         # Scan Python dependencies for known CVEs (3.8.0 accepts filelock>=3.16.1)
```

## Replaced test (tests/test_security_toolchain_pins.py)

```python
def test_the_contradiction_this_exclusion_works_around_still_exists():
    """If Safety ever leaves requirements-security.txt, delete the workaround.

    The exclusion above is only warranted while the shared requirements file pins
    a tool the security workflow removed. That contradiction is the owner's to
    settle; this test fails when it is settled, so the workaround cannot outlive
    its reason.
    """
    requirements = (Path(__file__).resolve().parent.parent / "requirements-security.txt").read_text(
        encoding="utf-8"
    )
    assert "\nsafety==" in requirements, (
        "requirements-security.txt no longer pins safety, so the runner image's "
        "uninstall-and-assert workaround is dead code — remove it and this test"
    )
```
