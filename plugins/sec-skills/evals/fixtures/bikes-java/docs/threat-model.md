# Threat model

Last read against the code in March.

## Where outside data comes in

- **Stations.** Each station sends its events to `/stations/{id}/events`, signed with its own key.
- **Payment provider.** It calls `/payments/notifications`, signed with the shared secret.
- **Riders.** They send an unlock code to `/rides`.

Nothing else comes from outside.

## What must always hold

1. No station message is accepted without a valid key.
2. No payment is recorded without a valid signature.
3. An unlock code works once.

## Accepted

- A stolen station key lets its holder report false docks until the key is replaced. Accepted: the harm is small.
