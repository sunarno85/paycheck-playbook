#!/usr/bin/env python3
"""Tambah 21 skrip Reel R29-R49 untuk kadensi harian (periode 5 minggu)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "content" / "reels.json"

# (judul, hook, [poin], [overlay], [query stok], CTA)
T = [
    ("Minimum payment trap", "Paying the minimum keeps you in debt longer than you think.",
     ["Minimums are built to stretch the balance.", "Interest compounds on whatever is left.",
      "Even a small extra payment shortens the timeline.", "Check the payoff date printed on your statement."],
     ["Minimum ≠ payoff", "Interest keeps compounding", "Add a little extra"],
     ["credit card", "paper statement", "calculator"], "What's your payoff date? 👇"),
    ("HSA vs FSA", "Two accounts, two very different rules.",
     ["An HSA pairs with a high-deductible plan and carries over.", "An FSA is usually use-it-or-lose-it.",
      "Contribution limits change every year.", "Read your plan documents before you choose."],
     ["HSA carries over", "FSA has a deadline", "Check limits"],
     ["health insurance card", "pharmacy counter", "paperwork"], "Which one do you have? 👇"),
    ("Roth vs traditional", "Same goal, different tax timing.",
     ["Traditional may give a deduction now and tax withdrawals later.", "Roth uses after-tax money now and qualified withdrawals are tax-free.",
      "Income and your employer plan decide what's available.", "Read the plan summary before you pick."],
     ["Traditional: tax later", "Roth: tax now", "Read the summary"],
     ["retirement planning", "office desk", "calculator"], "Which do you contribute to? 👇"),
    ("Check your W-2", "Before you file, check three lines.",
     ["Wages should match your final pay stubs.", "Tax withheld should look right.",
      "Retirement contributions should match your elections.", "Fix errors with your employer first."],
     ["Wages", "Withholding", "Contributions"],
     ["tax forms", "desk paperwork", "laptop"], "When did you last check yours? 👇"),
    ("Budget app or notebook", "The best budget tool is the one you'll open twice a week.",
     ["Apps automate tracking but need setup.", "A notebook forces attention but takes discipline.",
      "A spreadsheet sits in the middle.", "Try one for 30 days, then decide."],
     ["App / notebook / sheet", "Use it twice a week", "Try 30 days"],
     ["phone budget app", "notebook and pen", "spreadsheet screen"], "Which do you use? 👇"),
    ("Grocery list method", "A list is a spending limit in disguise.",
     ["Plan meals before you shop.", "Write the list by aisle so you don't wander.",
      "Eat before you go — hungry carts cost more.", "Allow one want item so it doesn't blow up."],
     ["Plan first", "List by aisle", "One treat only"],
     ["grocery cart", "supermarket aisle", "shopping list"], "What's your list trick? 👇"),
    ("Gas price habit", "You don't need to chase the cheapest station.",
     ["Compare price per gallon on your usual route.", "Check tire pressure — it affects mileage.",
      "Combine errands into one loop.", "Small habits add up over a month."],
     ["Check tires", "One errand loop", "Compare on route"],
     ["gas station", "car dashboard", "road"], "What saves you most? 👇"),
    ("Used car checklist", "Before you buy used, bring four things.",
     ["A vehicle history report.", "Maintenance records.", "An independent mechanic inspection.",
      "The out-the-door price, not the monthly payment."],
     ["History report", "Service records", "Mechanic check"],
     ["used car lot", "car keys", "inspection tools"], "Would you buy used? 👇"),
    ("Lease or buy", "The monthly payment doesn't tell the whole story.",
     ["Leases have mileage limits and fees.", "Buying builds equity but costs more upfront.",
      "Compare total cost over the same period.", "Read the fine print either way."],
     ["Lease: limits + fees", "Buy: equity", "Compare total cost"],
     ["car keys", "lease paperwork", "car dealer"], "Which did you choose? 👇"),
    ("Split bills fairly", "Not every bill should be split 50/50.",
     ["Split by income share if it's very different.", "Assign household items to whoever uses them.",
      "Use one shared ledger so nobody guesses.", "Review monthly, not yearly."],
     ["By income share", "By usage", "One ledger"],
     ["roommates", "shared kitchen", "notebook"], "How do you split? 👇"),
    ("Car loan payoff", "Extra payments only help if they go to principal.",
     ["Ask your lender how extras are applied.", "Request a payoff quote in writing.",
      "Compare interest saved with cash needed elsewhere.", "Keep paying until the loan is gone."],
     ["Extras → principal", "Get payoff quote", "Keep paying"],
     ["car loan papers", "car keys", "calculator"], "Anyone paid theirs off early? 👇"),
    ("Holiday spending cap", "Decide the number before December starts.",
     ["List everyone you're buying for.", "Set a per-person amount.",
      "Add shipping and wrapping to the total.", "When the cap is hit, you're done."],
     ["List everyone", "Set per-person", "Include shipping"],
     ["holiday gifts", "shopping bags", "calendar"], "What's your cap? 👇"),
    ("Savings APY", "Where you keep savings matters.",
     ["APY is what you actually earn after compounding.", "Compare similar accounts, not just the big number.",
      "Check minimums and withdrawal rules.", "Rates move — review twice a year."],
     ["APY ≠ teaser rate", "Check the rules", "Review twice a year"],
     ["savings account", "bank app", "calculator"], "Where do you keep savings? 👇"),
    ("CD basics", "A CD trades access for a fixed rate.",
     ["You agree to leave money for a set term.", "Early withdrawal usually costs a penalty.",
      "Laddering means several terms at once.", "Compare rates and penalties before locking."],
     ["Fixed term", "Penalty applies", "Try a ladder"],
     ["bank documents", "coins jar", "calendar"], "Would you lock money up? 👇"),
    ("Index fund basics", "An index fund buys a whole basket at once.",
     ["It tracks a list instead of picking winners.", "Fees still matter over time.",
      "Read the expense ratio and holdings.", "Time in the market usually beats timing it."],
     ["One basket", "Fees matter", "Time beats timing"],
     ["stock chart", "laptop investing", "notebook"], "Do you invest in index funds? 👇"),
    ("Dollar-cost averaging", "Investing the same amount on a schedule removes timing pressure.",
     ["You buy more shares when prices are lower.", "You buy fewer when prices are higher.",
      "It's a rule, not a prediction.", "Check if your plan offers automatic contributions."],
     ["Same amount, schedule", "More shares when low", "Set it automatically"],
     ["investing app", "calendar", "stock chart"], "Do you auto-invest? 👇"),
    ("Risk tolerance", "The right mix is the one you can hold.",
     ["Ask what a 20% drop would make you do.", "If you'd sell, the mix is too aggressive.",
      "Time horizon changes the answer.", "Revisit after big life changes."],
     ["Can you hold it?", "20% drop test", "Revisit yearly"],
     ["stock chart", "calm desk", "notebook"], "What's your comfort level? 👇"),
    ("Retirement math", "A quick retirement check you can do tonight.",
     ["Estimate yearly spending in retirement.", "Subtract expected guaranteed income.",
      "Multiply the gap by 25 as a rough target.", "That's a starting point, not a promise."],
     ["Yearly spending", "Subtract income", "Gap × 25"],
     ["retirement planning", "calculator", "desk lamp"], "Have you run the numbers? 👇"),
    ("Social Security statement", "Check your earnings record once a year.",
     ["Make sure reported wages match your work history.", "Look at estimates for different claim ages.",
      "Fix errors early, not at claim time.", "Create the online account if you don't have one."],
     ["Check wages", "Compare ages", "Fix errors early"],
     ["government paperwork", "computer desk", "mail envelope"], "Seen yours lately? 👇"),
    ("Fraud alert", "A fraud alert is lighter than a freeze.",
     ["One bureau alert usually notifies the others.", "It asks lenders to verify your identity.",
      "It lasts a set time unless renewed.", "A freeze is stronger if you're not applying for credit."],
     ["One call, 3 bureaus", "Verify identity", "Freeze is stronger"],
     ["phone call", "mail envelope", "ID card"], "Know the difference? 👇"),
    ("Deductible fund", "A deductible is a bill you can plan for.",
     ["Look up your plan's deductible.", "Divide it by twelve.",
      "Set that amount aside monthly.", "Care feels different when the cash is ready."],
     ["Check deductible", "Divide by 12", "Save monthly"],
     ["health insurance card", "savings jar", "calendar"], "Do you plan for yours? 👇"),
]


def main():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    added = 0
    for title, hook, points, overlays, queries, cta in T:
        n = max(int(k[1:]) for k in data if k.startswith("R") and k[1:].isdigit()) + 1
        rid = f"R{n}"
        if rid in data:
            continue
        vo = hook + " " + " ".join(points) + " For educational purposes only. Not financial advice."
        caption = (f"{hook}\n\n" + "\n".join(f"• {p}" for p in points) +
                   f"\n\n{cta}\n\nShare this with someone who needs it.\n\n"
                   "For educational purposes only. Not financial advice.\n\n"
                   "#PersonalFinance #MoneyTips #USMoney")
        data[rid] = {"id": rid, "title": title, "vo": vo,
                     "overlays": overlays, "stock_queries": queries,
                     "caption": caption}
        added += 1
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"reels.json: {len(data)} skrip ({added} ditambahkan)")


if __name__ == "__main__":
    main()
