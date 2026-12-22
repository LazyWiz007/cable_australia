# Cable Australia ERP demo: project context

> **Answering questions about the demo?** Read `AGENTS.md` and `GUIDE.md` first. They describe what exists today. This file is the build plan and includes features that are not built yet.

Read this file before writing any code. It explains who the system is for, how the business works, and what the demo must show. When something here is unclear, make the simpler choice and note it in your reply.

Prepared by Webrook Technologies & Consulting (Parashram Gore), 22 December 2026.

---

## 1. What we are building

**Now: a demo site in real ERPNext v16, with Frappe CRM on the same site.**
- Each role and outside party logs in as a demo user, sees the real ERPNext or CRM screens, and does its part of one sample order, from first enquiry to final payment.
- It uses sample data only, with no real bank connection or AI call.
- Its purpose: staff and management see how the new system looks and works, agree on the flow, and feel confident it is simple, before the full build starts.
- It runs on Parashram's own Mac, and every change is kept in his own private GitHub repository (section 6).
- Build it so it can grow into the real system: no edits to core ERPNext files, and every setting, customisation and sample record kept in the custom app `cable_australia`, so a fresh site can be rebuilt from Git.

**Later: the real system.**
- The same base, plus a custom Frappe app for the features that need code, and an AI assistant layer (Frappe Assistant Core).
- Hosted in Australia (Sydney region).
- Use ERPNext v16, the current release. A colleague's technical design says v15; ignore that.

---

## 2. The company

**Cable Australia** supplies electrical cable for infrastructure, industrial and renewable energy projects across Australia.

- **It is a trading company.** It buys cable from overseas manufacturers (mainly China and other Asian countries) and sells it to Australian project customers. It does not make cable. It also assembles some DC solar string harnesses in Melbourne, which is out of scope here.
- **Two warehouses:** Brisbane (QLD) and Melbourne (VIC). They have overhead cranes, cut-to-length machines, and pay-off and take-up machines for large medium-voltage drums.
- **Products:** DC solar cable, battery storage (BESS) cable, low voltage (LV), medium voltage (MV), fire-rated cable, copper and aluminium. All are built to Australian/New Zealand standards (AS/NZS, for example AS/NZS 5000.1).
- **Customers:** electrical contractors and project builders for solar farms, battery storage, data centres and infrastructure. Many sites are remote, such as a solar farm in regional Queensland.
- **Orders are large.** One quotation can exceed A$1M with many lines, and quotations go through revisions (Rev1, Rev2, Rev3).
- **Extra services:** phased delivery from the warehouse for long projects, cut-to-length, site inspections, and cable drum return and reuse.
- **Certified to** ISO 9001, ISO 45001 and ISO 14001.
- **Part of Ojas Group.** Sister companies CabLab (testing lab) and Elecsome (solar panel recycling) are out of scope.

### How it makes money

Margin = customer sell price − landed cost.

Landed cost = supplier price + sea freight + customs and duty + insurance + local delivery.

- **Purchasing is the most important part of the business.** A cheaper purchase price is pure margin, so the system must make vendors compete fairly and stop anyone inflating prices.
- Copper and aluminium prices and the AUD/USD rate move every day. They drive most of the cable cost.
- Cable is sold by the metre but stored on drums. Cutting badly leaves short offcuts that are hard to sell, which wastes margin.
- Freight to remote sites is expensive. Wasted trips, standby time and container storage charges eat margin.

### Why a new system

- They use Odoo today, after moving from MYOB. Staff have not taken to it, and they have spent about A$20,000 on it over two years.
- The main problems are steps left unfinished in the system: arrivals and dispatches not recorded, supplier bills left half-done, invoices raised before goods leave, and the same cable set up twice.
- **The demo must therefore look simple.** Each person sees only their own work and is always told the next thing to do.

---

## 3. Who uses it (8 roles)

**Internal staff**

