# Cable Australia ERP demo: user guide

This guide explains what the demo holds, what each person does, and how one order moves from a customer's first enquiry to the final payment.

Everything in it is fictional: companies, people, prices, bank details and documents. No real bank, email or live price feed is connected.

**Contents**

1. [What this demo is](#1-what-this-demo-is)
2. [Getting in](#2-getting-in)
3. [Who does what](#3-who-does-what)
4. [The whole flow at a glance](#4-the-whole-flow-at-a-glance)
5. [Step by step: a full order](#5-step-by-step-a-full-order)
6. [When things do not go to plan](#6-when-things-do-not-go-to-plan)
7. [The rules the system enforces](#7-the-rules-the-system-enforces)
8. [What sample data is inside](#8-what-sample-data-is-inside)
9. [What is not in the demo yet](#9-what-is-not-in-the-demo-yet)
10. [Common questions](#10-common-questions)
11. [Words used](#11-words-used)
12. [The order that runs itself: rate contracts](#12-the-order-that-runs-itself-rate-contracts)
13. [Advice for a customer's project](#13-advice-for-a-customers-project)
14. [Keeping the customer updated](#14-keeping-the-customer-updated)
15. [Every way in, one system](#15-every-way-in-one-system)

---

## 1. What this demo is

Cable Australia buys electrical cable from manufacturers and sells it to project customers such as solar farm builders. This demo shows how one system can run that work.

It is built on two products used together:

- **ERPNext** handles quotations, purchasing, stock, deliveries, invoices and payments.
- **Frappe CRM** handles customer enquiries and deals.

Each person signs in and sees a home screen with only their own work. The demo adds these things to the standard products:

| Feature | In plain words |
|---|---|
| **AI price** | A fair price per metre, worked out by a fixed formula before suppliers bid, so purchasing can tell a good bid from a high one |
| **Bid comparison and CEO approval** | All bids side by side. No purchase order goes out until the CEO approves it |
| **Collusion warning** | A warning if a supplier shares a bank account, ABN or phone number with a staff member |
| **Drum tracking** | Every drum has its own number, metres left and status. The system suggests which drum to cut |
| **Certificates** | A drum without its test certificate cannot leave the warehouse |
| **Checks before the truck leaves** | Three checks must be ticked before goods can be sent |
| **Rate contracts** | A regular customer orders from its own price list on a phone. The system prepares the delivery and the invoice by itself. See [section 12](#12-the-order-that-runs-itself-rate-contracts) |
| **Cable advice** | A customer describes a project. The system suggests which cables it needs, and a cable expert approves them before anything is quoted. See [section 13](#13-advice-for-a-customers-project) |
| **Supplier page** | Suppliers accept orders, confirm arrival dates each week and send certificates themselves. Staff no longer chase them or type it in |
| **One place for every enquiry and order** | Website, phone, email or a project to advise on: each one lands in the same CRM and ERP. See [section 15](#15-every-way-in-one-system) |
| **Customer updates** | The customer is told each time something happens to an order, and at least once a week. Nobody has to call and ask. See [section 14](#14-keeping-the-customer-updated) |
| **CEO summary** | Neeraj signs in to a short summary: what needs approval, what is late, and the margin on open orders while it can still change |
| **Payment matching** | Bank deposits are matched to invoices by invoice number and exact amount |

"AI price" is the feature's name. In the demo it is a formula, and no AI service is called.

## 2. Getting in

1. Open the demo's address in Chrome. On the computer it was built on, that is `http://development.localhost:8000`. That address works only on that computer.
2. Sign in with one of the logins below. Everyone shares the password `CableDemo2026`.
3. To act as someone else, sign out and sign in as them. It is easier to give each person their own Chrome profile.

| Sign in as | Login |
|---|---|
| CEO (Neeraj) | `ceo@example.com` |
| Sales | `sales@example.com` |
| Cable expert | `expert@example.com` |
| Purchasing | `purchasing@example.com` |
| Warehouse, Brisbane | `warehouse.brisbane@example.com` |
| Warehouse, Melbourne | `warehouse.melbourne@example.com` |
| Accounts | `accounts@example.com` |
| Customer (SunPeak Energy Contractors) | `customer@example.com` |
| Suppliers A, B and C | `supplier.a@example.com`, `supplier.b@example.com`, `supplier.c@example.com` |

Downloading this repository gives you the code and this guide, not a running system. To install it, see [README.md](README.md#set-up-a-site). That is a job for a developer.

**Save and Submit.** You will see both throughout. **Save** keeps a draft you can still change. **Submit** makes it final and passes it on.

## 3. Who does what

### Sales

**Does:** logs enquiries, prepares cable advice for a project, checks stock, sends quotations and revisions, turns an accepted quotation into a sales order, follows whether the customer has paid.

**Home screen:** Enquiries and deals, Cable advice, Drums in stock, Quotations, Sales orders, Invoices and payments, Rate contracts.

**Cannot:** see suppliers, bids, purchase orders or what the cable cost, or approve cable advice.

### Cable expert

**Does:** checks the cables suggested for a customer's project, corrects them and approves them.

**Home screen:** Cable advice to approve, All cable advice, Drums in stock.

**Cannot:** see suppliers, bids, costs, quotations or invoices.

### Purchasing

**Does:** asks suppliers for prices, compares bids, picks one, gives a reason if it is not the cheapest, sends the approved purchase order, sets the delivery terms, and follows the supplier's answers and arrival dates.

**Home screen:** Requests for quotation, Supplier bids, Compare bids, Purchase orders, Suppliers.

**Cannot:** approve its own pick, enter or change a supplier's bid, change the AI price, or change an order while the CEO has it.

### CEO (Neeraj)

**Does:** approves purchase orders or sends them back, cancels an order a supplier declined, watches sales orders, deals and overdue invoices.

**Home screen:** a summary of the day, then Purchase orders to approve, Compare bids, Sales orders, Overdue invoices, CRM deals.

**The summary** is worked out from the live records each time the page opens. Press any line to open its record. Only the CEO can see it.

- **Needs your approval:** each purchase waiting, whether it is the cheapest bid, purchasing's reason, any supplier warning, and the margin it leaves at our list price.
- **Late:** suppliers who declined, have not answered, have moved the date past when it is needed, or have not confirmed it for over a week. Also deliveries past their promised date, deliveries not invoiced, and unpaid invoices.
- **Margin while it can still change:** confirmed orders not fully invoiced, and open quotations, lowest margin first. The cost is the stock value, or the purchase price plus sea freight for cable still to arrive. Delivery to site is not included. If the cable has no stock value and no approved purchase, it says the cost is not known yet.

A margin under the target shows in red. The target is 8%, set in **Cable Price Settings**. It is a proposed figure that Neeraj still has to agree.

The summary is written by fixed rules, not AI, and says so. If an administrator adds an AI key, a **Write it with AI** button appears. It sends these figures, with customer and supplier names, to Claude, Anthropic's AI service, only when Neeraj presses it. That part has not been tried with a live AI service.

**Cannot:** change a supplier's bid or the locked AI price.

### Warehouse (Brisbane and Melbourne)

**Does:** receives and checks drums, attaches test certificates, chooses drums for an order, completes the checks before the truck leaves, records the proof of delivery.

**Home screen:** Orders arriving, Receive drums, Orders to send out, Drums, Deliveries.

**Cannot:** send goods out with a check missing or a certificate missing, or change the agreed price. Each warehouse works only with its own stock.

### Accounts

**Does:** invoices the customer, records supplier and freight bills, records other expenses, imports the bank file, matches payments, follows overdue invoices.

**Home screen:** Deliveries to invoice, Customer invoices, Overdue invoices, Arrivals to bill, Supplier and freight bills, Match bank payments, Other expenses.

**Cannot:** invoice a delivery that has no proof of delivery, or bill supplier goods that were never received.

### Supplier (outside login)

**Does:** sends one bid on each request it was invited to. Accepts or declines its orders, confirms the arrival date each week, and sends drum numbers and test certificates. Sees its own invoices.

**Home screen:** Your orders, which shows what is waiting for it. It works on a phone.

**Cannot:** see other suppliers' bids, see the AI price, or bid twice on the same request.

### Customer (outside login)

**Does:** follows every order on **Your deliveries**, and views its own quotations, orders and invoices. With a rate contract, it also orders cable, follows the truck on a map and signs for the delivery.

**Cannot:** see anyone else's records, or anything about suppliers and cost.

### Logistics partner

Has no login yet. "Outback Haul" and "Coastline Freight" are set up as suppliers with sample rates, and staff record the delivery details for them.

## 4. The whole flow at a glance

```mermaid
flowchart TD
    A[Customer gets in touch] --> B[Sales logs the enquiry in the CRM]
    B --> C{Enough in stock?}
    C -- Yes --> K[Sales sends the quotation]
    C -- No --> D[Purchasing asks suppliers for prices<br/>AI price locks]
    D --> E[Each supplier sends one bid]
    E --> F[Purchasing compares bids and picks one]
    F --> G{CEO approves?}
    G -- Sent back --> F
    G -- Approved --> K
    K --> L[Customer agrees: sales order]
    L -- Some to be bought --> M[Purchasing sends the purchase order]
    M --> N{Supplier accepts?}
    N -- Declines --> F
    N -- Accepts --> O[Drums arrive, are checked and go into stock]
    L -- All in stock --> P
    O --> P[Warehouse chooses drums and does 3 checks]
    P --> Q[Truck delivers, proof is attached]
    Q --> R[Accounts sends the invoice]
    R --> S[Customer pays, bank file is matched]
```

| # | Step | Who |
|---|---|---|
| 1 | Log the enquiry | Sales |
| 2 | Check stock | Sales |
| 3 | Ask suppliers for prices | Purchasing |
| 4 | Send bids | Suppliers |
| 5 | Compare bids | Purchasing |
| 6 | Pick a bid and ask for approval | Purchasing |
| 7 | Approve | CEO |
| 8 | Quote the customer and take the order | Sales |
| 9 | Send the purchase order and record the reply | Purchasing |
| 10 | Track the arrival date | Purchasing |
| 11 | Receive and check the drums | Warehouse |
| 12 | Choose the drums | Warehouse |
| 13 | Check and send | Warehouse |
| 14 | Record the proof of delivery | Warehouse |
| 15 | Invoice the customer | Accounts |
| 16 | Record supplier and freight bills | Accounts |
| 17 | Follow up late payment | Accounts, Sales, CEO |
| 18 | Match the payment | Accounts |

If everything is in stock, skip steps 3 to 7 and 9 to 11.

## 5. Step by step: a full order

The example: **SunPeak Energy Contractors** needs cable for the **Ridgeview Solar Farm**.

- 300 m of 4-core 16 mm² copper cable (`CU-4C-16`), which is in stock
- 3,000 m of 1-core 240 mm² copper cable (`CU-1C-240-XLPE`), which is not

### Step 1. A customer gets in touch (Sales)

The customer may fill in **Ask for a price** on the website, call or email. A website request arrives by itself: sales gets a notice under the bell, which opens the customer's own words. For a call or an email, sales types it in as below. No inbox is connected.

1. On Sales Home, open **Enquiries and deals**. This is the CRM.
2. Go to **Leads** and press **Create**.
3. Enter the person's name, email and organisation. For the example, the organisation is `SunPeak Energy Contractors`.
4. Save it, then use **Notes** or **Comment** to record what they asked for: cable, metres, site and date needed.
5. When the enquiry is real, press **Convert to Deal**.

A **lead** is someone who asked. A **deal** is a sale you are working on. If the organisation already exists as a customer, the deal uses that record, so the customer is not set up twice.

**New customer?** Create the customer record *before* the lead: search for "Customer", create one with the same name as the organisation, and set **Tax Category** to `Domestic GST Customer`. Without it, the quotation has no GST. Setting its payment terms to `30 days from invoice` gives the invoice its due date.

### Step 2. Check the stock (Sales)

1. On Sales Home, open **Drums in stock**.
2. Look at the cable, the metres left and whether the certificate says **Ready**.

- **Enough in stock:** go to step 8.
- **Not enough:** tell purchasing which cable, how many metres and when. Do this by phone or message: the demo has no button that passes the request across.

### Step 3. Ask suppliers for a price (Purchasing)

This is a **Request for Quotation**, or RFQ. One request goes to every supplier you choose.

1. On Purchasing Home, open **Requests for quotation** and add a new one.
2. Add the suppliers: `Supplier A`, `Supplier B` and `Supplier C`.
3. Add the cable `CU-1C-240-XLPE`, 3,000 metres, and the date needed.
4. **Save**, then **Submit**.

On Submit, the system works out the **AI price** and locks it. For this cable it is **A$40.35 per metre**. Nobody can change it after that: the system ignores any edit. Suppliers never see it.

<details>
<summary>How the AI price is worked out</summary>

```
metal per kg     = (copper US$ per tonne / 1000) / AUD-USD rate   = (10,000 / 1000) / 0.66 = 15.15
metal per metre  = metal per kg x kg of copper per metre          = 15.15 x 2.15           = 32.58
should-cost      = metal + processing + freight                   = 32.58 + 6.00 + 1.50    = 40.08
AI price         = 70% of should-cost + 30% of 60-day average     = 70% of 40.08 + 30% of 41.00 = 40.35
```

The copper price, exchange rate and freight are sample values typed into **Cable Price Settings**.
</details>

### Step 4. Suppliers send their bids (Supplier A, B and C)

Each supplier does this under its own login:

1. On **Your orders**, press the request under **We are asking for your price**.
2. Type the price per metre under **Rate**.
3. Press **Make Quotation**.

Sample bids: A `40.10`, B `41.50`, C `39.20`.

A bid locks as soon as it is sent. Each supplier can bid once and cannot see the others.

### Step 5. Compare the bids (Purchasing)

Open **Compare bids** and choose the request.

| Supplier | Bid per metre | Gap to AI price | What you see |
|---|---|---|---|
| Supplier C | A$39.20 | -2.9% | Cheapest |
| Supplier A | A$40.10 | -0.6% | |
| Supplier B | A$41.50 | +2.8% | Too high, plus a warning |

- A bid more than **2%** above the AI price is marked **Too high**.
- **Margin %** shows what is left if the cable sells at its list price. It does not count freight.
- Supplier B also shows a **warning**: it has the same bank account as a staff member. This is planted in the sample data to show the check working.

### Step 6. Pick one and ask for approval (Purchasing)

The example picks Supplier A, a proven supplier, even though C is cheaper.

1. Open Supplier A's bid and choose **Create > Purchase Order**.
2. Check the date in **Required By**, then **Save**.
3. Because it is not the cheapest, fill in **Why this supplier?**. For example: "Preferred supplier, proven on earlier projects".
4. Choose **Actions > Send for Approval**.

Without the reason, the system refuses to send it. While the CEO has the order, purchasing cannot change its supplier, prices or quantities.

### Step 7. Approve (CEO)

1. On CEO Home, press the order under **Needs your approval**.
2. Read the approval checks: whether it is the cheapest, how far it is above the cheapest, the written reason, and any supplier warning.
3. Choose **Actions > Approve**, or **Actions > Send Back** to return it to purchasing.

Every purchase order needs this approval, not only the ones that are not the cheapest. Purchasing cannot approve its own pick.

Approval does not send the order. It waits until the customer has agreed.

### Step 8. Quote the customer and take the order (Sales)

**Send the quotation**

1. Open the deal in the CRM and press **Create Quotation**.
2. Add the cables and metres: `CU-4C-16`, 300 at A$20.00, and `CU-1C-240-XLPE`, 3,000 at A$46.00. The list prices fill in by themselves.
3. **Save**, then **Submit**.

The total is **A$158,400.00 including GST**. The customer sees it in its portal under **Quotations**. Email is switched off in the demo.

**The customer wants changes?** On the quotation choose **Cancel**, then **Amend**. Change it, save and submit. The new version keeps the number and adds `-1`, `-2` and so on, so every revision stays on record.

**The customer says yes?**

1. On the quotation, choose **Create > Sales Order**.
2. Check the delivery date and the site address, then **Save** and **Submit**.

This **sales order** is the confirmed customer order. The warehouse and accounts work from it.

### Step 9. Send the purchase order (Purchasing)

1. Open the approved purchase order and choose **Actions > Send to Supplier**.
2. Under **Delivery terms**, choose who ships it, where it goes, and who pays customs and freight. Press **Update**.

**The supplier answers for itself (Supplier A).** It signs in and lands on **Your orders**. It sees the order, its own price and **Can you supply this?**, with **2 working days** to answer.

- **Accept the order:** purchasing gets a notice under the bell, and the order shows Accepted.
- **Decline:** it must say why. Purchasing and the CEO get a notice. See [section 6](#6-when-things-do-not-go-to-plan).

The answer is final. If a supplier replies by phone instead, purchasing can still set **Supplier reply** on the order.

### Step 10. Track the arrival date and collect certificates (Supplier A)

Nobody at Cable Australia has to chase. On **Your orders**, the supplier does two things:

1. **Once a week, it confirms the arrival date.** It presses **Yes, still on time**, or **No, the date changed** and gives the new date and the reason. A new date changes **Expected arrival** on the order, and purchasing and that warehouse get a notice under the bell.
2. **It sends the drum numbers and test certificates.** For the example, enter `DRM-2026-0201`, `DRM-2026-0202` and `DRM-2026-0203`, 1,000 m each, choose `sample-certificate.pdf` and press **Send drums and certificate**. One PDF or photo can cover several drums. It cannot list more metres than were ordered, and can remove a drum until it arrives.

Purchasing sees all of it on the purchase order, with who entered it. The order shows a warning if the supplier has not answered in time, or has not confirmed the date for over a week. Purchasing can still add a line under **Weekly arrival date checks**, for example when the freight forwarder reports a delay.

The customer is told about a new date on **Your deliveries**, without the supplier's name or reason. If the new date is too late for the promised delivery, sales gets a notice to agree another one. No email reminds the supplier: it sees what is due when it signs in.

### Step 11. The drums arrive (Warehouse, Brisbane)

1. On Warehouse Home, open **Orders arriving**, choose the order and press **Receive this order**.
2. Press **Receive drums**.
3. The drums the supplier listed are already filled in. Check them against the truck, and add any that are missing.
4. Check each drum: not damaged, label matches, metres match. If they are all fine, tick that every drum passed.
5. The supplier's certificates are already with the drums. Attach a **test certificate** only for a drum that has none.
6. Press **Put into stock**.

Passed drums go into stock. A drum that fails any check goes to the rejected area, is marked **On hold** and cannot be sold. This screen also works on a phone.

### Step 12. Choose the drums (Warehouse)

1. Open **Orders to send out**, choose the order and press **Make delivery**.
2. Press **Suggest drums**.

The system picks the **smallest drum that fits**, so part-used drums go first. For the 300 m line it picks `DRM-2026-0102`, which holds 320 m. The cut uses 301.5 m, because 0.5% is allowed for trimming. That leaves 18.5 m.

A drum with less than 50 m left becomes an **Offcut**, so it can be sold off.

### Step 13. Check and send (Warehouse)

Three boxes must be ticked on the delivery:

1. Site is ready to unload (crane or unloading area confirmed)
2. Driver's site induction is done
3. Document pack is complete

Then **Save** and **Submit**. The system refuses if a box is not ticked, a drum has no test certificate, or a drum is on hold.

### Step 14. Record the proof of delivery (Warehouse)

After the truck has delivered, open the delivery again. Fill in who received it, when the truck arrived and when it was signed, then attach the signed proof. It saves by itself.

### Step 15. Invoice the customer (Accounts)

1. Open **Deliveries to invoice** and choose the delivery.
2. Press **Make invoice**, check it, then **Save** and **Submit**.

Without a proof of delivery, the invoice cannot be submitted. The customer sees the invoice in its portal. Payment is due 30 days after the invoice date.

### Step 16. Record what you owe (Accounts)

- **The supplier's bill:** open **Arrivals to bill**, choose the arrival, then **Create > Purchase Invoice**. A bill for goods that were never received is refused.
- **Freight bills:** open **Supplier and freight bills** and add one for the freight company.
- **Freight as part of the cable's cost:** use a **Landed Cost Voucher** against the arrival.
- **Other costs**, such as travel or a laptop: open **Other expenses**.

### Step 17. Follow up late payment

Open **Overdue invoices**. SunPeak has one that was three weeks overdue when the sample data was loaded.

| How late | Who the reminder is for |
|---|---|
| 1 week | Customer and sales |
| 2 weeks | Customer, sales and accounts |
| 3 weeks | Customer, sales, accounts and the CEO |

The reminders are written and set up, but email is switched off, so none are sent.

### Step 18. Match the payment (Accounts)

1. Get the bank file. In the demo this is a sample file, made with the command in [DEMO.md](DEMO.md).
2. Open **Match bank payments** and choose **Upload Bank Statement**. Save, attach the file and press **Start Import**.
3. Go back to **Match bank payments** and press **Match to invoices**.
4. Check the list and confirm.

It matches only when the invoice number **and** the exact amount both agree. Anything else is left for a person.

The invoice then shows **Paid** to accounts, sales and the customer.

## 6. When things do not go to plan

| What happened | What to do |
|---|---|
| **The CEO sends the order back** | It returns to Draft. Purchasing changes it, or picks another bid, and sends it again |
| **The supplier declines** | The supplier declines on its own page and says why. Purchasing and the CEO get a notice. The CEO opens the order and chooses **Actions > Cancel Order**. Purchasing opens the next best bid, creates a new purchase order and sends it for approval |
| **"Reason needed"** | The bid is not the cheapest. Fill in **Why this supplier?** |
| **A supplier made a mistake in its bid** | Bids are locked. Send a new request for quotation |
| **The quotation has no GST** | The customer has no tax category. Set it to `Domestic GST Customer`, then make the quotation again |
| **"Cannot dispatch yet"** | The message lists what is missing: a tick, a drum or a certificate |
| **A drum shows Blocked** | It has no test certificate. Open the drum and attach one. `DRM-2026-0103` is left like this on purpose |
| **A drum is damaged on arrival** | Leave its check unticked in **Receive drums**. It goes to the rejected area, on hold |
| **"Not enough ... ready" when suggesting drums** | There is not enough certified cable in that warehouse. Drums without a certificate do not count |
| **"Delivery ... has no proof of delivery yet"** | The warehouse has not attached the signed proof |
| **"Nothing to match"** | The invoice number or the amount in the bank file differs. Check for a part payment or a typing error |

## 7. The rules the system enforces

These hold no matter who is signed in from the list above:

1. The AI price locks when the request is sent.
2. A supplier can bid once per request, and the bid then locks.
3. No purchase order is sent without the CEO's approval.
4. A pick that is not the cheapest needs a written reason.
5. Purchasing cannot change an order that is with the CEO or approved.
6. Sales never sees supplier names, bids or cost.
7. A drum that fails inspection cannot go into stock for sale.
8. No dispatch without all three checks, and a certificate for every drum.
9. No customer invoice without a delivery and its signed proof.
10. No supplier bill for goods without a receipt.
11. No quotation from cable advice until a cable expert approves it.
12. A customer never sees a supplier's name, reason or price in an update.
13. A supplier sees and answers only its own orders, and cannot send a drum without a test certificate.

Key documents also keep a history of who changed what, and when.

The limits below are **proposed defaults** and still need Cable Australia's agreement: 2% price gap, 50 m offcut, 0.5% trim, 2 working days for a supplier to reply.

## 8. What sample data is inside

| Kind | What is there |
|---|---|
| Company | Cable Australia (Demo), Australian dollars, GST 10% |
| Warehouses | Brisbane and Melbourne, each with a rejected area |
| Cables for the example order | `CU-4C-16` (sells at A$20.00/m) and `CU-1C-240-XLPE` (sells at A$46.00/m) |
| Other cables | DC solar, battery storage, 240 mm² aluminium, 22 kV medium voltage and fire-rated |
| Drums for the example order | In Brisbane: `DRM-2026-0101` 1,000 m, `DRM-2026-0102` 320 m, `DRM-2026-0103` 45 m (offcut, no certificate). All are `CU-4C-16` |
| Other drums | `DRM-2026-0104` to `0108` in Brisbane, and `0109` to `0113` in Melbourne |
| Customer in the example order | SunPeak Energy Contractors, with the Ridgeview Solar Farm site |
| Other customers | Wattlebrook Electrical, Redgum Flat Energy, Coralstone Energy Storage, Ironbark Ridge Data Centres and Banksia Plains Solar |
| Project to advise on | Banksia Plains Solar Farm, 5 MW, in a note on the Banksia Plains Solar deal |
| Work in progress | 5 deals at different stages, 3 new enquiries and 3 quotations, all for the other customers |
| Suppliers | Supplier A (preferred), Supplier B (planted warning), Supplier C (new) |
| Freight | Outback Haul at A$3.20 per km, Coastline Freight at A$1,850 per city, Sample Sea Freight |
| Staff record | "Alex Sample", who shares a bank account with Supplier B |
| Unpaid invoices | 4, including SunPeak's overdue one for A$5,500.00 |

The other customers' work is there so the screens look like a business in use. The SunPeak order is not there at the start. You create it by following section 5, or a script can play it for you. See [DEMO.md](DEMO.md).

## 9. What is not in the demo yet

- **Sealed bids.** Bids lock and suppliers cannot see each other's, but purchasing and the CEO can open them as they arrive.
- **Logistics self-service.** Logistics partners have no login. Staff enter their updates.
- **Alerts** before container storage charges begin.
- **Email.** Nothing is sent, including quotations, invoices and reminders.
- **A connected inbox.** Enquiries by email are typed in. The website form works.
- **An automatic handover** from sales to purchasing when stock is short.
- **Freight bill checks** against the agreed rate, standby time and truck type.
- **Consignment note.** Rate contract orders get a delivery docket, packing list and test certificates in one download. Other orders do not yet.
- **Real truck tracking.** The truck on the map is simulated. Real tracking needs the driver's phone or the trucking company's data.
- **Empty drum returns.**
- **Live copper prices and exchange rates**, a real bank connection, and an AI assistant that answers questions inside the system. Reading any cable list or advising on any project with live AI is built, but switched off in the demo: it uses prepared answers for two sample files and one sample project.

## 10. Common questions

**Can sales quote before the CEO approves the purchase?**
The system does not stop it. The agreed way of working is to wait, so the cost is known first.

**Who sees the supplier's price?**
Purchasing and the CEO see bids. Accounts sees supplier bills. The warehouse can open the purchase orders it receives. Sales and customers see none of it.

**Does the CEO approve every purchase?**
Yes, every purchase order.

**Can we order several cables at once?**
Yes. Add more lines to the request, quotation or order.

**Can we add our own cables and suppliers?**
Purchasing can add cables. For an AI price, an administrator must also fill in the cable's metal, weight per metre and processing cost. New suppliers need an administrator, who also gives them a login.

**Why is the wording sometimes different from this guide?**
A few standard ERPNext words remain. "Batch" and "Drum" mean the same thing.

**Can I break anything?**
No real business data is connected. An administrator can clear the orders and start again. That removes every order people have made, not only yours, and puts the sample data back.

## 11. Words used

| Word | Meaning |
|---|---|
| Lead | Someone who has made an enquiry |
| Deal | A possible sale you are working on |
| RFQ | Request for Quotation: asking suppliers for their price |
| Supplier Quotation | A supplier's bid |
| Quotation | Your price to the customer |
| Sales Order | The customer's confirmed order |
| Purchase Order | Your order to the supplier |
| Purchase Receipt | The record of goods arriving |
| Delivery Note | The record of goods leaving |
| Sales Invoice | Your bill to the customer |
| Purchase Invoice | A supplier's bill to you |
| Should-cost | What the cable should cost, from metal, processing and freight |
| Landed cost | The cable's full cost once freight and duty are added |
| MTC | Manufacturer test certificate |
| Offcut | A short length left on a drum, under 50 m |

## 12. The order that runs itself: rate contracts

A **rate contract** is an agreed price list for a customer that buys often. The customer orders from it directly, without calling anyone.

**What happens**

| # | Step | Who |
|---|---|---|
| 1 | Opens **Order cable**, enters the metres and presses **Order now** | Customer |
| 2 | Contract price, stock and order limit are checked, and the sales order is made | System |
| 3 | The smallest drums that fit are chosen and held | System |
| 4 | Delivery docket, packing list and test certificates are put in one PDF, and the warehouse is notified | System |
| 5 | Confirms the site and the driver, saves, then presses **Submit** as the truck leaves | Warehouse |
| 6 | The truck moves on the map, with the time and distance left | Simulated |
| 7 | Signs on the phone when the truck arrives | Customer |
| 8 | The signed proof is filed and the invoice is made | System |

The customer sees every step on **Track order**. Staff can open the same page with **Track order** on the sales order. It shows them how many steps the system did.

**The price follows copper.** Each contract remembers the metal price on the day it was agreed:

```
price today = agreed price + (metal price per kg today - metal price per kg when agreed) x kg of metal per metre
```

For example, fire-rated cable was agreed at A$28.00 when copper was US$9,800 a tonne. At today's sample price of US$10,000 it is A$28.27. If copper falls, the price falls too. Untick **Price follows the metal price** for a fixed price.

**What still needs a person**

- An order above the contract's limit (A$50,000 before GST in the sample) waits for sales to check and submit it.
- The warehouse always confirms the site and the driver.
- If the system cannot finish a step, it tells staff to do it by hand.

**Setting one up.** Sales opens **Rate contracts**, adds one with the customer, dates, site, warehouse, cables, agreed prices and yearly metres, and saves it. The CEO submits it. The customer needs a login.

**In the sample data.** SunPeak has a contract for DC solar, fire-rated, battery storage and 4-core 16 mm² cable. Records the system makes show "Automatic orders" as their author. Nobody can sign in as that account.

**Filling the order from a file.** In this demo it works with two sample files, `sample-cable-list.pdf` and `sample-site-note.jpg`. Their readings were prepared in advance and no AI is called, so it costs nothing. The page says so. Any other file is refused with a message.

The real version is built but has not been tried with a live AI service. It turns on when an administrator adds an AI key. On **Order cable**, the customer can add a PDF or a photo of a cable list, up to 10 MB and 20 pages. Claude, Anthropic's AI, then reads it, works out lengths such as "2 drums x 1,000 m", and fills in the metres. Each line shows one of these:

- **Filled in**: matched to a contract cable.
- **Please check**: the reading was not certain, for example because the handwriting is unclear.
- **Only ... ready**, or **None ready today**: more than is in stock.
- **Enter the metres**: the file gave no clear length.
- **Not on your contract**: ask sales for a price.

The reading is only a suggestion. The customer checks the lines and presses **Order now**, and the system then checks the contract, price, stock and limit as usual. With a key, the file goes to Anthropic to be read. This system keeps no copy either way. Each customer connection can read 20 files an hour.

Reading files is the only step here designed to use AI. The rest is fixed rules. The map background needs an internet connection; without it, the route still shows on a plain background.

## 13. Advice for a customer's project

Many customers do not send a list of cables. They say what they are building, and ask what they need. This turns that into a checked list and a quotation.

| # | Who | What to do | What happens |
|---|---|---|---|
| 1 | Sales | On Sales Home, open **Enquiries and deals**, then **Deals**, then Banksia Plains Solar. The **Notes** tab holds what the customer said. Press **Suggest cables** | A cable advice opens in a new tab with the customer's words already in it |
| 2 | Sales | Press **Suggest cables** | Five cables, each with the reason, the metres, the stock in Brisbane or Melbourne, and any question for the customer |
| 3 | Sales | Fill in the two missing lengths, for example 400 and 300. Press **Send to expert** | It is refused while any length is missing |
| 4 | Cable expert | Open **Cable advice to approve**. Check each line, change what is wrong, press **Approve**, then **Yes** | The advice locks, with the expert's name and the time |
| 5 | Sales | Open the advice again and press **Make quotation**, then **Save** | A draft quotation with the approved cables at the normal selling prices |

With 400 m and 300 m, the quotation comes to $127,350.00 before GST. Those two lengths are only examples.

**A person always decides.** The wrong cable is a safety risk, so the system only suggests. Sales cannot approve, and there is no quotation from the advice before the expert does. The expert still has to confirm the current rating, voltage drop, fault level and how each cable is laid. The system does not calculate these.

**In this demo the advice was prepared in advance** for this one project, and no AI is called, so it is free. The screen says so. For any other project, open **Change the lines** and add the cables by hand. The expert's approval works the same way.

The real version is built but has not been tried with a live AI service. It turns on when an administrator adds an AI key. The project description and the names of our cables then go to Claude, Anthropic's AI. The customer's name, prices, costs and stock are not added, but anything written in the description is sent.

To write your own: put what the customer wants in a note on the deal and press **Suggest cables**, or open **Cable advice** on Sales Home and add one.

## 14. Keeping the customer updated

The customer opens **Your deliveries**, on a phone or a computer. Every order shows where it is now, the delivery date, each cable, and the updates sent so far.

**The system writes an update when:**

| What happens | What the customer is told |
|---|---|
| Sales submits the order | What is in stock, what is being arranged, and the delivery date |
| The supplier accepts | The cable is on order, and when it is due at our warehouse |
| The supplier confirms the date | It is still on time |
| The arrival date moves | The new date, the old date, and whether the delivery date still holds |
| Drums pass inspection | The cable is in our warehouse |
| The truck leaves | Who is bringing it, and the drum numbers |
| The proof of delivery goes on | It was delivered, and who signed |
| A week passes with no news | A weekly update on where everything stands |

**When a date is too late.** The customer is told that a new delivery date will be agreed. Sales gets a notice under the bell, opens the order, presses **Customer updates**, chooses the new date and presses **Send update**. Sales can also write a message of its own there, and see everything already sent.

**Who gets which cable.** If several customers wait for the same cable, stock and then arriving drums go to the oldest order first. A customer is told only about cable meant for that order.

**What it does not do yet.** The same update is prepared as an email, but email is switched off in the demo, so nothing is sent. The page is where customers see it. The position of the truck is not known: on rate contract orders the map is simulated.

## 15. Every way in, one system

A customer can start anywhere. The CRM and ERP are the common ground: one customer record, one stock figure, one history.

| How the customer comes in | What they or we do | Where it lands |
|---|---|---|
| Asks on the website, new to us | **Ask for a price** at `/ask-for-a-price`. No sign-in needed | A new lead, with their own words in **Notes** |
| Asks on the website, already a customer | The same page, signed in. It does not ask who they are | A new deal on their record, next step "Send a quotation" |
| Orders online | **Order cable**, with a rate contract | A sales order, and a won deal in the CRM |
| Calls or emails to order | Sales creates the sales order and sets **How it came in** | The same: a sales order, and a won deal |
| Calls or emails to ask a price | Sales creates the lead, as in [step 1](#step-1-a-customer-gets-in-touch-sales) | A lead, then a deal |
| Describes a project | Sales presses **Suggest cables** on the deal | [Cable advice](#13-advice-for-a-customers-project), then a quotation |

From there every order is the same: the customer sees its quotation, its order and its [updates](#14-keeping-the-customer-updated) in one place.

**Who gets the request.** The salesperson who last looked after that company, or else the one with the fewest open enquiries. In the CRM, each salesperson sees only their own leads and deals.

**From order to CRM.** On a sales order, press **Open in CRM** to see the deal. If an order without a quotation is cancelled, its deal is marked lost.

**Sensible limits.**

- The same person asking again adds a note to their open lead instead of making a second one.
- If a visitor uses the email address of an existing customer, sales is told to check that it is them. The request is not put on that customer's record.
- One internet connection can send 20 requests an hour.

**What it does not do yet.** Our reply is not emailed. A customer with a login finds the quotation under **Quotations**. For a new company, sales has to send it another way.
