alter table doors add column pin_hash text;
update doors set pin_hash = encode(sha256(pin::bytea), 'hex');
alter table doors alter column pin_hash set not null;
alter table doors drop column pin;
