create table positions (
  ship text not null,
  at timestamptz not null,
  latitude double precision not null,
  longitude double precision not null
);

create index positions_ship_at on positions (ship, at desc);
