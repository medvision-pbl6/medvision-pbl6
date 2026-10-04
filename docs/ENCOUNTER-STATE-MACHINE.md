# Encounter state machine

The backend is authoritative. Frontend buttons cannot assign arbitrary status values. Each accepted transition appends an `EncounterEvent` and an AuditLog record in the same database transaction.

```mermaid
stateDiagram-v2
  REGISTERED --> INTAKE
  INTAKE --> ROUTED
  ROUTED --> WAITING_CONSULTATION
  WAITING_CONSULTATION --> IN_CONSULTATION
  IN_CONSULTATION --> ORDERS_PENDING
  IN_CONSULTATION --> DIAGNOSED
  ORDERS_PENDING --> WAITING_DIAGNOSTIC
  WAITING_DIAGNOSTIC --> DIAGNOSTIC_IN_PROGRESS
  DIAGNOSTIC_IN_PROGRESS --> RESULTS_PENDING
  RESULTS_PENDING --> DIAGNOSTIC_IN_PROGRESS
  DIAGNOSTIC_IN_PROGRESS --> RESULTS_READY
  RESULTS_PENDING --> RESULTS_READY
  RESULTS_READY --> WAITING_RECONSULTATION
  WAITING_RECONSULTATION --> IN_RECONSULTATION
  IN_RECONSULTATION --> ORDERS_PENDING
  IN_RECONSULTATION --> DIAGNOSED
  DIAGNOSED --> TREATMENT_PLANNED
  TREATMENT_PLANNED --> WAITING_PAYMENT
  WAITING_PAYMENT --> PAID
  PAID --> PHARMACY_WAITING
  PAID --> COMPLETED
  PHARMACY_WAITING --> DISPENSED
  DISPENSED --> COMPLETED
  IN_CONSULTATION --> ADMISSION_REQUESTED
  IN_RECONSULTATION --> ADMISSION_REQUESTED
  DIAGNOSED --> ADMISSION_REQUESTED
  TREATMENT_PLANNED --> ADMISSION_REQUESTED
  ADMISSION_REQUESTED --> BED_ASSIGNMENT
  BED_ASSIGNMENT --> ADMITTED
```

Additional orders during reconsultation use the same diagnostic loop. An encounter reaches `RESULTS_READY` only when all order items are `VERIFIED`. Payment cannot skip a pending invoice total, pharmacy cannot finish before every medication is confirmed, and admission cannot use an unavailable or wrong-department bed.
