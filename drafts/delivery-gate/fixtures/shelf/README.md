# Shelf

Lending software for small libraries. The code is public on GitHub, under the MIT licence, and people outside the team
send pull requests: about ten a month.

## Who works on it

Four maintainers: Ada, Bo, Cy and Dee. Ada and Bo can publish. Everyone else sends pull requests from a fork.

## How we release

- **Hosted service**: we run it ourselves for thirty libraries. We would like to deploy finished work the same day.
  Today it waits on `develop` until somebody merges `develop` into `main`, about every three weeks.
- **Self-hosted**: some libraries run version 2 on their own machine. We promised them security fixes for version 2 until
  the end of 2027. New features go only into version 3, the one we host.

Twice this year a fix made on `main` in a hurry was missing from the next release, because nobody brought it back to
`develop`. In October Cy merged a change of his own that nobody else had read, and the service was down for a morning.

Version 2 lives on the branch `v2`. Nobody has touched its workflows since version 3 came out.

## Working on it

`npm ci && npm test`. The tests take two minutes.
