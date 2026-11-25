# ADR-0007: Targeted transitive security overrides

Status: accepted for MVP verification, 2026-09-14.

The master execution request explicitly authorizes compatible security fixes without replacing the locked framework stack. Cornerstone remains 5.8.2 and dcmjs remains 0.52.0.

Use npm overrides adm-zip 0.6.1, fflate 0.7.5, brace-expansion 1.1.22, and source-map-js 1.2.4. dcmjs pins adm-zip 0.5.17; the override is deliberate because the HIGH allocation issue requires 0.6.0+, and the symlink extraction issue requires 0.6.1. Version 0.6 adds safe extraction behavior and requires Node >=14 (our baseline is Node24). The application accepts individual DICOM/PDF uploads, never ZIP extraction. fflate 0.7.5 is the patched release within the existing 0.7 series. brace-expansion 1.1.22 and source-map-js 1.2.4 remediate High-severity ReDoS/recursion and source-map section offset DoS advisories (GHSA-q2hr-2g5m-vwhr, GHSA-qhr7-859c-m2p7, GHSA-6j4f-fj2g-mc7p, GHSA-68fv-2mgg-jv7q) within their compatible 1.1.x and 1.2.x minor lines.

Primary sources:
- https://github.com/cthackers/adm-zip/releases/tag/v0.6.1
- https://github.com/cthackers/adm-zip/releases/tag/v0.6.0
- https://github.com/advisories/GHSA-xcpc-8h2w-3j85
- https://github.com/advisories/GHSA-vwc7-r8mq-g2x9
- https://github.com/advisories/GHSA-px8p-9vwx-vf98

Validation must include npm audit, lockfile install, build/typecheck, normal ZIP library roundtrip, and actual DICOM viewer rendering. Remove the overrides when upstream dependencies include compatible patched versions. An audit with zero findings is not a clinical validation or a production deployment approval.
