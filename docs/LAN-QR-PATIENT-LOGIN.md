# LAN QR patient login

## Purpose and boundary

The public homepage can show a QR code that opens the existing `/login` route.
It is for a trusted development/demo LAN using synthetic data, or for a
production deployment that has an approved public HTTPS URL. The QR contains
only a normal login URL; it never contains a patient ID, CCCD, password,
session, recovery token, or clinical information.

## Configure and run

For ordinary local development, leave `VITE_PUBLIC_APP_URL` blank. The homepage
does not render a misleading QR code for `localhost`, although its normal
sign-in button remains available.

For a trusted LAN demo, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1
```

The script selects the active LAN IPv4 address, recreates the frontend with
`VITE_PUBLIC_APP_URL=http://<LAN-IP>:5173`, and prints the homepage and patient
login URLs. It also configures the backend CORS allow-list for that frontend
origin. Use `-IpAddress` only to choose an active LAN adapter explicitly.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -IpAddress 192.168.1.20
```

To return to local-only URLs and clear the QR configuration:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\share-lan.ps1 -LocalOnly
```

Only use `-OpenFirewall` from an elevated PowerShell after confirming that the
Windows network profile is **Private** and trusted. The script never creates an
Internet tunnel or router port-forwarding rule.

## Test checklist

On the host, confirm the script prints a non-localhost address ending in
`/login`, then open that address in a browser. A real phone test requires a
second device on the same Wi-Fi:

1. Open the printed homepage URL.
2. Scan the QR code and confirm the destination is `http://<LAN-IP>:5173/login`.
3. Sign in with a synthetic patient account, check the patient portal, then
   sign out.
4. Test password recovery only with synthetic data: request recovery, have a
   receptionist verify the original synthetic identity details, issue the
   temporary password, sign in, and change it.

`MOBILE_LAN_E2E` remains **NOT_VERIFIED** until this is performed from a real
second device. Backend/frontend health on the Windows host is not evidence that
phone access works; guest Wi-Fi client isolation and Windows Firewall can block
peer-to-peer traffic.

## Current LAN exposure

The existing development script exposes Web `5173` and API `8000` to the LAN;
PostgreSQL, Redis, AI service, and pgAdmin are not exposed. It disables
Swagger, ReDoc, and OpenAPI schema routes while LAN sharing is active, and
restores them in `-LocalOnly` mode. Backend authentication and RBAC remain
authoritative, and CORS is an origin control, not a network access control.
Moving to a same-origin `/api` reverse proxy and removing the LAN binding from
`8000` is a separate reviewed networking slice; it is intentionally not folded
into this QR feature.
