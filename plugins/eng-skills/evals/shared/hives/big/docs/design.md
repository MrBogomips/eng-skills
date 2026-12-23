# Hive log: design

Status: draft, to be built from January. Requirements: [requirements.md](requirements.md).

## 1. Overview

A phone web app, an API in Python and a repository of data files that the coding agent reads. Records are written to
PostgreSQL by the API and exported to the data repository every night.

    phone app -> sync queue -> API -> event bus -> projections -> PostgreSQL -> exporter -> data repository
                                          |-> journal
                                          |-> notifier (Monday list)

## 2. Components

1. **Phone app.** Forms for inspections and treatments. Keeps what is recorded in a local queue until the API confirms
   it, and sends it again with the same record id.
2. **API.** FastAPI. Receives records, checks them, publishes them on the event bus.
3. **Event bus.** An in-process publish and subscribe layer, so that new subscribers can be added without touching the
   API. Subscribers today: the projections, the journal and the notifier, all in the same process.
4. **Projections.** Build the tables `hive_state`, `place_state` and `beekeeper_state` from the events. The three tables
   hold the last inspection and the next due date, by hive, by place and by beekeeper.
5. **Journal.** An append-only table, `journal`, with who, when, the record before and the record after, for treatments.
   The API account cannot update or delete its rows.
6. **Storage adapters.** An interface, `RecordStore`, with a registry of adapters chosen in the configuration. The
   PostgreSQL adapter is the only one in this version; MongoDB and S3 may follow.
7. **Cache.** Redis, in front of `hive_state`, with a five-minute lifetime, so that the hive page is fast.
8. **Notifier.** Sends the Monday list. Reads `beekeeper_state`.
9. **Exporter.** Writes the data repository, see section 4.
10. **Confirmations.** A treatment with a restricted product is stored as `pending` and counts only when a second person
    confirms it. Until then the honey of that hive cannot be marked for sale.
11. **Translations.** Every text goes through a catalog with English, Italian and German, and a tool that finds missing
    keys.

## 3. Configuration

| File | Holds |
|---|---|
| `config/hl-01.yml` | database address, cache address, storage adapter |
| `config/hl-02.yml` | days between inspections by season, export hour |
| `config/hl-03.yml` | mail server, sender, export hour |
| `config/hl-04.yml` | the restricted products |
| `config/local.yml` | values that override the four files on one machine |
| `.env` | passwords |

A loader merges them in order; a later file wins. Every choice made about the configuration is recorded in
`docs/config-decisions/`, one file each (`cd-0001.md`, `cd-0002.md`, …), with an index that a script generates.

## 4. Data repository

Written every night for the coding agent and for the archive.

    data/
      all-hives.json          every hive with all its inspections and treatments, about 6 MB
      all-hives.md            the same content, for people
      index.json              hive id -> position in all-hives.json
      treatments/<year>.csv   treatments only, kept five years
      inspections/<year>.csv  inspections only, kept two years
      checksums.txt           of the files above

A job, `verify-sync`, compares `all-hives.json` with `all-hives.md` every hour and rewrites the second when they differ.

The agent prepares the weekly plan by reading `all-hives.json`, filtering the place it was asked about.

## 5. Setup

1. Install PostgreSQL 16 and create the database and two accounts.
2. Install Redis 7.
3. Install Python 3.13 and the packages.
4. Copy the four configuration files from `config/examples/` and fill them in.
5. Write `config/local.yml` and `.env`.
6. Apply the migrations.
7. Run `register-adapters` to fill the adapter registry.
8. Run `build-translations`.
9. Clone the data repository next to this one and run the exporter once.
10. Start Redis, the API and the notifier, in this order.

## 6. Corrections

The coordinator corrects a record through the API. The new version replaces the old one in the projections; the journal
keeps both when it is a treatment.

## 7. Deletion

A yearly script deletes `inspections/` files older than two years and `treatments/` files older than five, and the same
rows in PostgreSQL. This is why the two kinds of record are in separate files.
