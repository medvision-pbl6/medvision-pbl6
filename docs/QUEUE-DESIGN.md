# Queue design

`QueueTicket` belongs to one Encounter and one Room. A ticket may also point to a diagnostic order item. `queue_kind` distinguishes consultation, reconsultation, lab, imaging, billing and pharmacy work without exposing clinical details.

## Ordering

Active room queues order by priority and then sequence:

1. `EMERGENCY`
2. `URGENT`
3. `ROUTINE`
4. ascending room sequence number within the same priority

The backend locks the room while allocating the next sequence and uses `FOR UPDATE SKIP LOCKED` when calling the next patient. This prevents two workers from calling the same ticket.

## Ticket state machine

```mermaid
stateDiagram-v2
  WAITING --> CALLED
  WAITING --> SKIPPED
  WAITING --> TRANSFERRED
  CALLED --> IN_SERVICE
  CALLED --> SKIPPED
  CALLED --> TRANSFERRED
  IN_SERVICE --> COMPLETED
  IN_SERVICE --> TRANSFERRED
```

Every transition is checked server-side and audited. Calling records `called_at`; starting and completing record service timestamps.

## Privacy and patient guidance

Operational room queues require `queues.read` and include patient details needed by staff. A public display must use ticket number only. Patient access uses `/patient/today`, which derives data only from the authenticated patient's profile. Polling every five seconds is the current transport. The optional browser sound is opt-in and plays once per called encounter in a browser session.

Staff assignments are optional for backward compatibility. Once a user has active assignments, room queue access is limited to assigned rooms. Admin remains unrestricted.
