create table crossings (
  id uuid primary key,
  port_from text not null,
  port_to text not null,
  departs_at timestamp not null,
  free_seats int not null
);

create table bookings (
  id uuid primary key,
  crossing_id uuid not null references crossings (id),
  passenger_name text not null,
  phone text,
  price numeric(8, 2) not null,
  created_at timestamptz not null
);
