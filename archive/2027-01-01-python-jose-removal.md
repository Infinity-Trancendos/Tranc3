# python-jose removal, 1 January 2027

Lines removed when PyJWT replaced python-jose, kept for human review.

## Code and requirement lines
```diff
--- a/Dimensionals/infinity/auth_gateway.py
@@ -116,7 +116,7 @@ def _validate_jwt_token(
-        from jose import JWTError, jwt  # noqa: F401
@@ -143,9 +143,9 @@ def _validate_jwt_token(
-        logger.error("python-jose not installed — JWT validation unavailable")
-    except JWTError as e:
--- a/Dimensionals/security.py
@@ -12,17 +12,17 @@ from Dimensionals.sanitize import sanitize_for_log
-_jose = None
-def _get_jose():  # type: ignore[return]
-    """Lazily import and cache python-jose's jwt module."""
-    global _jose
-    if _jose is None:
-        from jose import jwt
-        _jose = jwt
-    return _jose
@@ -55,7 +55,7 @@ def generate_jwt(
-    jwt = _get_jose()
@@ -77,7 +77,7 @@ def verify_jwt(
-    jwt = _get_jose()
--- a/requirements.txt
@@ -75,15 +75,7 @@ psycopg2-binary==2.9.13
-# CVE-2024-29370 (JWE DoS) is fixed by python-jose>=3.4.0.
-# CVE-2024-33663 (algorithm confusion) is NOT: this line claimed it was until
-# 2026-10-06, when the same GHSA was re-issued as CVE-2026-85394 showing the
-# guard 3.4.0 added can be bypassed with a DER-encoded public key. No release
-# fixes it (every published version is affected). Suppressed as SEC-020 in
-# SECURITY_ALERT_REGISTER.md, on the premise -- enforced by
-# scripts/check_disposition_premises.py -- that every JWT decode site names
-# exactly one algorithm, which makes the confusion unreachable here.
-# python-jose 3.5.0: upgrades pyasn1 constraint to >=0.5.0 (was <0.5.0 in 3.4.0), enabling pyasn1 fix
@@ -95,30 +87,14 @@ pydantic-settings==2.15.0
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy --
-# see SECURITY.md "Core Security Principles"). 0.19.2 fixes PYSEC-2026-2467
-# (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the maintainers have stated side-channel attacks are out of scope and there
-# is no planned fix.
-# This app's JWT usage (src/auth/tokens.py, src/auth/facade.py) is HS256-only -- the
-# vulnerable ECDSA sign/ECDH code paths are never invoked. Re-check if ES256/ES384/ES512
-# support is ever added.
-# transitive dep (via python-jose/rsa) — pinned explicitly to prevent downgrade
-# requires python-jose>=3.5.0 (3.4.0 constrained pyasn1<0.5.0)
-PyJWT==2.15.0
--- a/shared_core/security.py
@@ -12,18 +12,18 @@ from shared_core.sanitize import sanitize_for_log
-_jose = None
-def _get_jose():  # type: ignore[return]
-    """Lazily import and cache python-jose's jwt module."""
-    global _jose
-    if _jose is None:
-        from jose import jwt
-        _jose = jwt
-    return _jose
@@ -46,7 +46,7 @@ def generate_jwt(
-    jwt = _get_jose()
@@ -68,7 +68,7 @@ def verify_jwt(
-    jwt = _get_jose()
--- a/src/auth/facade.py
@@ -3,10 +3,10 @@ src/auth/facade.py — Unified auth facade for the Trancendos platform.
-  • src/auth/tokens.py — uses python-jose, tier-aware claims
-libraries are supported; jose takes priority when available.
--- a/src/auth/tokens.py
@@ -55,11 +55,11 @@ def create_access_token(
-        from jose import jwt  # type: ignore
-        raise RuntimeError("python-jose must be installed for secure JWT encoding.") from e
@@ -67,14 +67,14 @@ def decode_access_token(
-        from jose import JWTError, jwt  # type: ignore
-        except JWTError:
-        raise RuntimeError("python-jose must be installed for secure JWT decoding.") from e
--- a/src/security/security_framework.py
@@ -9,10 +9,10 @@ from datetime import datetime, timedelta
-from jose import JWTError, jwt
@@ -125,7 +125,7 @@ class JWTManager:
-        except JWTError as e:
--- a/workers/gateway-service/requirements-worker.txt
@@ -5,18 +5,6 @@ uvicorn==0.52.4
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
--- a/workers/gbrain-bridge/requirements-worker.txt
@@ -2,23 +2,11 @@
-# CVE-2026-48817, CVE-2026-48818). python-jose and pyasn1 bumped to match the
-# fixed pins used elsewhere (e.g. workers/infinity-auth): python-jose 3.5.0
-# fixes CVE-2024-33663/CVE-2024-29370; pyasn1 0.6.4 fixes
-# CVE-2026-30922/CVE-2026-59884/CVE-2026-59885/CVE-2026-59886.
-# ecdsa is now explicit-pinned below (was previously unpinned/transitive via
-# python-jose's `Requires-Dist: ecdsa!=0.15`, violating this repo's
-# exact-pinning policy). 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER
-# signature length field). CVE-2024-23342 (PYSEC-2026-1325, Minerva timing
-# attack) remains an accepted risk: python-ecdsa's pure-Python implementation
-# cannot be made constant-time and no upstream fix exists (fix_versions: []).
-# This worker never signs/verifies ES256/ES384/ES512 JWTs, so the vulnerable
-# ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-python-jose[cryptography]==3.5.0
-ecdsa==0.19.2
-pyasn1==0.6.5
--- a/workers/infinity-admin-service/requirements-worker.txt
@@ -3,18 +3,6 @@ fastapi==0.141.1
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
--- a/workers/infinity-auth/requirements-worker.txt
@@ -4,20 +4,8 @@ fastapi==0.141.1
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
--- a/workers/infinity-auth/router.py
@@ -719,7 +719,7 @@ async def _refresh_via_token(refresh_token: str) -> dict:
-    from jose import jwt as _jwt  # noqa: PLC0415
--- a/workers/infinity-auth/service.py
@@ -9,7 +9,6 @@ from __future__ import annotations
-import json
@@ -155,15 +154,9 @@ def create_access_token(
-    try:
-        from jose import jwt
-
-        return jwt.encode(claims, JWT_SECRET, algorithm=JWT_ALGORITHM)
-    except ImportError:
-        # Fallback: simple base64-encoded token (for development)
-        import base64
-        return base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()
@@ -172,26 +165,13 @@ def create_refresh_token() -> str:
-    """Decode and validate a JWT access token."""
-    try:
-        from jose import JWTError, jwt
-        try:
-            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
-            return payload
-        except JWTError:
-            return None
-    except ImportError:
-        # Fallback: decode base64 token
-        try:
-            import base64
-
-            payload = json.loads(base64.urlsafe_b64decode(token + "=="))
-            if payload.get("exp", 0) < time.time():
-                return None
-            return payload
-        except Exception:
-            return None
--- a/workers/infinity-one-service/requirements-worker.txt
@@ -3,18 +3,6 @@ fastapi==0.141.1
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
--- a/workers/infinity-portal-service/requirements-worker.txt
@@ -5,18 +5,6 @@ uvicorn==0.52.4
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
--- a/workers/sentinel-station-service/requirements-worker.txt
@@ -4,18 +4,6 @@ starlette==1.6.0
-python-jose[cryptography]==3.5.0
-# ecdsa explicit pin (previously unpinned/transitive via python-jose's
-# `Requires-Dist: ecdsa!=0.15`, violating this repo's exact-pinning policy).
-# 0.19.2 fixes PYSEC-2026-2467 (DoS via malformed DER signature length field).
-ecdsa==0.19.2
-# Accepted risk (upstream-blocked, do not re-flag as unfixed): CVE-2024-23342
-# (PYSEC-2026-1325) is a Minerva timing side-channel in
-# ecdsa.SigningKey.sign_digest() / ECDH; unlike PYSEC-2026-2467 above, no
-# patched release exists for this one (fix_versions: [] in the advisory) --
-# the ecdsa maintainers have stated side-channel attacks are out of scope and
-# there is no planned fix.
-# This worker never signs/verifies ES256/ES384/ES512 JWTs (grep confirms no ES2xx usage),
-# so the vulnerable ECDSA sign/ECDH code paths are never invoked. See SECURITY.md.
-pyasn1==0.6.5
```