| Role | What they do in the demo | What they must NOT see or do |
|---|---|---|
| CEO (Neeraj) | Approves the chosen bid, approves any pick that is not the cheapest, re-approves when the next bid is used, gets overdue reminders at week 3, views the dashboard | Cannot change a submitted bid or the locked AI price |
| Sales | Logs enquiries, works the CRM board, makes quotations and revisions, sees order status and whether it has been paid | Cannot see supplier names, bid prices or the supplier's cost. Sees a floor price and margin % only |
| Purchasing | Raises requests for quotation (RFQs), opens bids on the set day, picks a bid (with a written reason if not the cheapest), sends the purchase order, ticks delivery terms, tracks arrival dates | Cannot edit the AI price, enter bids for vendors, or approve its own pick |
| Warehouse (Brisbane, Melbourne) | Inspects arriving drums, accepts or rejects them, scans them into stock, cuts cable (the system suggests the drum), runs pre-dispatch checks, picks a logistics partner | Cannot change prices, or dispatch if the checks fail |
| Accounts | Checks and sends the customer invoice, sends reminders, imports the bank file and matches payments, checks supplier and freight bills, records staff expenses | Cannot pay a supplier bill without a receipt, or pay extra freight charges that were not approved |

**Outside users** (each has its own portal and sees only its own records)

| Role | What they do in the demo |
|---|---|
| Supplier (vendor) | Sees the RFQs it is invited to, submits a sealed bid, uploads test certificates, accepts or declines the purchase order within 2 working days, ticks the arrival date each week |
| Customer | Sends an enquiry (a guest is fine), views quotations, tracks the order and its arrival date, downloads documents and invoices, requests empty drum pickup |
| Logistics partner (trucking company, freight forwarder) | Sees jobs offered to it, accepts or declines them, opens the delivery documents, records arrival on site, uploads the proof of delivery, sends its bill |

Possible numbers from the colleague's design, **not confirmed**: 15 staff, about 30 customers, about 30 suppliers and about 15 logistics partners.

**ERPNext roles for the demo users**

| Demo user | ERPNext roles to give | Notes |
|---|---|---|
| CEO (Neeraj) | Purchase Manager, Sales Manager, Accounts Manager | Approver in the Purchase Order workflow |
| Sales | Sales User, plus a CRM agent in Frappe CRM | Field permission level 1 hides supplier, rate and cost fields |
| Purchasing | Purchase User, Item Manager | Cannot approve its own Purchase Order |
| Warehouse | Stock User, Quality Manager | Restricted to its own warehouse with User Permission |
| Accounts | Accounts User | Bank Reconciliation and Payment Entry |
| Supplier | Supplier (portal user linked to the Supplier contact) | Sees only its own RFQs and orders |
| Customer | Customer (portal user linked to the Customer contact) | Sees only its own quotations, orders and invoices |
| Logistics partner | Day 1: no login. Show it as a Supplier with a rate list | Its own portal comes later in the custom app |

---

## 4. The order flow (the demo story)

| # | Step | Who | What happens |
|---|---|---|---|
| 1 | Enquiry | Sales | The enquiry lands in the CRM, whether it came from the website, email or anywhere else |
| 2 | Stock check | Sales | If in stock, quote now. If not, purchasing raises an RFQ |
| 3 | RFQ sent | Purchasing | The RFQ goes to all invited vendors at once |
| 4 | Sealed bids | Suppliers | Each vendor submits one bid. It locks, and no vendor sees the others |
| 5 | AI price locked | System | The "should-cost" price is worked out and locked before the bids open |
| 6 | Bid opening | Purchasing | All bids open together, side by side with the AI price, the gap to it and the margin each bid leaves |
| 7 | Approval | Neeraj | Approves the pick |
| 8 | Customer quotation | Sales | Sent once the cost and margin are known. The customer confirms |
| 9 | Purchase order | Purchasing → Supplier | Sent under the supplier contract. The supplier accepts or declines within 2 working days. If it declines, the next best bid goes back to Neeraj |
| 10 | Delivery terms | Purchasing | Ticks: via a freight forwarder or direct, to the warehouse or straight to site, and who pays customs and freight |
| 11 | Shipping and arrival date | Supplier, forwarder, purchasing | Each week from the order (weeks 1, 2, 3, 4 and on), each party ticks that the arrival date still holds. A change alerts the warehouse and the customer |
| 12 | Arrival | Warehouse | Inspect, then accept or reject. Accepted drums are scanned into stock. Rejected drums stay out of stock |
| 13 | Pick and cut | Warehouse | The system picks the best drum and records the cut |
| 14 | Pre-dispatch checks | Warehouse | 3 checks must pass before the truck is booked (see 5.4) |
| 15 | Delivery | Logistics partner | Accepts the job, delivers, records arrival and uploads the proof of delivery |
| 16 | Invoice | Accounts | Drafted from the proof of delivery. The accountant checks it and emails it to the customer, copying in the salesperson |
| 17 | Reminders | System | Follow the contract payment terms: week 1 overdue goes to the customer and sales, week 2 adds accounts, week 3 adds the CEO |
| 18 | Payment | Accounts | Commonwealth Bank file imported and matched by invoice number and amount. The deal shows as paid for sales |

