-- email takes the place of contact. The guides' app still reads contact: drop it after their release of 1 October 2026.
alter table booking add column email text;
update booking set email = contact;
