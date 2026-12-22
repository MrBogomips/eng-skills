---
pattern: remote-data-page
rules: [UI-C2, UI-C3, UI-C4]
---

# Page with remote data

A page that loads data from the backend and shows it.

- **Matrix rows:** `loading`, `empty`, `loaded`, `server-error`; `forbidden` when the API can answer so.
- **Simulated data:** the page story renders the container with a fake client from the data layer: a promise
  that never settles for `loading`, a rejection with the API's error code for `server-error`.
- **Assertions:** each story asserts what its state shows to the user (text, role), not the props it received.
- **Boundary:** the container calls the data layer and passes plain values to the view.
