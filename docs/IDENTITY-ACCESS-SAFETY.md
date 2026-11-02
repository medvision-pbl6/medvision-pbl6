# Identity and account-recovery safeguards

## Implemented flow

Reception patient search returns `citizen_id_masked` only. The UI displays the
patient code, full name, date of birth, and a masked CCCD value (for example,
`********1234`) before staff select an existing record. The raw CCCD remains
available only to the server for authorized identity checks and is never
returned in the patient-search response.

Patients who forgot a password enter their username or email, CCCD, and date of
birth on the sign-in page. The public endpoint always returns the same generic
acknowledgement and applies a short Redis rate limit, so it does not reveal
whether an account exists. A matching request is placed in the reception queue.

At the reception desk, authorized staff inspect the patient's original CCCD,
re-enter the CCCD and date of birth, then issue a one-time temporary password.
The action is audited, all existing sessions are revoked, and the patient must
change the temporary password at the next sign-in.

## Operating rules

- Never read a complete CCCD aloud or place it in a queue list, ticket, URL, or
  browser alert.
- Verify the original identity document in person before completing recovery.
- Treat a recovery request as pending work, not proof of identity.
- Give the temporary password privately and only once. Staff must not retain it
  in notes, chat, or printed queue material.

## Follow-up plan

1. Add a documented retention policy for expired recovery requests and a
   supervisor view of recovery audit events.
2. Add duplicate detection at registration using server-side CCCD/insurance
   matching, with an explicit staff resolution flow rather than automatic
   merging.
3. If SMS, email, or national-identity verification is introduced, integrate a
   contracted provider with consent, rate limits, audit records, and failure
   handling. Do not simulate external verification as a successful clinical or
   identity check.
4. Review all role screens for raw identifiers in error messages, exports, and
   audit detail before enabling them outside the controlled development setup.