## scripts/check_disposition_premises.py (manifest list)
````
#: Every manifest pinning python-jose. The census runs `--scope core`, which
#: does not cover the worker manifests, so the entry's "any version other than
#: 3.5.0" trigger went unenforced for seven of the eight places it is pinned.
#: Read directly rather than inferred. Raised by codex on #1376.
_SEC_020_MANIFESTS = (
    "requirements.txt",
    "workers/gateway-service/requirements-worker.txt",
    "workers/infinity-one-service/requirements-worker.txt",
    "workers/infinity-admin-service/requirements-worker.txt",
    "workers/sentinel-station-service/requirements-worker.txt",
    "workers/infinity-auth/requirements-worker.txt",
    "workers/infinity-portal-service/requirements-worker.txt",
    "workers/gbrain-bridge/requirements-worker.txt",
)

_JOSE_PIN = re.compile(r"^python-jose(?:\[[^\]]*\])?\s*==\s*([0-9][^\s#;]*)", re.MULTILINE)
````

## scripts/check_disposition_premises.py (census and version premises)
````
def _census_jose_premises() -> list[str]:
    """What the census resolved for python-jose, against what SEC-020 claims.

    Same two premises as SEC-006, for the same reason: a SUPPRESS is only
    honest while the version is the one assessed and no fix exists.
    """
    import json  # noqa: PLC0415 - only needed on this path

    output = ROOT / _CENSUS_OUTPUT
    if not output.is_file():
        return [
            f"SEC-020: {_CENSUS_OUTPUT} is absent, so the {_SEC_020_PACKAGE} version "
            "and fix-availability premises cannot be confirmed. Run "
            "`python3 scripts/vulnerability_census.py --check --scope core` first."
        ]
    try:
        data = json.loads(output.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [f"SEC-020: {_CENSUS_OUTPUT} could not be read ({exc}); premises unconfirmed."]

    failures: list[str] = []
    seen = False
    for surface in data.get("surfaces") or []:
        for finding in (surface or {}).get("findings") or []:
            if (finding or {}).get("package") != _SEC_020_PACKAGE:
                continue
            identifiers = {
                str((finding or {}).get("id") or "").upper(),
                *(str(a).upper() for a in ((finding or {}).get("aliases") or [])),
            }
            if not (_SEC_020_ADVISORY_IDS & identifiers):
                continue  # a different python-jose advisory, not this premise
            seen = True
            version = finding.get("version")
            if version != _SEC_020_MEASURED_JOSE:
                failures.append(
                    f"SEC-020: the census resolved {_SEC_020_PACKAGE} {version}, but the "
                    f"entry in {REGISTER} is written against {_SEC_020_MEASURED_JOSE}. "
                    "Re-assess before the suppression is relied on."
                )
            fixes = finding.get("fix_versions") or []
            if fixes:
                failures.append(
                    f"SEC-020: the advisory now names fixed version(s) {fixes}. The "
                    f"suppression in {REGISTER} rests on 'no patched release exists'. "
                    "One does, so this is a fix waiting to be taken, not a suppression."
                )
    if not seen:
        failures.append(
            f"SEC-020: the census no longer reports {_SEC_020_PACKAGE} at all. Close the "
            f"entry in {REGISTER} rather than leaving a live suppression for a risk that "
            "has gone."
        )
    return failures


def _declared_jose_versions() -> list[str]:
    """Every manifest pin of python-jose, read from the manifests themselves.

    The census runs `--scope core`, which does not cover the worker manifests,
    so SEC-020's "any version other than 3.5.0" trigger was unenforced for
    seven of the eight files that pin this package. A worker could have been
    moved to a different version while the checker went on reading the root
    finding and passing. Raised by `chatgpt-codex-connector` on #1376.
    """
    failures: list[str] = []
    seen = 0
    for relative in _SEC_020_MANIFESTS:
        path = ROOT / relative
        if not path.is_file():
            failures.append(
                f"SEC-020: {relative} is named in this check's manifest list but is not "
                "in the tree. Either it moved, in which case the list is stale, or the "
                "pin it carried is gone -- re-assess rather than skipping it."
            )
            continue
        pins = _JOSE_PIN.findall(path.read_text(encoding="utf-8"))
        if not pins:
            failures.append(
                f"SEC-020: {relative} no longer pins python-jose. The entry in {REGISTER} "
                "lists it as one of the places the assessed version is pinned; drop it "
                "from the list deliberately rather than leaving the claim unverified."
            )
            continue
        for pin in pins:
            seen += 1
            if pin != _SEC_020_MEASURED_JOSE:
                failures.append(
                    f"SEC-020: {relative} pins python-jose {pin}, but the entry in "
                    f"{REGISTER} is assessed against {_SEC_020_MEASURED_JOSE}. A "
                    "different version ships different code and a different advisory "
                    "range. Re-assess before the suppression is relied on."
                )
    if not failures and seen == 0:
        failures.append(
            "SEC-020: no python-jose pin was found in any listed manifest, so the "
            "version premise rests on nothing. Re-assess."
        )
    return failures
````

## tests/test_sec020_premise_checker.py
````
def test_every_manifest_pinning_jose_is_listed_and_at_the_assessed_version():
    """The entry names eight manifests; the census only covers one of them."""
    assert cdp._declared_jose_versions() == []
    assert len(cdp._SEC_020_MANIFESTS) == 8
````

## .trivyignore
````
# CVE-2024-23342 (PYSEC-2026-1325) — python-ecdsa Minerva timing attack on P-256
# Affects: ecdsa (transitive via python-jose, hard-required — Requires-Dist: ecdsa!=0.15).
# Now explicit-pinned to ecdsa==0.19.2 in requirements.txt and 7 workers/* services
# (gateway-service, gbrain-bridge, infinity-admin-service, infinity-auth,
# infinity-one-service, infinity-portal-service, sentinel-station-service) — the pin
# itself fixes the separate PYSEC-2026-2467 DoS CVE, but made this manifest-visible
# to Trivy for the first time (previously unpinned/transitive, so not scanned as a
# direct dependency). No fixed version exists for this CVE specifically
# (fix_versions: [] in the advisory) — the ecdsa maintainers have stated
# side-channel attacks are out of scope. Every listed service's JWT usage is
# HS256/RS256-only, so the vulnerable ECDSA sign/ECDH/keygen code paths
# (signature generation, key generation, and ECDH per the advisory — not just
# JWT signing) are never invoked. This is enforced, not just asserted:
# scripts/check_ecdsa_direct_usage.py runs in CI (security-scan.yml) and fails
# the build if a direct `import ecdsa` or an ES256/384/512 JWT algorithm is
# ever introduced, so this scope claim can't silently go stale. Full context:
# SECURITY.md "Accepted Risks" table. Re-check trigger: that CI check fails,
# or a patched ecdsa release ships for this CVE specifically.
CVE-2024-23342
````

## docs/vault_security.md (example line replaced)

```python
    infinity_void_secret="<old placeholder, value not repeated>",
```