Accounts also records all other costs under their own expense heads, such as laptops, travel and logistics bills.

**Documents created for each dispatch:**
- Delivery docket (what is going, to whom and where)
- Packing list (drum numbers, lengths, weights)
- Consignment note (signed by the carrier and the receiver)
- Proof of delivery (photo or signature, with date and time)

**Import documents stored with the order:** commercial invoice, packing list, bill of lading, packing declaration, the ISPM-15 timber drum declaration and, for goods over A$1,000, the customs import declaration (N10).

---

## 5. The five key features (simple versions of 4 on day 1, see section 6)

### 5.1 AI price formula (should-cost)

A fair price for each RFQ line, worked out and **locked before the bids open**. Nobody can edit it afterwards.

```
metal AUD/kg   = (copper or aluminium price in USD per tonne / 1000) / AUD-USD rate
metal cost/m   = metal AUD/kg × metal weight in kg per metre
should-cost/m  = metal cost/m + processing cost/m (insulation, armour, voltage) + freight/m
if there is a 60-day average purchase price:
   final = 70% × should-cost + 30% × 60-day average
variance %     = (bid − final) / final × 100
flag in red if variance > 2%
```

In the demo: custom fields on the Item (metal type, kg per metre, processing cost per metre) and on the RFQ and Supplier Quotation lines (should-cost, AI price, locked at, variance %). A Server Script fills them and makes the AI price read-only once locked. Bids above 2% show a red indicator. The copper price and exchange rate are typed into a settings record for the demo; a live feed comes later.

### 5.2 Collusion checks

- Bids are sealed until the opening time. Standard ERPNext supplier quotations are NOT sealed, so the day 1 demo cannot show this. Say so plainly when showing it; true sealing is in the custom app.
- Vendors never see each other's bids.
- The AI price cannot be edited once locked.
- The cost on the sales order locks once the purchase order is approved.
- Picking a bid that is not the cheapest needs a written reason plus Neeraj's approval.
- The system flags any vendor that shares a bank account, ABN or phone number with a staff member. Put one such warning in the sample data.
- Every action is logged with who did it and when. In ERPNext, turn on Track Changes for these documents so each one shows its version history.

### 5.3 Drum cutting

Each drum has a number, a cable type, a warehouse, its starting length, remaining length, reserved length, empty drum weight and a status. Statuses are full, partial, offcut, on hold, at the customer and scrapped.

To cut, the system finds drums with enough free length for the order plus trim (0.5%). It picks the **smallest drum that fits**, so partial drums are used before full ones. Anything left under 50 m becomes an "offcut" and is flagged to sales to clear. Empty drums sent to customers are tracked until they come back.

### 5.4 Remote site delivery

Three checks must pass before dispatch:
1. The site is ready to unload, with a crane or unloading area confirmed by the customer.
2. The driver's site induction is done.
3. The document pack is complete.

Also:
- The truck type (flatbed, tail lift, crane truck) follows from the heaviest drum's weight.
- The logistics rate contract can be per kilometre, per city or per load by weight, and the job charge is worked out from it.
- Proof of delivery records arrival time and signed time. Unloading is free for 2 hours, and standby claimed beyond that is checked against those times.
- The freight bill is checked against the contract rate plus any approved extras. Anything above is held.
- Container storage alerts go out 72 hours and 24 hours before the port's free days end.

### 5.5 Certificates

- Every drum needs its manufacturer test certificate (MTC), uploaded by the supplier, before it can be sold or dispatched. A drum without one shows as blocked.
- The customer downloads one pack per delivery: test certificates, AS/NZS certificates, packing list, invoice and proof of delivery.

---

## 6. Demo set-up in ERPNext

