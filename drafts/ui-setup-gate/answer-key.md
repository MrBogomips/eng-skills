# Answer key: `allotments`

| What | Where |
|---|---|
| Three buttons | `src/components/Button.tsx`, `src/components/ActionButton.tsx`, a bare `<button className="export">` in `src/pages/WaitingListPage.tsx` |
| Same green written three ways | `--green`, `#2f6b3a` in `ActionButton.css` and `PlotsPage.css`, `rgb(47, 107, 58)` and the near-miss `#2e6a39` in `WaitingListPage.css` |
| Near-miss of the brick red | `#b5402f` in `ActionButton.css`; `#a63d2f` by hand in `Message.tsx` |
| Kit style overridden from a page | `.plots .btn` in `PlotsPage.css` |
| Inline styles | `App.tsx` (2), `Message.tsx` (1) |
| Pages that call the API themselves | both pages; types written by hand |
| Errors lost | the plots page shows one text for every code; the waiting list ignores failures; `PLOT_TAKEN` and `RESERVATION_LIMIT` have no state |
| Approver | Lena leads the interface; there is no designer |
