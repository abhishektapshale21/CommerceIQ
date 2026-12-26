# Business findings from verified synthetic data

- Default 112,000 order dataset delivered net merchandise sales **₹145.19 crore**, margin **26.58%**. 2024 sales ₹633,182,763.35 vs 2025 ₹818,755,129.40 (+29.31%). Track profit and sales together.
- Electronics revenue approximately ₹103.16 crore (around 71% of net sales); Fashion delivered 44,625 units. Protect revenue-critical inventory and investigate low-ticket cross-selling.
- Mobile App accounted for ₹82.26 crore sales vs Web ₹48.39 crore and Marketplace ₹14.54 crore. Evaluate channel costs/retention before allocating marketing budget.
- 35,443 purchasing customers; 76.55% repeat rate over full two-year scope. 15,278 customers classified lapsed at cutoff. Test win-back messages with a holdout (repeat purchase is not cohort retention).
- Carrier SLA: RoadExpress 64.79% vs ParcelRoute 78.94%, SwiftShip 85.77%. RoadExpress UP 53.69%, RJ 54.88%; compare equivalent routes and investigate capacity/SLA promises.
- Late shipment ratings mean 2.92 vs on-time 4.29. Test proactive delivery updates and fulfillment interventions; correlation is not causation.

Source: verified_results.json, produced by PostgreSQL after all data was loaded, checked and reconciled. Both fact grains return exactly ₹1,451,937,892.75 sales. The generator deliberately models varied product mix, logistics and customer behaviors. These observations illustrate analysis, not empirical real-company findings.
