# Cable Australia ERP demo

Settings, customisations and sample data for the Cable Australia demo on ERPNext v16 with Frappe CRM. All data is fictional.

**New here? Start with [GUIDE.md](GUIDE.md).** It explains what the demo holds, what each role does, and how an order goes from a customer's enquiry, through supplier bids and CEO approval, to payment.

| File | For |
|---|---|
| [GUIDE.md](GUIDE.md) | Anyone using or trying the demo |
| [DEMO.md](DEMO.md) | The person presenting it |
| [AGENTS.md](AGENTS.md) | AI assistants. Open this repository in one and ask it about the demo |
| [CLAUDE.md](CLAUDE.md) | The business background and build plan. It includes features that are not built yet |

The rest of this page is for developers.

## Set up a site

You need a Frappe v16 bench (frappe_docker development container) with `erpnext` and `crm` on branch `version-16`.

```bash
bench get-app <this repository>
bench --site development.localhost install-app cable_australia
bench --site development.localhost migrate
bench --site development.localhost execute cable_australia.demo.setup.run
```

Before opening the site, turn on developer mode and server scripts, and keep email off:

```bash
bench --site development.localhost set-config developer_mode 1
bench set-config -g server_script_enabled 1
bench --site development.localhost set-config mute_emails 1
```

When running frappe_docker without VS Code, publish ports 8000 and 9000 of the `frappe` service on `127.0.0.1` in `.devcontainer/docker-compose.yml`.

## AI key (optional)

The demo needs no key. Without one, the Order cable page reads only the two sample files in `cable_australia/demo/samples`, using prepared readings (`readings.json`), and cable advice works only for the sample project (`project.json`). Neither costs anything. Neeraj's summary needs no key either: it is written by fixed rules.

To read any cable list and advise on any project with Claude, which is paid, create a key in the [Claude Console](https://platform.claude.com/), then add it to the site. It is kept in `site_config.json`, which is never in Git. Allow a minute for the site to notice it.

```bash
bench --site development.localhost set-config anthropic_api_key <your key>
```

If the bench was set up before this feature, first run `bench setup requirements --python cable_australia`. A file that could not be read leaves the reason in the Error Log, under "Cable list not read". Failed advice is under "Cable advice not made", and a failed summary under "CEO summary not written".

## Demo logins

Everyone shares one fictional password: `CableDemo2026`. Use it only on this local demo.

| Login | Who | Starts on |
|---|---|---|
| `ceo@example.com` | Neeraj (CEO) | CEO Home |
| `sales@example.com` | Sales | Sales Home |
| `expert@example.com` | Cable expert | Expert Home |
| `purchasing@example.com` | Purchasing | Purchasing Home |
| `warehouse.brisbane@example.com` | Warehouse, Brisbane | Warehouse Home |
| `warehouse.melbourne@example.com` | Warehouse, Melbourne | Warehouse Home |
| `accounts@example.com` | Accounts | Accounts Home |
| `customer@example.com` | SunPeak Energy Contractors | Customer portal |
| `supplier.a@example.com`, `supplier.b@example.com`, `supplier.c@example.com` | Suppliers A, B and C | Supplier portal |

Logistics partners have no login yet. Permissions, hidden cost fields and home screens are in `cable_australia/fixtures`. After changing them in the browser, run `bench --site development.localhost export-fixtures --app cable_australia`.

## Branding

The logo is `public/images/logo.png` (`mark.png` is the square version). The button blue, `#0147ba`, comes from the logo and is set once in `public/css/brand.css`. `branding.py` puts them on the sign-in page, portals, CRM and printed documents.

## The four key features

| Feature | What it does | Code |
|---|---|---|
| AI price | Sending an RFQ works out a fair price per metre and locks it. Each bid shows its gap to that price, red above 2%. Rates are in Cable Price Settings. | `features/ai_price.py` |
| Approval and warnings | Neeraj approves every purchase order. A bid that is not the cheapest needs a written reason. Shared bank accounts, ABNs and phone numbers with staff are flagged. | `features/collusion.py` |
| Certificates | A drum without a test certificate cannot be dispatched. | `features/dispatch.py` |
| Pre-dispatch checks | A delivery cannot be submitted until all three site checks are ticked. | `features/dispatch.py` |

Three helpers keep the screens short: **Receive drums** (`features/receiving.py`), **Suggest drums**, which picks the smallest drum that fits (`features/picking.py`), and **Match to invoices** for bank payments (`features/bank.py`).

Bids are locked once sent, but they are not sealed: purchasing and the CEO can open them as they arrive.

## The sample order

To show it to people by hand, follow [DEMO.md](DEMO.md).

After `demo.setup.run`, these commands play the order from enquiry to matched payment. Each step runs as the demo user who would do it.

| To do this | Run |
|---|---|
| Play the whole order | `bench --site development.localhost execute cable_australia.demo.order.run` |
| Play a rate contract order | `bench --site development.localhost execute cable_australia.demo.contract.run` |
| Stop after a step, then carry on by hand | `bench --site development.localhost execute cable_australia.demo.order.run --kwargs '{"upto": 8}'` |
| Make the bank file for matching by hand | `bench --site development.localhost execute cable_australia.demo.order.bank_file` |
| Clear the order and start again | `bench --site development.localhost execute cable_australia.demo.order.reset` |

`reset` removes every enquiry, quotation, order, delivery, invoice and payment on the demo site, including ones made by hand. It then puts back the other customers' sample work (`demo/background.py`). It refuses to run on any other site.

The purchase order goes through these states: Draft, Waiting for Approval, Approved (Neeraj agrees with the pick), Sent to Supplier.
