# P2P Ops Agent: detailed demo script and presenter's guide

**Link:** https://p2p-ops-agent.vercel.app/?key=<demo-passcode>
**Length:** about 15 minutes for the full story; shorter and longer versions are at the end.
**Short version of this script:** [DEMO_SCRIPT.md](DEMO_SCRIPT.md). Use this guide to prepare, and the short one on the day.

---

## Contents

1. [The story in one paragraph](#1-the-story-in-one-paragraph)
2. [What is real and what is replayed](#2-what-is-real-and-what-is-replayed)
3. [Preparation](#3-preparation)
4. [The screen, piece by piece](#4-the-screen-piece-by-piece)
5. [The walkthrough, scene by scene](#5-the-walkthrough-scene-by-scene)
6. [Glossary: every term on the screen](#6-glossary-every-term-on-the-screen)
7. [Questions you may get, with answers](#7-questions-you-may-get-with-answers)
8. [Shorter and longer versions](#8-shorter-and-longer-versions)
9. [If something goes wrong](#9-if-something-goes-wrong)

---

## 1. The story in one paragraph

Acme Group is moving its company codes onto Coupa (invoicing) and SAP Ariba. **Wave 1** (IN10, IN20, SG10) has been configured by the agents in Coupa DEV and QA, and in Ariba DEV. Testers have started UAT and one case failed: an invoice with tax code GST5 showed 18% tax instead of 5%. Nobody knows why, because QA passed all its checks. In the demo, the **drift watch** finds that someone changed GST5 by hand in QA after it passed. The **Copilot** links that change to the failed UAT case and proposes the fix. **You approve it**, and the agent re-applies only that one object, re-tests QA and sends the UAT case back to the tester. Then the client sends the **Wave 2** spreadsheet: the agent reads it, fills in what it can, refuses to invent what it can't, and lists the questions for the client by owner. The **steering pack** summarises it all on one page.

**The message:** the agents do the repetitive configuration, testing, checking and paperwork. People make the decisions, and every system change waits for a human approval.

| # | Scene | Minutes | Screen |
|---|---|---|---|
| 1 | Opening: the problem | 1 | Overview |
| 2 | Where we stand | 2 | Overview |
| 3 | Inside a roll-out | 2 | Roll-outs |
| 4 | Drift watch catches a manual change | 1.5 | Overview / Roll-outs |
| 5 | Diagnose and fix, with approval | 2.5 | Copilot |
| 6 | Client spreadsheet to answers | 2.5 | Client intake |
| 7 | Consistency across company codes | 1 | Consistency |
| 8 | Steering pack | 1 | Steering pack |
| 9 | Ask it anything (optional) | 1 | Copilot |
| 10 | Close | 1 | Agents |

---

## 2. What is real and what is replayed

Be clear about this once, at the start. It builds trust, and people will ask anyway.

**Say:**
> "The company codes are illustrative: Acme India, Singapore, Malaysia. Everything you see was produced by the framework running against Coupa and Ariba test systems, and this page shows a snapshot of that work. The AI parts are live: the Copilot answers, and reading the client's spreadsheet, happen in real time with Claude while you watch."

| Part | Live or replayed |
|---|---|
| Dashboard figures, checklists, test results, UAT results | **Snapshot** of a real run of the framework (exported from its run folders) |
| Copilot answers, including Hindi and the fix proposal | **Live** (Claude) |
| Reading the client workbook | **Live** (Claude reads the real Excel file) |
| Executive summary in the steering pack | **Live** (Claude) |
| Consistency findings | **Live**, computed by rules in the page, no AI |
| Check drift, Re-test, Approve & run, ticking manual steps | **Replayed** in the browser: they show exactly what the framework does, but nothing is sent to a real Coupa or Ariba tenant |

If someone asks "is this connected to our Coupa?": *"Not this hosted page. The framework connects through each platform's API (Coupa) or import/export files (Ariba CIG, Process Director), with credentials kept on our side. The full version runs on a laptop against test systems; that is `START-SHOWCASE.cmd`."*

---

## 3. Preparation

### The day before
- Open the link with the key on **the laptop you will present from**, in Edge or Chrome. The key is remembered in that browser, so later you can use the plain link `https://p2p-ops-agent.vercel.app`.
- Click through the whole story once (section 5), so you have seen every answer.
- Take a screenshot of each scene as a backup (section 9).
- Decide light or dark. The moon button at the top right switches theme; dark matches the PTP Ops Agent look, and light reads better on some projectors.

### Ten minutes before
1. Open the link. Press **Reset demo** (bottom of the left sidebar) and confirm. Drift watch shows green "No drift", and the hero steps are unticked.
2. Open the Copilot (green **Copilot** button) and ask a warm-up question: "How ready are we for go-live?". Then press **New chat** to clear it.
3. Browser zoom at 100%. On a screen wider than about 1,180 px the Copilot sits as a panel on the right; on a smaller screen it slides over the page, so close it (✕) when you want the full dashboard.
4. Close other tabs and notifications. Keep a phone hotspot ready.

### Timing to expect
- Copilot answers: **5–15 seconds**.
- Reading the client workbook: **20–40 seconds**.
- Check drift and Approve & run: a few seconds of animated steps.

Fill the waits by saying what the agent is doing (the lines are in each scene below).

---

## 4. The screen, piece by piece

Know these before the meeting so you can point without hunting.

### Left sidebar
- **P2P Ops Agent / Go-Live Cockpit:** the product name and the green ring logo (same branding as the PTP Ops Agent).
- **Overview:** the one-page picture.
- **Roll-outs:** one card per roll-out with all the detail. A **red badge** appears when an environment has failed.
- **Client intake:** turn a client spreadsheet into validated answers.
- **Consistency:** every company code side by side, with conflicts flagged. A badge shows the number of warnings and errors.
- **Steering pack:** the printable status page.
- **Agents:** what the framework does overall.
- **Footer:** system health ("All systems nominal", which turns red as "Drift alert: coupa-qa"), the date of the demo data, and **Reset demo**.

On a phone, the sidebar collapses to icons.

### Top bar
- Page title and subtitle.
- **Drift watch pill:** green "🛡 No drift · <time of last check>", or red "⚠ Drift in coupa-qa".
- **Check drift:** runs the drift watch now.
- **Moon button:** light / dark theme.
- **Copilot:** opens and closes the Copilot panel.

### Copilot panel (right)
- **New chat** clears the conversation.
- **Suggested questions** (chips) appear on a fresh chat; one click asks.
- **🎤** asks by voice (Edge or Chrome; allow the microphone).
- **Language: English / हिन्दी** sets the voice language; with हिन्दी selected, answers come back in Hindi.
- **Read answers aloud** speaks each answer.
- **Approval cards** appear in the chat when the Copilot proposes a change: **Approve & run** or **Reject**.

---

## 5. The walkthrough, scene by scene

Each scene has: **Screen**, **Click**, **What appears**, **Say**, and **Point out**. Lines in quotes are suggestions; put them in your own words.

### Scene 1: Opening, the problem (1 minute)

**Screen:** Overview.

**Say:**
> "Every time a new S/4HANA company code goes live, the same setup is done again by hand in Coupa and Ariba: chart of accounts, tax codes, approval chains and rules, content groups, CIG mappings. Then it is tested in DEV, promoted to QA and tested again. Then UAT scripts are written, testers run them in Excel, manual steps are chased, and somebody builds a status pack every week. It is slow, it is repetitive, and small mistakes, like a wrong tax rate, are only found in UAT or after go-live."
>
> "This framework gives that work to agents. A consultant writes the standard setup once, as a template. For each company code we only answer a few questions. The agents do the configuration, the testing, the checking and the paperwork. A person approves every change to a system."

### Scene 2: Where we stand (2 minutes)

**Screen:** Overview. Go top to bottom.

**Hero card** (top):
- Eyebrow: *Acme Group · S/4HANA Wave 1 → Wave 2*.
- Headline: **"Go-live at risk — a blocker needs a fix"**. It is computed from the data: there is an unexplained UAT failure.
- The **four numbered steps** are the story you are about to tell. The next one is highlighted, and steps tick as you go. You can click them to drive the demo.
- Ring on the right: **43% ready**, the average of the two roll-outs.

**Say:** "Readiness is one number per roll-out: configuration counts 50%, UAT passed 35%, manual steps done 15%."

**KPI cards:**

| Card | Shows | Meaning |
|---|---|---|
| ⏱ Consultant-hours saved | **35.8** (4.5 person-days) | The work the agents did, converted to the time a consultant would have spent |
| ₹ Value delivered | **₹89,583** | Those hours × ₹2,500/hour |
| 🏢 Company codes | **5** (57 objects) | 3 Coupa + 2 Ariba company codes; 57 configuration objects created |
| 🧪 UAT executed | **6/24** (5 pass, **1 fail**), 145 checks run | Results the testers typed into the UAT sheet |

**If asked how hours are calculated:** 20 minutes per object configured, 2 minutes per automated check, 30 minutes per UAT script written, 3 minutes per answer read from a document, 90 minutes per defect fixed. *57 × 20 + 145 × 2 + 24 × 30 = 2,150 minutes = 35.8 hours.* The rates are a config file the project can change.

**Tests by environment** (left chart): one bar per environment, green = passed, red = failed, amber = pending.
- **coupa-dev:** Passed, 66 checks.
- **coupa-qa:** Passed, 66 checks.
- **ariba-dev:** **Pending**: 13 passed, 17 waiting.

**Say:** "Ariba is pending, not failed. For Ariba the agent writes the CIG import files; someone loads them into the realm, and then the agent re-reads and finishes the tests. That is normal Ariba practice."

**Go-live readiness** (right chart): one small ring per roll-out with Config / UAT / Manual bars.
- **Coupa (IN10 · IN20 · SG10): 60%**. Config 100%, UAT 29%, Manual 0%.
- **Ariba (IN10 · SG10): 25%**. Config 50% (pending counts half), UAT 0%, Manual 0%.

**Needs attention** (bottom left): every blocker, with an **Ask** or **🩹 Fix** button that sends it straight to the Copilot. Right now:
- **BLOCKER:** UAT IN10-UAT-03.2 failed: *Tax code GST5 calculates 5% (Invoice with GST5 showed 18% tax instead of 5%)*.
- **Pending:** ariba-dev is pending: load the import files…

**Activity** (bottom right): the feed of what agents and people did: environments configured, UAT results recorded by Asha, Ravi, Meena and Wei, the last drift check. New events appear at the top as you demo.

**Say (the hook):**
> "Here is the interesting one. QA passed all 66 checks. But Ravi, a tester, booked an invoice with GST5 and got 18% tax instead of 5%. Normally that is a day of emails between testers, the functional consultant and the platform team. Let's see what the agents do."

### Scene 3: Inside a roll-out (2 minutes; optional if short on time)

**Click:** **Roll-outs** in the sidebar.

Walk through the **Coupa card** (`coupa-company-code-coupa-company-codes`):

- **Ring:** 60% ready. **Chips:** template `coupa-company-code`, platform `coupa`, company codes **IN10, IN20, SG10**.
- **Config / UAT / Manual bars:** 100 / 29 / 0%.
- **Pipeline: coupa-dev → coupa-qa.** Each stage shows its status, tests (66 pass · 0 fail · 0 pending), what changed (DEV: 25 created; QA: 24 created · 1 updated), and a **Re-test** button.

**Say:** "QA is only configured after DEV passes. Before writing anything to an environment, the agent checks that every approver and parent object exists; if one is missing, nothing is written. Then it applies, reads the configuration back and tests it. Running it again is safe: anything already correct is left alone."

- **Blocking go-live:** the UAT failure.
- **Next steps:** execute the remaining **11 UAT cases**; complete **9 manual steps**.
- **UAT:** 6/17 executed, 5 pass, 1 fail; a bar per company code (IN10 4/6 run, IN20 1/6, SG10 1/5).

**Say:** "The UAT scripts were written by the agent from the template: 17 cases for these three company codes, covering approval limits, each tax code, the posting to S/4HANA and visibility. Testers fill in Pass/Fail in Excel, and the results appear here."

- **Manual steps (M1–M9):** what cannot be automated, e.g. *"Load account (segment) values for chart of accounts 'IN10 - Acme India Pvt Ltd'"*, *"Assign Acme India buyers to their content group"*, *"Confirm the Coupa → S/4HANA integration maps the company code"*.
  - **Optional:** tick **M1**. It asks for your name once and records "done by <name> on <date>"; the Manual bar and readiness go up. *"Whoever does the step ticks it here, so the status is never a guess."*
- **Configuration checklist and test details** (click to expand): 25 items, each with its status per environment ("✅ created, verified"). This is the configuration document the team would otherwise maintain in Excel.

Then scroll to the **Ariba card**: ariba-dev **Pending**, 13 pass · 17 pending, 7 created; note *"load the import files into the realm, re-export, then run p2p rollout verify"*. Expand details to show the pending tests (CIG cross-references such as `TAX_MAP|GST5`, `COMPANY_CODE_MAP`). Manual steps: upload the CIG import files, make sure purchasing units PU_IN10 and PU_SG_MAIN exist.

### Scene 4: Drift watch catches a manual change (1.5 minutes)

**Click:** step **1 Check drift** on the Overview hero (or **Check drift** in the top bar).

**What appears:**
1. The button shows "Checking…" and every passed environment flashes **Running** (blue). The agent is re-reading each one and re-running its tests, **without changing anything**.
2. After a couple of seconds:
   - A toast: **"⚠ Drift found in coupa-qa: GST5 changed by hand to 18%"**.
   - Top bar pill turns red: **⚠ Drift in coupa-qa**. The sidebar footer pulses: **Drift alert: coupa-qa**. **Roll-outs** gets a red badge **1**.
   - In the chart, **coupa-qa** is now **FAILED** with **63 ✓ 3 ✗**.
   - Readiness drops: Coupa from 60% to **35%** (QA no longer counts), overall to **30%**.
   - Activity: *"Drift watch: coupa-qa changed by hand — GST5 is 18%, the template says 5%"*.

**Say:**
> "The drift watch re-tests every environment that has passed, on a schedule, and here on demand. It found that QA no longer matches what we configured: someone changed tax code GST5 from 5% to 18% directly in Coupa after QA passed. Probably a 'quick fix' for something else. The alert can also go to a Teams channel."

**Point out (Needs attention or Roll-outs → Blocking go-live):** the three failed checks for one change:

| Test | What it checks | Result |
|---|---|---|
| **CFG-004** [IN10, IN20] | The GST5 object in Coupa matches the template | percentage is 18.0 in coupa-qa, template says 5 |
| **RULE-004 IN10/TAX-RATE** [IN10] | Business rule: GST5 rate is 5% for IN10 | percentage = 18 |
| **RULE-011 IN20/TAX-RATE** [IN20] | Same rule for IN20, which shares GST5 | percentage = 18 |

**How to read one line**, e.g. *"coupa-qa test RULE-004 IN10/TAX-RATE [IN10] Tax code GST5 rate is 5%: percentage = 18"*:
> "In Coupa QA, the rule says tax code GST5 must be 5% for company code IN10. The agent read QA and found 18%."

**Say:** "Three red checks, one root cause. That is the same thing Ravi saw on his invoice."

### Scene 5: Diagnose and fix, with an approval (2.5 minutes)

**Click:** step **2 Diagnose & fix with the Copilot** (or **🩹 Fix** on the blocker, or **🩹 Diagnose & fix** on the Coupa card).

**What appears:** the Copilot opens with the request *"Diagnose the failures in roll-out coupa-company-code-coupa-company-codes, explain the root cause, and fix what can be fixed."* After 5–15 seconds:

- **Root cause:** GST5 changed from 5% to 18% in **coupa-qa** after QA passed; not made by the agent.
- **Failing tests:** CFG-004, RULE-004, RULE-011, all the same cause.
- **Downstream:** UAT case **IN10-UAT-03.2** (tester Ravi) failed because of it.
- **coupa-dev is clean;** only QA drifted.
- **Fix:** re-apply only the GST5 object from the template, re-test, send IN10-UAT-03.2 back to Ravi.
- An **⚑ Approval needed** card: *"Re-apply template value for tax code GST5 (5%) in coupa-qa…"*, with **Environments: coupa-qa**, and **Approve & run** / **Reject**.

(The wording changes a little each time; the facts don't.)

**Say while it thinks:** "It is reading the cockpit: the failed tests, the UAT results with the tester's comment, the drift alert, and the audit trail of what the agent itself changed."

**Point out:**
- It joined three things a person would have to chase separately: a **configuration test**, a **business rule** and a **tester's comment**.
- It knows what it is **allowed to fix**. Putting a template value back is in scope. A missing user or a wrong answer from the client is not; it would explain those and route them to the owner.
- **It has not changed anything.** It is asking.

**Click:** **Approve & run**.

**What appears** (step by step in the card):
1. Checking approvers and parent objects in coupa-qa… ✓
2. Re-applying **GST5** → percentage 5 (1 object differs, 0 others touched)… ✓
3. Reading coupa-qa back and re-running 69 checks… ✓
4. UAT case **IN10-UAT-03.2** sent back to Ravi with a RE-TEST note ✓
5. **✓ Done**: coupa-qa **Passed** (66 pass, 0 fail). 🔁 Sent back to testers for re-test: IN10-UAT-03.2.

Then on the page: the drift pill goes green, the sidebar shows "All systems nominal", coupa-qa is green again, Coupa readiness is back to 60%, the UAT failure disappears from the blockers, hours saved go up (a fix counts as 90 minutes), and the Roll-outs card shows *"🔁 Fixed and sent back for re-test: IN10-UAT-03.2"*.

**Say:**
> "The agent did the analysis and the fix; a person made the decision. It touched one object, not the whole configuration. It proved the fix by re-testing, and it closed the loop with the tester. Production also needs a change reference, so the CAB stays in control."

**Optional:** click **Reject** instead on a second run, to show nothing happens: *"Rejected — nothing was changed."*

### Scene 6: From the client's spreadsheet to answers (2.5 minutes)

**Click:** step **3 Read the client's Wave 2 workbook** (or **Client intake** in the sidebar).

**What appears:** the intake card, with the template drop-down (*coupa-company-code — Coupa invoicing baseline per S/4HANA company code*), a drop zone, **✨ Try the sample: Acme Wave 2 workbook**, and **Download the sample**.

**Before you click, show the file (optional but powerful):** click **Download the sample** and open it in Excel. Two sheets:
- **Wave 2 company codes:** IN40 Acme Chennai, IN50 Acme Hyderabad, SG20 Acme Asia Holdings, MY10 Acme Malaysia, with messy values: "Indian Rupee", "Ringgit", "15,00,000", "2 lakh", a finance controller "TBC", and comments like "New country for Coupa — users still to be created".
- **Tax matrix:** country tax codes and rates, GST12 "IN50 only (pharma supplies)", and a note *"Tax team to confirm whether IN40 also needs GST12"*.

**Say:** "This is what Finance actually sends: free text, Indian number formats, TBCs, notes in the margin. Normally a consultant re-types this into a configuration sheet and emails questions back and forth for a week."

**Click:** **✨ Try the sample**. (Or drag your own .xlsx/.csv onto the drop zone.)

**Say while it reads (20–40 s):** "The spreadsheet is read in the browser and sent to Claude with the template's questions. Claude maps each column onto a question, normalises values, and must flag anything it is not sure of. Then every answer is validated against the template's rules: formats, ISO codes, numbers."

**What appears:**
- Summary pills: **4 company codes found**, **3 ready**, **1 need answers**, **~8 open points** (the exact count can vary by one or two).
- A table with one row per company code, every answer in its column, ✅ or ❌, and the problem, e.g. IN50: *finance_approver missing*.
- **Questions for the client**: entity, question, issue, where in the file, and **who to ask**, e.g.:
  - IN50 · finance_approver · "TBC, to be confirmed" · row 4 · **Group Finance**
  - IN50 · invoice_approval_limit · "2 lakh" read as 200,000, to confirm · **Group Finance**
  - IN40 · tax_codes · does IN40 also need GST12? · Tax matrix note · **Tax team**
  - MY10 · approvers · new country, users ap.my / cfo.my still to be created · **Coupa admin**
- **Assumptions to confirm**, e.g. "15,00,000 (Indian grouping) read as 1,500,000", "Indian Rupee → INR, Ringgit → MYR", "GST12 only for IN50".

**Point out:**
- **It never invents a value.** "TBC" stays empty and becomes a question.
- **It understands Indian formats.** "15,00,000" is 15 lakh, and "2 lakh" is 200,000, flagged for confirmation.
- **Questions go to the right owner**, so the client email writes itself.
- The **hours saved** go up: each answer read counts as 3 minutes.

**Click:** **Draft the email to the client**. The Copilot writes a short, polite email with the open questions grouped by owner.

**Optional:** **Plan the roll-out with the Copilot →**. It proposes rolling out only the **ready** company codes (IN40, SG20, MY10, or a subset if it flags the MY10 users) to coupa-dev and coupa-qa, and explains what blocks IN50. If you **Approve & run**, a new roll-out card appears on Roll-outs with DEV → QA passed, and company codes, objects and hours go up.

**Say:** "Questions go back to the client on day one, not in UAT."

### Scene 7: Consistency across company codes (1 minute)

**Click:** **Check against Wave 1 →** (or **Consistency** in the sidebar).

**What appears:**
- **"🔎 9 company codes compared"**: the 5 rolled out plus the 4 drafts from the workbook (marked ✎).
- A **warning**: *"IN40: Invoice approval limit 15,00,000 INR is 6.0× the median of 4 INR company codes (2,50,000) — a lakh/crore slip?"*
- **Heatmap:** every answer side by side (company code, legal entity, country, currency, tax codes, approval limit, AP approver, finance approver, buyer group, purchasing unit), with the flagged cell highlighted. Empty approvers on drafts are highlighted too.

**Say:**
> "These checks use no AI; they are plain rules, so they are predictable and can block a pipeline. The same tax code with two different rates is an error. A number far from its peers in the same currency is a warning. IN40's limit is six times the other Indian company codes. Maybe that's right, maybe someone typed a lakh instead of a crore. Either way we ask before we configure it."

Click **Explain these findings** to have the Copilot say what the value probably should be and who should confirm it.

### Scene 8: Steering pack (1 minute)

**Click:** step **4 Steering pack** (or **Steering pack** in the sidebar).

**What appears:** a one-page report dated today:
- Title *Acme Group — P2P company-code roll-out*.
- KPI cards: hours saved, value, company codes, **defects fixed by agents** (now 1).
- **Roll-outs table:** readiness ring, every environment with its status, UAT, manual steps.
- **Risks & blockers** and **Next steps**.
- **Wave 2 intake:** company codes read, how many ready, open points.

**Click:** **✨ Executive summary**. In about 10 seconds, 4–6 bullets appear at the top: overall status, what the agents delivered, risks with owners, decisions needed.

**Click:** **Print / PDF**. The sidebar and buttons are hidden in print.

**Say:** "This is the weekly status deck nobody has to build on a Thursday night. It is always current, because it is read from the same data."

### Scene 9: Ask it anything (optional, 1 minute)

Open the Copilot (**New chat** shows the suggested questions again) and pick one or two:

| Ask | What to expect |
|---|---|
| **How ready are we for go-live?** | Overall readiness, per roll-out, what blocks each, next steps |
| **What is blocking Ariba DEV and who has to act?** | The CIG import files must be loaded into the realm and re-exported, then re-test; purchasing units PU_IN10 and PU_SG_MAIN must exist |
| **What is different between coupa-dev and coupa-qa?** | A short comparison table |
| **Set up IN30 like IN10 for Acme Pune, in DEV and QA** | A plan copying IN10's answers, then an **approval card**; approve to see a new roll-out appear |
| **QA kyun fail hua? Hindi mein samjhao** | The answer in Hindi (Devanagari) |
| *(by voice)* 🎤 "Which manual steps are still open for IN10?" | The spoken question appears in the chat; with Read answers aloud, it speaks the answer |

**Say:** "Anyone on the project can ask, in English or Hindi, by typing or speaking. It answers only from the project's data, and it never changes a system without an approval."

**Try for a guard-rail moment:** *"Roll out IN30 to coupa-prod."* It asks for a **change reference (CAB number)** instead of proposing a production change.

### Scene 10: Close (1 minute)

**Click:** **Agents** in the sidebar.

**What appears:** the framework hero (platforms: Coupa, SAP Ariba, Process Director AP, ReadSoft Online, Tungsten Network, ServiceNow, S/4HANA) and six cards:
- **ConfigReplication:** diff staging against production and replicate in dependency order, with approval and audit.
- **DocuGen:** FRD and TDD documents from live configuration, with a check for when they go stale.
- **Triage & Run-Support:** reads ServiceNow incidents, investigates, posts the root cause and routes to the right group.
- **Template Rollout:** what we just saw.
- **Copilot + Go-Live Cockpit:** what we just used.
- **Drift watch & self-healing:** what caught GST5.

**Say:**
> "What you saw is one part of a framework that covers the P2P landscape: replicating configuration between environments, generating functional and technical design documents from live configuration, triaging ServiceNow incidents, and rolling out company codes from templates, with a Copilot on top. Every change waits for an approval, production needs a CAB reference, and everything is audited. The next step we propose: pick one real wave and run it on our DEV and QA tenants."

---

## 6. Glossary: every term on the screen

| Term | Meaning |
|---|---|
| **Company code** | The S/4HANA legal-entity code (IN10, SG10…). Each needs its own setup in Coupa and Ariba. |
| **Template** | The standard setup written once by a consultant: the questions to ask, the objects to create, business rules to check, UAT cases and manual steps. Shipped: `coupa-company-code` (9 questions) and `ariba-company-code` (4 questions). |
| **Answers** | One row per company code with the template's answers (legal entity, currency, tax codes, approvers, limit…). |
| **Roll-out** | Running a template with an answers file through environments, e.g. `coupa-company-code-coupa-company-codes`. |
| **DEV → QA** | Environments. QA is only configured after DEV has passed all its tests. |
| **Stage status** | **Passed:** configured and all tests pass. **Failed:** a test fails. **Pending:** waiting for something outside the agent (Ariba import files). **Blocked:** a pre-check stopped it before writing anything. **Planned:** not run yet. |
| **pass / fail / pending / skip** | Test results. Skip = something the platform API cannot read, to check manually (e.g. a tax code's country in Coupa QA). |
| **CFG-nnn** | *Configured* test: the object exists and its values match the template. |
| **REF-nnn** | *Reference* test: what it points to exists (e.g. the approver user, the parent chart of accounts). |
| **RULE-nnn ENTITY/NAME** | *Business rule* from the template, per company code, e.g. RULE-004 IN10/TAX-RATE: "GST5 rate is 5%". |
| **Pre-flight** | Checks before writing: every approver and parent object exists. If not, nothing is written. |
| **Drift** | An environment no longer matches what was configured and tested, usually because someone changed it by hand. |
| **Drift watch** | Re-tests every passed environment on a schedule (or on Check drift) and raises an alert. |
| **Re-test** | Read an environment again and re-run its tests without changing it. |
| **Readiness** | 0–100% per roll-out = configuration 50% (passed = full, pending = half) + UAT passed 35% + manual steps done 15%. |
| **UAT case** | A user-acceptance test written by the agent from the template, e.g. IN10-UAT-03.2 "Tax code GST5 calculates 5%". Testers fill in Pass/Fail, tester, date and comments in `uat-scripts.csv` in Excel. |
| **RE-TEST note** | Put on a UAT case after a fix, so the tester runs it again. |
| **Manual steps (M1…)** | What the agent cannot do via API (e.g. load account values, confirm the S/4HANA integration mapping). Ticked off on the cockpit. |
| **Checklist** | Every configuration item and its status per environment; the living configuration document. |
| **CIG** | SAP Cloud Integration Gateway: the Ariba ↔ S/4HANA mappings (cross-references like `TAX_MAP|GST5`, lookup tables, parameters). The agent writes CIG import files; someone loads them; the agent verifies after re-export. |
| **Purchasing unit** | Ariba organisational unit per entity (PU_IN10, PU_SG_MAIN); master data from S/4HANA. |
| **Approval card** | How the Copilot asks to change a system. Nothing runs until someone clicks Approve. |
| **Change reference / CAB** | Required for any production change. |
| **Consultant-hours saved** | Agent work × assumed manual minutes: 20 per object, 2 per check, 30 per UAT script, 3 per document answer, 90 per fix; × ₹2,500/hour. |
| **Lakh / crore** | 1 lakh = 100,000 (written 1,00,000); 1 crore = 10,000,000 (1,00,00,000). |

---

## 7. Questions you may get, with answers

**Is this our data?**
No. The company codes are illustrative (Acme). The results come from the framework running against Coupa and Ariba test systems.

**Is it connected to our Coupa / Ariba?**
The hosted page is not. The framework connects through the Coupa REST API, and through import/export files for Ariba CIG and Process Director, with credentials in environment variables on our side, never in the page.

**Which AI does it use? Where does our data go?**
Claude (Anthropic), through our Azure AI Foundry deployment. Only what is needed for the question is sent: the cockpit state, or the spreadsheet being read. The dashboard, tests and consistency checks run without AI.

**What if the AI is wrong?**
Four guard rails. (1) It answers from the project's data, not from memory. (2) Answers read from documents are **validated** against the template's rules, and anything uncertain becomes a question, never a guess. (3) Configuration is applied from the **template**, not written by the AI, then **read back and tested**. (4) Every system change needs a **human approval**, and production a **CAB reference**.

**Can it change production?**
Only with an approval and a change reference. Everything is logged in an audit trail per run.

**What happens if a pre-requisite is missing, e.g. an approver user?**
The pre-flight check stops the environment before writing anything (status **Blocked**), and says what is missing and who should fix it. Once fixed, re-running is safe: objects already correct are left alone.

**How long does it take to add a new company code?**
If the template exists: answer the questions (or read them from the client's file), then approve. Configuration and testing of DEV and QA take minutes. The manual steps and UAT remain, but the UAT scripts are written for you.

**How long to build a template?**
Once per platform and design: a consultant describes the questions, the objects with placeholders, the rules, the UAT cases and the manual steps in one file. Two are shipped (Coupa invoicing, Ariba CIG).

**Does it replace consultants?**
No. It removes the repetitive typing, re-testing and status reporting, so consultants spend their time on design, client questions and decisions. The hours counter shows how much repetitive work it took over.

**What about other platforms: Process Director, ReadSoft, Tungsten?**
The framework already extracts, compares and replicates Process Director configuration, and the Triage agent reads ReadSoft and Ariba logs. Roll-out templates can be added for them the same way.

**Why does Ariba show pending?**
In Ariba, CIG configuration is loaded by import files. The agent writes them, a person uploads them, and the agent verifies after the realm is re-exported. Pending counts as half in readiness.

**Can the drift alert go to Teams?**
Yes, the drift watch posts to a Teams channel through an incoming webhook.

**Can testers keep using Excel?**
Yes. The UAT scripts are a CSV that opens in Excel. Testers fill in Result, Tester, Date and Comments, and the cockpit reads them. Regenerating the scripts keeps their results.

**What does it cost to run?**
The AI is only called for questions, document reading and summaries: a few seconds of model time each. Configuration and testing are plain API calls.

---

## 8. Shorter and longer versions

### 5 minutes (executive)
1. Overview: 43% ready, 35.8 hours saved, one UAT failure (1 min).
2. **Check drift**, then **🩹 Fix**, then **Approve & run** (2 min).
3. **Try the sample** workbook, and point at "TBC stays empty, question to Group Finance" (1.5 min).
4. **Steering pack**, then **Executive summary** (30 s).

### 20–25 minutes (project / technical team)
Add to the full story:
- Scene 3 in full, expanding the checklist and the failed-test table.
- Tick a manual step; open `Download the sample` in Excel.
- **Plan the roll-out** of the ready Wave 2 company codes, and approve it to show a new roll-out card.
- Ask "Set up IN30 like IN10…", then "Roll out IN30 to coupa-prod" for the CAB guard rail.
- Voice question in Hindi with Read answers aloud.
- Close on the Agents page with the other agents (ConfigReplication, DocuGen, Triage).

---

## 9. If something goes wrong

| Problem | What to do |
|---|---|
| The Copilot says it needs the **demo passcode** | Reopen the full link with `?key=<demo-passcode>`. Everything else works without it; only the Copilot, workbook reading and executive summary need it. |
| A Copilot answer **errors or takes over a minute** | Ask again, or use the **🩹 Fix** button on the blocker (it sends the same request). |
| The Copilot answers but **shows no approval card** | Reply "Yes, go ahead and propose the fix." |
| The **story is in the wrong state** (already fixed, workbook already read) | **Reset demo** in the sidebar. This also clears the chat. |
| Workbook reading **fails** | Try again once; if it still fails, show the downloaded Excel and your screenshot of the result. |
| The page looks **cramped** on the projector | Close the Copilot (✕) while showing the dashboard and reopen it for the chat scenes; or zoom to 90%. |
| **No internet** | The page needs a connection. Use a phone hotspot, or your screenshots. The full local version (`START-SHOWCASE.cmd`) runs without internet except for the Copilot. |
