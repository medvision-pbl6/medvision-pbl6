# Hospital workflow

MedVision now treats `Encounter` as the hospital visit. `Study` remains the imaging aggregate and can be linked to an encounter and diagnostic order item. Legacy studies remain valid because both links are nullable.

## Outpatient path

1. Reception searches by patient code, name, phone, CCCD or insurance number.
2. Reception creates the patient and optionally provisions a portal account. The API returns a random temporary password once and flags the account for a mandatory password change.
3. Reception creates an encounter and completes intake with department, room and priority.
4. The server creates a priority-aware queue ticket. `/patient/today` projects the patient's next department, floor, room, ticket and current number.
5. The doctor calls and starts the ticket, records clinical information, then either diagnoses directly or submits diagnostic orders.
6. Each diagnostic item is routed to its configured room. Lab staff records a structured result. Imaging staff creates a linked Study and reuses the DICOM, Cornerstone, real DenseNet121, Grad-CAM, doctor review and report flow.
7. When every diagnostic item is verified, the server creates a return ticket for the primary consultation room and moves the encounter to `WAITING_RECONSULTATION`.
8. The doctor owns the final diagnosis, prescription and care instructions. AI Result and doctor decisions remain separate records.
9. An outpatient plan creates an invoice and billing ticket. Payment creates a pharmacy ticket when medication exists.
10. Pharmacy staff confirms each prescription item, then completes dispensing and the encounter.

## Admission path

The doctor can request admission during consultation, after diagnosis or after treatment planning. The request targets a department. Inpatient staff must explicitly choose an available bed in a room in that department. The transaction locks the bed and marks it occupied; the system never invents or auto-assigns a bed.

## Decision support boundaries

- DenseNet121 is a chest radiograph model. The backend admits only supported single-frame DX/CR PA/AP monochrome DICOM to the real provider.
- General clinical reasoning remains behind Hermes. Mock output is marked `DEVELOPMENT MOCK` and is never presented as real clinical evidence.
- Scores are support signals, not calibrated disease probability.
- Only the doctor finalizes diagnosis, prescription and care instructions.

## Development data

After migrations and auth seed, run:

```bash
docker compose exec -T backend python -m app.modules.hospital.seed
```

The command is development-only and idempotently creates sample departments, floors, rooms, beds, clinical systems and LAB/IMAGING services.