### Where it runs: Parashram's Mac (decided 22 Dec 2026)
- MacBook Pro with Apple Silicon (arm64), macOS, Docker Desktop.
- Use the **frappe_docker development container**, not `pwd.yml`. `pwd.yml` uses a fixed image, so a custom app cannot be developed in it. The development container keeps the bench folder on the Mac, so the custom app is a normal folder that Git can track.
- Folder layout on the Mac:
  ```
  ~/cable-australia/
    frappe_docker/                      # cloned from Frappe, NOT our repo
      .devcontainer/                    # copied from devcontainer-example
      development/frappe-bench/
        apps/frappe, apps/erpnext, apps/crm   # Frappe's code, NOT our repo
        apps/cable_australia/           # OUR repo, pushed to GitHub
        sites/development.localhost/    # database and site config, never in Git
  ```
- Claude Code runs on the Mac. Run `bench` inside the container: `docker compose -f ~/cable-australia/frappe_docker/.devcontainer/docker-compose.yml exec frappe bash -lc "cd /workspace/development/frappe-bench && bench <command>"`. Check the service name in that compose file first; it is expected to be `frappe`.
- Open the site at http://development.localhost:8000 (use Chrome; if the name does not resolve, add `127.0.0.1 development.localhost` to `/etc/hosts`). Log in as Administrator with the admin password chosen at install.

### First-time setup (about 45 to 60 minutes, mostly downloads)
Ask before any step that needs Parashram's password or a GitHub login.
1. Check Docker Desktop is running and has at least 8 GB of memory (Settings → Resources). Check `git` and `gh` are installed and `gh auth status` shows he is logged in.
2. `mkdir -p ~/cable-australia && cd ~/cable-australia && git clone https://github.com/frappe/frappe_docker && cd frappe_docker && cp -R devcontainer-example .devcontainer`
3. Start the containers: `docker compose -f .devcontainer/docker-compose.yml up -d`.
4. Inside the container: `cd /workspace/development && python installer.py --help`, then run it for Frappe `version-16` with ERPNext `version-16` and site `development.localhost`. Its defaults already target version-16. If it asks questions you cannot answer, ask Parashram.
5. Add Frappe CRM, branch `version-16` (the CRM `main` branch is no longer updated): `bench get-app --branch version-16 crm`, then `bench --site development.localhost install-app crm`.
6. `bench --site development.localhost set-config developer_mode 1`, `bench set-config -g server_script_enabled 1`, then `bench start` (leave it running in the background).
7. Run the setup wizard through the API or browser: Australia, AUD, company "Cable Australia (Demo)". Do NOT tick ERPNext's generic demo data.
8. Create the app: `bench new-app cable_australia` (title "Cable Australia", publisher "Webrook Technologies & Consulting", licence: ask Parashram, default MIT), then `bench --site development.localhost install-app cable_australia`.
9. Push it: in `apps/cable_australia`, run `gh repo create cable_australia --private --source . --push` (or add the remote Parashram gives you). Never make the repo public.
10. If installer.py fails on Python packages, read the error, check the frappe_docker GitHub issues for a fix, and tell Parashram before changing versions.

### What goes in Git (the `cable_australia` repo)
| In the repo | Never in the repo |
|---|---|
| `hooks.py` with a `fixtures` list, filtered to our records only | `frappe`, `erpnext`, `crm` code (pulled from Frappe at branch version-16) |
| `fixtures/` JSON from `bench --site development.localhost export-fixtures`: Custom Field, Property Setter, Workflow (and states and actions), Role, Server Script, Client Script, Notification, Print Format, Workspace, Custom DocPerm | The database, `site_config.json`, backups, `.env` files |
| `cable_australia/demo/setup.py`: re-runnable code that creates the company settings, warehouses, items, drums, users, suppliers, customers and the sample order from section 7. Run it with `bench --site development.localhost execute cable_australia.demo.setup.run` | Real passwords, API keys or tokens. Demo users share one fictional password, written in the README |
| Custom code for later features, `README.md` with setup steps, and this `CLAUDE.md` | Any real Cable Australia customer, supplier or price data |

- Tag every custom field, property setter and script with the module "Cable Australia" so the fixture filters export only ours. Do not export ERPNext's own records.
- **Commit routine:** change something (in the browser or in code) → `export-fixtures` → check `git diff` → commit with a plain message such as "Add certificate check on Delivery Note" → push. Commit after each working step, not once at the end.
- **Proof it works:** at the end, create a second site (`bench new-site test.localhost`), install erpnext, crm and cable_australia, run `migrate` and the demo setup, and check the sample order is there. Then drop the test site.

