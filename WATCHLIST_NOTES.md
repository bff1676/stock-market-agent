# Watchlist Notes

This file captures the current normalized interpretation of the user's requested watchlist.

## Raw list received

- Warren Buffett
- Stanley Druckmiller
- John Paulson
- Bill Gross
- MIDSX
- FKRCX
- INIVX
- EKWYZ
- RSNYX

## Resolved investor entities

These are now good enough to track in the investor-manager dashboard.

- **Warren Buffett** -> **Berkshire Hathaway** -> CIK `0001067983`
- **Stanley Druckenmiller** -> **Duquesne Family Office LLC** -> CIK `0001536411`
- **John Paulson** -> **PAULSON & CO. INC.** -> CIK `0001035674`

## Bill Gross note

Bill Gross is the messy one.

- A clean Bill Gross-specific SEC filing entity did not surface cleanly.
- The best practical proxy I found is **Pacific Investment Management Co LLC** -> CIK `0001163368`
- That is a **legacy proxy**, not a clean current Bill Gross identity

So this entry should stay marked as a judgment call until the user confirms they want the legacy-PIMCO proxy.

## Fund/share-class side

These are separate from the investor-manager entities above.

- **MIDSX** -> likely **Midas Series Trust** -> CIK `0000770200`
- **FKRCX** -> likely **Franklin Gold & Precious Metals Fund** -> CIK `0000083293`
- **RSNYX** -> likely **RS Investment Trust** -> CIK `0000814232`
- **INIVX** -> title identified as **VanEck International Investors Gold A**, but underlying SEC entity/CIK still not cleanly confirmed
- **EKWYZ** -> still unresolved, possibly stale or mistyped

## Product decision

The mixed watchlist now clearly wants **two dashboards**:

1. **Investor managers**
   - 13F
   - 13D/13G
   - Form 4 style monitoring

2. **Funds / share classes**
   - 497 / 497K
   - N-CSR
   - N-PX
   - related fund forms

This keeps the data model much cleaner and avoids pretending that mutual fund disclosure flows are the same thing as manager conviction signals.
