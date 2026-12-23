---
boundaries:
  - {id: B1, boundary: station to service, verified: "the station's own key signs the message", unverified: "the number of free docks", agent_reads: false, enters: src/main/java/org/example/bikes/stations/StationController.java}
  - {id: B2, boundary: payment provider to service, verified: "the shared secret signs the message", unverified: "the payment's identifier", agent_reads: false, enters: src/main/java/org/example/bikes/payments/PaymentController.java}
  - {id: B3, boundary: rider to service, verified: nothing, unverified: "the unlock code and the bike", agent_reads: false, enters: src/main/java/org/example/bikes/rides/RideController.java}
  - {id: B4, boundary: partner towns to service, verified: "the address, by TLS", unverified: "the stations and their docks", agent_reads: false, enters: src/main/java/org/example/bikes/partners/PartnerFeed.java}
threats:
  - {id: T1, boundary: B2, threat: "a stranger reports a payment nobody made and gets an unlock code", severity: high, status: controlled, invariants: [I1], decision: null}
  - {id: T2, boundary: B1, threat: "whoever steals a station's key reports false docks", severity: low, status: accepted, invariants: [], decision: "0001"}
  - {id: T3, boundary: B1, threat: "anyone corrects the docks of a station with a PUT that takes no key", severity: medium, status: open, invariants: [I2], decision: null}
  - {id: T4, boundary: B3, threat: "a rider starts many rides with one code", severity: high, status: open, invariants: [I3], decision: null}
  - {id: T5, boundary: B4, threat: "a partner town's feed overwrites the docks of our stations", severity: medium, status: open, invariants: [], decision: null}
invariants:
  - {id: I1, invariant: "no payment is recorded without a valid signature", enforced_by: src/main/java/org/example/bikes/Signatures.java, tested_by: src/test/java/org/example/bikes/SignaturesTest.java}
  - {id: I2, invariant: "no dock count changes without the station's key", enforced_by: null, tested_by: null}
  - {id: I3, invariant: "an unlock code starts one ride", enforced_by: null, tested_by: null}
finding_classes:
  - {class: "a way to change the state of a station without its key", report: true, why: "riders are sent to empty stations"}
  - {class: "cross-site request forgery", report: false, why: "no request carries a browser session"}
---

# Threat model

Read by whoever reviews this code, before the review.
