create table tour (
  id uuid primary key,
  starts_at timestamptz not null,
  places int not null,
  price_cents bigint not null
);
create table booking (
  id uuid primary key,
  tour_id uuid not null references tour (id),
  contact text not null,
  visitors int not null,
  kind text not null,
  total_cents bigint not null,
  status text not null
);
