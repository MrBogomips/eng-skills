create table invoice (
  id uuid primary key,
  booking_id uuid not null,
  amount_cents bigint not null,
  issued_at timestamptz not null
);
