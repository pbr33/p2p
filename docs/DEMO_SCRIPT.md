# P2P Ops Agent: demo script (about 12 minutes)

**Link:** https://p2p-ops-agent.vercel.app/?key=<demo-passcode>
Open it once with the key on the demo laptop; after that the plain link works in that browser.

## Before the meeting (5 minutes)

- Open the link. If you have clicked around before, press **Reset demo** (bottom of the left sidebar) so the story starts clean: drift watch green, no client document read yet.
- Ask one warm-up question in the Copilot (for example "How ready are we for go-live?"), then press **New chat**, so the first live answer in the room isn't the first one ever.
- Copilot answers take 5–15 seconds; reading the client workbook takes 20–40 seconds. Fill the wait by explaining what the agent is doing.
- Say once, at the start: **the company codes (Acme India, Singapore, Malaysia) are illustrative. The hosted page replays the agents' work on a snapshot; the framework itself runs against Coupa and Ariba.**
- Figures below are what the demo data shows. Live AI wording varies a little each time; the numbers come from the data.

## 1. Opening (1 minute)

> "Every new S/4HANA company code means the same Coupa and Ariba setup again: chart of accounts, tax codes, approval chains, CIG mappings, then testing in DEV and QA, UAT scripts, manual steps, a status pack. It's slow, it's manual, and small mistakes reach UAT. This framework does that work with agents, from one template, and a human approves every system change."

Screen: **Overview**.

## 2. Where we stand, on one page (2 minutes)

Screen: **Overview**.

- **Headline and readiness ring:** go-live readiness **43%** across both roll-outs. Readiness = configuration 50% + UAT passed 35% + manual steps done 15%.
- **KPI cards:** **35.8 consultant-hours saved (≈ ₹89,583)** so far, **5 company codes**, **57 objects configured**, UAT **6 of 24** executed (5 pass, **1 fail**).
- **Tests by environment:** coupa-dev and coupa-qa passed all 66 checks; ariba-dev is **pending** (13 passed, 17 waiting for the import files to be loaded).
- **Go-live readiness:** Coupa wave 1 (IN10, IN20, SG10) at 60%, Ariba at 25%.
- **Needs attention:** one UAT failure: IN10-UAT-03.2, "GST5 showed 18% tax instead of 5%". Nobody knows why yet; QA passed all its checks.

> "QA passed, but a tester just found 18% tax on a 5% code. That's the kind of thing that normally costs a day of back-and-forth between testers, functional and the platform team."

## 3. Drift watch catches a manual change (1.5 minutes)

Click **1 Check drift** on the hero (or **Check drift** at the top).

- The agent re-reads every environment that passed and re-runs its tests, without changing anything.
- Result: **coupa-qa turns red**, with **3 failed checks**: GST5 is **18%** in QA, the template says **5%**. Someone "quickly fixed" it by hand after QA passed.
- The header and sidebar show a **drift alert**; **Roll-outs** gets a red badge.

> "Nobody has to remember to check. The watch runs on a schedule and can post the alert to a Teams channel."

Optional: open **Roll-outs** to show the DEV → QA pipeline, the blockers list and the configuration checklist with the GST5 row marked "changed by hand".

## 4. Diagnose and fix, with an approval (2.5 minutes)

Click **2 Diagnose & fix with the Copilot** (or **🩹 Fix** on the blocker).

What to point out:
- The Copilot (Claude) connects the **failed UAT case** to the **configuration test behind it**: the same GST5 change explains CFG-004, RULE-004, RULE-011 and IN10-UAT-03.2.
- It separates **what it can fix** (put the template value back) from what it can't (missing users, wrong client answers), which it would route to the owner instead.
- It does **not** change anything. An **Approval needed** card appears.

Click **Approve & run**. Watch the steps: re-apply only GST5 (nothing else touched), re-test QA, **send IN10-UAT-03.2 back to Ravi with a RE-TEST note**.

- coupa-qa goes back to **Passed (66/66)**, the drift alert clears, readiness goes up, and **defects fixed** and hours saved go up.

> "Agent does the analysis and the fix; a person makes the decision. Production also needs a change reference, so CAB control stays."

## 5. From the client's spreadsheet to answers (2.5 minutes)

Click **3 Read the client's Wave 2 workbook** → **✨ Try the sample: Acme Wave 2 workbook**.

While it reads (20–40 s), say:
> "This is the spreadsheet Finance actually sends: free text, Indian number formats, 'TBC', notes in the margin."

Expected result:
- **4 company codes found** (IN40, IN50, SG20, MY10), **3 ready**, **1 needs answers**.
- It read **"15,00,000" as 1,500,000** and **"2 lakh" as 200,000**, and lists the second as an assumption to confirm.
- **IN50's finance controller is "TBC"** → left empty, never invented, and raised as a question for **Group Finance**.
- The Tax team's note ("does IN40 also need GST12?") becomes an open point for the **Tax team**; MY10 users still to be created → **Coupa admin**.

Click **Draft the email to the client** to show the open questions grouped by owner. Optionally, click **Plan the roll-out with the Copilot** to roll out only the ready company codes. It asks for approval again.

Then click **Check against Wave 1 →** (Consistency):
- **IN40's approval limit is 6× the median** of the other INR company codes: "a lakh/crore slip?". These checks use no AI; they are rules, so they can gate a pipeline.

> "The questions go back to the client on day one, not in UAT."

## 6. Steering pack (1 minute)

Click **4 Steering pack**.

- One page: hours and value saved, each roll-out's readiness and environments, UAT, manual steps, risks with next steps, and the Wave 2 intake.
- Click **✨ Executive summary**. The Copilot writes the 4–6 bullets for the committee. **Print / PDF** for the pack.

> "This is the status deck nobody has to build on a Thursday night."

## 7. Ask it anything (optional, 1 minute)

In the Copilot, ask one of:
- **"What is blocking Ariba DEV and who has to act?"** Expected: the CIG import files have to be loaded into the realm and re-exported, then re-test.
- **"QA kyun fail hua? Hindi mein samjhao"** The answer comes back in Hindi.
- Or press the 🎤 button and ask by voice (Edge or Chrome). Tick **Read answers aloud** to hear the reply.

## 8. Close (1 minute)

Screen: **Agents**.

> "Six capabilities on one framework: config replication between environments, FRD and TDD generation from live configuration, ServiceNow triage, template roll-out, drift watch with self-healing, and this Copilot with the cockpit. Across Coupa, Ariba, Process Director, ReadSoft and Tungsten. Every change waits for an approval, production needs a CAB reference, and everything is audited. Next step: pick one real wave and run it on our DEV and QA tenants."

## If something goes wrong

- **The Copilot says it needs the demo passcode:** the key wasn't picked up. Reopen the full link with `?key=<demo-passcode>`. The dashboard, drift check and roll-out views work without it; only the Copilot, the workbook reading and the executive summary need it.
- **A Copilot answer errors or takes longer than a minute:** ask again; the suggested questions usually work first time. For the fix, the **🩹 Fix** button on the blocker sends the same request.
- **The story is in the wrong state** (QA already fixed, workbook already read): press **Reset demo** in the sidebar.
- **No internet:** the page needs a connection. Keep a phone hotspot ready, or take screenshots of each step beforehand. The full local version also runs offline except for the Copilot (`START-SHOWCASE.cmd`).