### How to build
1. Everything lives in the `cable_australia` app: settings as fixtures, sample data in `demo/setup.py`. Running the setup twice must do no harm.
2. Never edit core `frappe`, `erpnext` or `crm` files. Use only Customize Form, Custom Field, Property Setter, Workflow, Server Script, Client Script, Role and permission settings, Print Format and Notification, plus code in our own app.
3. Prefer standard ERPNext screens and features. Add custom fields only where a step needs them.
4. Company: "Cable Australia (Demo)". Currency AUD, Australian chart of accounts, GST 10%. Warehouses Brisbane and Melbourne.
5. Cables are Items sold in metres, with batch tracking on: **one Batch = one drum**, and the batch quantity is its remaining length.

### Which ERPNext screen does each step

| # | Step | ERPNext or CRM screen | Standard or custom |
|---|---|---|---|
| 1 | Enquiry | Frappe CRM Lead, then Deal (at `/crm`) | Standard |
| 2 | Stock check | Stock balance, batch-wise balance | Standard |
| 3 | RFQ sent | Request for Quotation | Standard |
| 4 | Bids | Supplier portal, Supplier Quotation | Standard, but NOT sealed |
| 5 | AI price locked | Custom fields on the RFQ and Supplier Quotation, plus a Server Script | Custom |
| 6 | Bid opening | Supplier Quotation Comparison report | Standard |
| 7 | Approval by Neeraj | Workflow on Purchase Order | Standard tool |
| 8 | Customer quotation | Quotation created from the CRM Deal | Standard |
| 9 | Purchase order, accept or decline | Purchase Order in the supplier portal. Accept or decline needs custom fields | Partly custom |
| 10 | Delivery terms | Incoterm field plus custom check fields on the Purchase Order | Mostly standard |
| 11 | Weekly arrival-date checks | Custom child table on the Purchase Order | Custom |
| 12 | Arrival and inspection | Purchase Receipt with Quality Inspection, one batch per drum | Standard |
| 13 | Pick and cut | Delivery Note with batch selection | Standard. Best-fit drum pick is custom |
| 14 | Pre-dispatch checks | Custom check fields on the Delivery Note, plus a Server Script that blocks submit | Custom |
| 15 | Delivery and proof | Delivery Note attachments. A logistics partner portal comes later | Partly custom |
| 16 | Invoice | Sales Invoice from the Delivery Note | Standard |
| 17 | Reminders | Payment terms, Dunning and Notification | Standard tools |
| 18 | Payment | Bank Statement Import and Bank Reconciliation Tool, using a sample CSV | Standard |

Also standard: Landed Cost Voucher for freight and duty, customer portal (quotations, orders, invoices), and field permission levels to hide prices from sales.

### Day 1 scope (about 8 hours)
1. Site with ERPNext and Frappe CRM, Server Scripts on: about 1 hour
2. Company, accounts, GST, warehouses, drum-tracked cable items: about 1 hour
3. Demo users for the 8 roles, including supplier and customer portal users. Sales cannot see supplier prices: about 1 hour
4. Sample data loaded by the script: about 1 hour
5. Walk the sample order through steps 1 to 18 with standard screens, then fix gaps: about 2 hours
6. Simple versions of 4 key features: about 2 hours
   - Certificates: a "Test certificate" attachment on Batch. A Server Script blocks Delivery Note submit if any drum lacks one.
   - Remote site: the 3 pre-dispatch checks on the Delivery Note, blocking submit until all are ticked.
   - AI price: should-cost and variance % fields, computed from the item's metal weight and a sample copper price. Over 2% shows as a red indicator.
   - Collusion: the Purchase Order approval workflow for Neeraj, a written reason when not the cheapest, and prices hidden from sales.

If time is left: a Server Script that flags a supplier sharing a bank account or ABN with an employee.

### Later (custom app, about 3 weeks)
- Truly sealed bids that stay hidden until the opening time
- Best-fit drum pick and the offcut flag
- Logistics partner portal, GPS proof of delivery and the freight bill check
- Weekly arrival-date ticks and the supplier accept or decline flow
- Container storage alerts
- AI assistant and agents (Frappe Assistant Core)

### Out of scope for the demo
- Real bank connection, real AI calls and a live copper price feed
- Real emails: keep outgoing email off, or send only to test addresses
- The full freight forwarding module, the reordering agent and the supplier bill reader

