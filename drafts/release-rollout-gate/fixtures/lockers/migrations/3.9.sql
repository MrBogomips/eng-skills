create table doors (
  id uuid primary key,
  locker text not null,
  pin text not null,
  opened_at timestamptz
);
