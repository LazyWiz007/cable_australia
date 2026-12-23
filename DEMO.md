# Showing the demo

One order, from enquiry to payment, clicked through as each person. Aim for about 20 minutes.

## Before people arrive

1. Start the site: `~/cable-australia/start.sh`, then open http://development.localhost:8000 in Chrome.
2. Clear the last run: `~/cable-australia/bench.sh bench --site development.localhost execute cable_australia.demo.order.reset`
3. Have `~/cable-australia/demo-files` ready. It holds a sample test certificate and a sample proof of delivery (copies are in `cable_australia/demo/samples`).
4. Logins and the shared password are in the [README](README.md#demo-logins). Use a separate Chrome profile or window for each person, so you do not have to sign out each time.

Short of time? Play the first steps by script and carry on by hand. This one stops just before the drums arrive:

`~/cable-australia/bench.sh bench --site development.localhost execute cable_australia.demo.order.run --kwargs '{"upto": 11}'`

## Open with this: the order that runs itself (about 3 minutes)

Put the customer on a phone or a narrow window, the warehouse in a second window and Neeraj in a third.

| # | Sign in as | Click | Point out |
|---|---|---|---|
| 1 | Customer | **Order cable**. DC solar 2,000 m, fire-rated 200 m, **Order now** | Its own cables at its own prices, which follow copper. $11,814.00 before GST |
| 2 | Customer | Watch **Track order** | In a few seconds the drums are chosen and the papers are made. Nobody typed anything |
| 3 | Warehouse, Brisbane | **Deliveries**, open the draft. Tick the site and the driver, Save, Submit | People do only what needs eyes: is the site safe, is the driver ready |
| 4 | Neeraj | **Sales orders**, open it, **Track order** | The truck moves, and the blue bar counts what the system did |
| 5 | Customer | After 90 seconds, **Sign for delivery** | The invoice appears by itself |

**The AI example.** For step 1, use **Choose a file** instead of typing, and pick `sample-cable-list.pdf` from `~/cable-australia/demo-files`. It fills in the same 2,000 m and 200 m, leaves out the cable ties, and says that the data cable is not on the contract. `sample-site-note.jpg` is a handwritten note with one unclear length. Both readings were prepared in advance, so this is free and needs no AI key. Only these two files work.

Say that the truck is simulated, that the file reading is a prepared example of what AI will do, and that the rest is automation, not AI. An order above $50,000 waits for sales, which is worth showing: battery storage cable, 1,500 m.

This order and the one below use different drums, so you can show both without a reset.

## Then this: a project, not a cable list (about 2 minutes)

| # | Sign in as | Click | Point out |
|---|---|---|---|
| 1 | Sales | **Enquiries and deals**, **Deals**, Banksia Plains Solar, **Notes** | The customer describes a solar farm. No cable is named |
| 2 | Sales | **Suggest cables**, then **Suggest cables** again on the page that opens | Five cables, why each one fits, live stock in both warehouses, and what to ask the customer |
| 3 | Sales | Type 400 and 300 in the two orange boxes, **Send to expert** | Nothing goes on with a length missing |
| 4 | Cable expert | **Cable advice to approve**, open it, **Approve**, **Yes** | A person decides. Sales cannot do this |
| 5 | Sales | Reload the advice, **Make quotation**, **Save** | $127,350.00 before GST, with nothing typed twice |

Say that this advice was prepared in advance for this one project, and that with live AI it would work for any. It does not calculate current rating or voltage drop: the expert does.

## Every way in (2 minutes, optional)

Show this first if the question is "what about customers who do it differently?"

| Sign in as | Do | Point out |
|---|---|---|
| Nobody: a private window | Open `/ask-for-a-price`, fill it in, send | No account needed |
| Sales | The bell, then the new notice | It opens the CRM with the customer's own words. Nobody typed it in |
| Customer | **Order cable**, order any cable | An online order |
| Sales | **Sales orders**, open it, **Open in CRM** | The same customer, the same history. A phone order lands in the same place: set **How it came in** |

## The order

| # | Sign in as | Click | Point out |
|---|---|---|---|
| 1 | Sales | **Enquiries and deals**, create a lead for SunPeak Energy Contractors, then **Convert to Deal** | The customer is recognised, not set up twice |
| 2 | Sales | **Drums in stock** | The 16 mm² cable is in stock. The 240 mm² is not |
| 3 | Purchasing | **Requests for quotation**, new: Suppliers A, B and C, `CU-1C-240-XLPE`, 3,000 metres. Save, Submit | One request goes to all three. The AI price locks at $40.35 |
| 4 | Supplier A, B, C | Open the request in the portal and bid 40.10, 41.50 and 39.20 | A supplier sees neither the AI price nor the other bids, and can bid only once |
| 5 | Purchasing | **Compare bids** | Supplier B is 2.8% over the AI price and shows red. C is the cheapest |
| 6 | Purchasing | Open Supplier A's bid, **Create > Purchase Order**, Save. Fill in **Why this supplier?**, then **Actions > Send for Approval** | A is not the cheapest, so it cannot go to Neeraj without a reason |
| 7 | Neeraj | **CEO Home**. Read the summary, press the order under **Needs your approval**, then **Actions > Approve** | One page says what to decide, what is late and the margin: 9.6% on this purchase. Purchasing cannot approve its own pick |
| 8 | Sales | On the deal, create the quotation: `CU-4C-16` 300 m and `CU-1C-240-XLPE` 3,000 m. Save, Submit, then **Create > Sales Order**, Save, Submit | $158,400.00 with GST. Sales never sees the supplier or the cost |
| 9 | Purchasing | On the purchase order: **Actions > Send to Supplier**. Fill in Delivery terms, Update | Purchasing's work ends here. The supplier does the rest |
| 9a | Supplier A | **Your orders**, on a phone. **Accept the order**, then **Yes, still on time** | It answers for itself, and is asked again every week. Nobody chases it |
| 9b | Supplier A | Under **Drums and test certificates**: DRM-2026-0201, 0202 and 0203 at 1,000 m each, choose `sample-certificate.pdf`, **Send drums and certificate** | Certificates arrive before the truck does |
| 9c | Purchasing | Reload the purchase order | Accepted, the date and the certificates are all there, and it says who entered them |
| 9d | Customer | **Your deliveries**, on a phone | The order, the date and every update are already there. Nobody in the office wrote them, and the supplier is never named |
| 10 | Warehouse, Brisbane | **Orders arriving**, open it, **Receive this order**, then **Receive drums**. Tick that all passed, **Put into stock** | The three drums and their certificates are already filled in. Try it on a phone |
| 11 | Warehouse, Brisbane | **Orders to send out**, open it, **Make delivery**, then **Suggest drums** | It picks DRM-2026-0102, the smallest drum that fits, and leaves an 18.5 m offcut |
| 12 | Warehouse, Brisbane | Press **Submit** before ticking the three checks. Then tick them, Save, Submit | The truck cannot leave until all three are ticked |
| 13 | Warehouse, Brisbane | On the delivery, fill in who received it and attach `sample-proof.pdf` | It saves by itself |
| 14 | Accounts | **Deliveries to invoice**, open it, **Make invoice**, Save, Submit | No proof of delivery, no invoice |
| 15 | Accounts | **Arrivals to bill**, open it, **Create > Purchase Invoice**, Save, Submit | A supplier bill needs a receipt |
| 16 | Accounts | Make the bank file (below). **Match bank payments**, **Upload Bank Statement**, Save, attach the file, **Start Import** | |
| 17 | Accounts | **Match bank payments** again, then **Match to invoices**, Yes | It matches only when the invoice number and the exact amount both agree |
| 18 | Sales, then Customer | Sales: the deal is Won and the invoice is Paid. Customer: **Invoices** | Everyone sees the same answer |

The bank file has to carry the new invoice's number, so make it after step 14:

`~/cable-australia/bench.sh bench --site development.localhost execute cable_australia.demo.order.bank_file > ~/cable-australia/demo-files/bank.csv`

Also worth showing: the overdue sample invoice (**Overdue invoices**), and the warning on Supplier B, who shares a bank account with a staff member.

## Things that can trip you up

- In a table, click an empty part of the page to close a list. The Escape key deletes a new row.
- After **Start Import**, the page can still say "Not Started". The lines are in: go to **Match bank payments**.
- If a page looks out of date, reload it.
- Ignore the "new Banking module" link on the bank page.

## Say this plainly

These are not in the demo yet:

- Bids lock when sent, but are not sealed: purchasing and Neeraj can open them as they arrive.
- A website request reaches sales, but our reply is not emailed. No email inbox is connected.
- Logistics partners have no login. Our staff enter their proof of delivery.
- Customer updates appear on the customer's page. They are also prepared as emails, but email is off. Suppliers get no reminder email.
- Rate contract orders get a delivery docket and packing list. The consignment note, and papers for other orders, are not produced.
- The truck on the map is simulated.
- Reminder emails are written but not sent. Email is switched off.
- Neeraj's summary is written by fixed rules from live records, not by AI. Its 8% margin target is our suggestion, and delivery to site is not in the margin.
- All prices, companies and rates are made up.