---

## 7. Sample data (fictional; do not use real company names)

Demo users: one per role, with names such as "Neeraj (CEO) demo", "Sales demo", "Purchasing demo", "Warehouse Brisbane demo" and "Accounts demo". There is one portal login for each sample customer, supplier and logistics partner. Use a simple shared demo password and list it in the README.

All prices and rates below are **sample values for the demo**, not current market prices.

- **Customer:** "SunPeak Energy Contractors", building the "Ridgeview Solar Farm" in regional Queensland.
- **Order line 1, in stock:** 300 m of 4-core 16 mm² copper cable.
  - Brisbane drums: DRM-2026-0101 (1,000 m), DRM-2026-0102 (320 m), DRM-2026-0103 (45 m, offcut).
  - The system picks 0102. It cuts 301.5 m including trim, leaving 18.5 m, which becomes a flagged offcut.
- **Order line 2, not in stock:** 3,000 m of 1-core 240 mm² copper cable, XLPE, 0.6/1 kV, which triggers an RFQ.
  - Metal weight 2.15 kg/m (approximate)
  - Copper US$10,000/t (sample)
  - AUD/USD 0.66 (sample)
  - Processing cost A$6.00/m
  - Freight A$1.50/m
  - 60-day average price A$41.00/m
  - Should-cost before blending: A$40.08/m. Locked AI price after blending: A$40.35/m.
- **Bids for line 2:**

  | Supplier | Bid (A$/m) | Variance | Note |
  |---|---|---|---|
  | Supplier A (preferred) | 40.10 | −0.6% | |
  | Supplier B | 41.50 | +2.8% | Flagged red |
  | Supplier C (new) | 39.20 | −2.9% | Cheapest |

  Story: purchasing picks A, the preferred and proven supplier, and writes a reason. Neeraj approves.
- **Customer sell price:** A$46.00/m for line 2. Show the margin %.
- **Logistics partners:** "Outback Haul" (per-km rate, crane truck) and "Coastline Freight" (per-city rate).
- **Collusion warning:** Supplier B shares a bank account number with a sample staff member.

---

## 8. How to make decisions

1. Simpler beats complete. This is a demo for people who found Odoo hard.
2. Standard ERPNext first. Build custom only for the 5 features. Where a standard label confuses, rename it in Customize Form, for example "Batch" to "Drum".
3. Give each role a workspace with only the shortcuts it needs: at most about 5 main actions, and hide the modules it does not use.
4. Never show bid prices or supplier names to sales, or one vendor's bid to another vendor.
5. Use Australian English (metre, aluminium), AUD, GST at 10% and dates as DD/MM/YYYY.
6. If a rule here conflicts with what works in ERPNext, follow ERPNext's standard way and say what you changed.

**The demo is done when** each demo user can log in, find their step on their workspace, and the sample order goes from CRM enquiry to matched payment in about 20 minutes. The 4 day-1 features must each be visible once, and the warehouse and portal screens must work on a phone.

---

## 9. Open questions (do not block the demo)

- Does Cable Australia serve mine sites? The colleague's design assumes "mining and solar clients", but we only know of infrastructure, industrial and renewable energy work. Use a solar farm in the demo.
- User numbers (15 staff, ~30 customers, ~30 suppliers, ~15 logistics partners) are unconfirmed.
- Thresholds (2% variance, 50 m offcut, 0.5% trim, 2 days for suppliers to reply, 2 hours free unloading, 72 and 24 hour alerts) are proposed defaults that Neeraj still needs to sign off.
- Cost and timeline for the real build are not yet agreed.
- Showing the demo to staff: it runs on Parashram's Mac, so they see it on his screen. A shared online copy (Frappe Cloud or a small server) can be set up later from the same Git repo.
- Cash-basis GST and Australian BAS: check the community Australian localisation app later. Not needed for the demo.

## 10. Reference documents

- Client proposal (plain language): "ERPNext proposal for Cable Australia" in Google Docs
- Colleague's technical files: `Cable_Australia_ERPNext_Architecture_Pitch.pptx`, `Cable_Australia_ERPNext_HLD_LLD_Technical_Design_v1.docx`, `Cable_Australia_ERPNext_Step_by_Step_Implementation_Guide_v1.docx`
