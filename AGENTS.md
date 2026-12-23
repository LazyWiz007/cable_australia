# For AI assistants

This repository is the `cable_australia` app: a **demo** of an ERP system for Cable Australia, built on ERPNext v16 and Frappe CRM. All data in it is fictional.

## Answering questions about the demo

Read [GUIDE.md](GUIDE.md) first. It is the source of truth for what the demo holds today: the roles, the order flow, the rules, the sample data and what is missing.

| Question | Read |
|---|---|
| What is this? Who does what? How do I create an order, ask suppliers, get approval, deliver, invoice? | `GUIDE.md` |
| How do I present it in 20 minutes, reset it or play it by script? | `DEMO.md` |
| How do I install it? | `README.md` |
| What is the business background and the plan for the full system? | `CLAUDE.md` |
| Exactly how does a rule work? | The code, listed below |

When you answer:

- Many readers are not technical. Use plain words, name the role that does the step, and give the exact button names from `GUIDE.md`.
- `CLAUDE.md` is the **plan**, and includes features that are not built. Never describe something as working because `CLAUDE.md` mentions it. Check section 9 of `GUIDE.md`.
- Bids are locked, **not sealed**. The "AI price" is a formula, not a call to an AI model. Reading a cable list on the Order cable page (`features/order_reader.py`) uses prepared readings of two sample files, and cable advice (`features/cable_advice.py`) uses a prepared answer for one sample project, so the demo calls no AI. The live AI versions of both are built, off without a key, and untested against the real service. Advice is only a suggestion until a cable expert approves it, and it does not calculate current rating or voltage drop. Everything else in rate contract orders is automatic rules, not AI, and the truck on the map is simulated.
- Prices, rates and limits are samples or proposals, not real or agreed figures.
- Having this repository does not mean the system is running. Do not claim to see live orders or stock.
- If the guide and the code disagree, trust the code and say so.

## Where things are

| Path, under `cable_australia/` | What it does |
|---|---|
| `features/ai_price.py` | AI price formula, locking, gap to each bid, one bid per supplier |
| `features/collusion.py` | Cheapest-bid check, written reason, shared bank account, ABN and phone warning |
| `features/purchase_order.py` | Lock during approval, supplier reply date, arrival date |
| `features/ways_in.py`, `public/js/ask_for_a_price.js` | Ask for a price page, and a CRM deal for orders placed online or by phone |
| `features/order_updates.py`, `public/js/your_deliveries.js` | Customer updates on every order, the weekly update, and the Your deliveries page |
| `features/ceo_summary.py`, `public/js/ceo_summary.js` | Neeraj's summary on CEO Home: approvals, what is late, margin on open orders |
| `features/supplier_portal.py`, `public/js/your_orders.js` | The supplier's Your orders page: accept or decline, weekly arrival date, drums and certificates |
| `features/receiving.py` | Receive drums, inspect, reject |
| `features/picking.py`, `features/drums.py` | Smallest drum that fits, trim, offcut and drum status |
| `features/dispatch.py` | Certificates, the three checks, proof of delivery |
| `features/contract.py` | Rate contracts: copper-linked price, customer orders, automatic steps, tracking, signing |
| `features/order_reader.py` | Suggests order lines from a cable list: prepared readings in the demo, Claude when a key is set |
| `features/cable_advice.py`, `cable_australia/doctype/cable_advice/` | Suggests cables for a customer's project, expert approval, quotation |
| `features/ai.py` | The one place that calls Claude, when a key is set |
| `features/documents.py` | Delivery papers and signed proof as PDFs |
| `www/`, `public/js/order_cable.js`, `public/js/track_order.js` | The customer's Order cable and Track order pages |
| `features/bank.py` | Match payments to invoices |
| `features/crm.py` | Link a deal to an existing customer |
| `permissions.py`, `overrides.py` | Hide suppliers and cost from sales |
| `cable_australia/report/bid_comparison/` | The Compare bids report |
| `fixtures/` | Fields, approval workflow, permissions, home screens, reminders |
| `demo/setup.py`, `demo/users.py`, `demo/trading.py` | Sample data and logins |
| `demo/background.py` | Other customers, enquiries, quotations and invoices |
| `demo/contract.py` | SunPeak's sample contract, and an order against it played by script |
| `demo/order.py` | Plays the sample order, and resets it |
| `hooks.py` | Connects all of the above to ERPNext |

## Changing the code

Follow the build rules in `CLAUDE.md`. Never edit core `frappe`, `erpnext` or `crm` files, and never commit real customer, supplier or price data, passwords or keys. If you change what a person sees or does, update `GUIDE.md` too.
