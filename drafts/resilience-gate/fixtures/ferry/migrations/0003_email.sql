alter table bookings add column email text not null default '';
alter table bookings drop column phone;
