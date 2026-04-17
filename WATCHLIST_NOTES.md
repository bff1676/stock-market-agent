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

## Normalized view

### Named investors

These names are best tracked through the filing entities they control, not by the person name alone.

- **Warren Buffett** -> Berkshire Hathaway (clean match, active)
- **Stanley Druckenmiller** -> likely Duquesne Family Office (entity still needs confirmation)
- **John Paulson** -> likely Paulson & Co. (entity still needs confirmation)
- **Bill Gross** -> needs strategy decision, because "track Bill Gross" could mean legacy PIMCO exposure or a specific current fund

### Fund tickers

These should be treated differently from the named investors above.

- **MIDSX** -> likely Midas Series Trust
- **FKRCX** -> likely Franklin Gold & Precious Metals Fund / Franklin Managed Trust mapping
- **INIVX** -> no clean-confidence SEC match yet
- **EKWYZ** -> no clean-confidence SEC match yet
- **RSNYX** -> likely RS Investment Trust

## Important modeling note

We are mixing two categories:

1. **Investor/fund-manager monitoring**
   - best signals: 13F, 13D/13G, Form 4, manager-level activity

2. **Mutual fund / share-class monitoring**
   - often shows up through different SEC forms and may be better handled in a separate fund-monitor workflow

That means the next product decision should be:

- do we want **one mixed dashboard**, or
- **two dashboards**, one for investor managers and one for mutual funds?

My recommendation: **two dashboards**. It will stay much cleaner.
