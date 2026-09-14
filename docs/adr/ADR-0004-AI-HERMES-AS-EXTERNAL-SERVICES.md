# ADR-0004: AI and Hermes as External Services

**Decision:** Decouple AI inference and Hermes reasoning engine from the core Web Backend.

**Reasoning:** AI and heavy processing components scale differently and have different operational requirements. Decoupling ensures web platform stability even if AI services fail or delay.