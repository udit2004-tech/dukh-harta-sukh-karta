"""Pure financial calculators, ported 1:1 from the Node v2 calculators.js.
All results are estimates, not financial advice. Rates are annual %."""
import math


def _num(v, name, lo, hi):
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise ValueError(f"Enter a valid {name}.")
    if not math.isfinite(n) or n < lo or n > hi:
        raise ValueError(f"Enter a valid {name}.")
    return n


def _round(n):  # JS Math.round (half up for positives)
    return math.floor(n + 0.5)


def emi(b):
    p = _num(b.get("principal"), "loan amount", 1, 1e10)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    months = round(_num(b.get("months"), "months", 1, 600))
    r = rate / 1200
    e = p / months if r == 0 else p * r * (1 + r) ** months / ((1 + r) ** months - 1)
    return {"emi": _round(e), "totalInterest": _round(e * months - p),
            "totalPayment": _round(e * months),
            "note": "Assumes a fixed rate and equal monthly payments. Fees and floating-rate changes are not included."}


def simple_interest(b):
    p = _num(b.get("principal"), "principal", 1, 1e10)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    years = _num(b.get("years"), "years", 0.01, 100)
    interest = p * rate * years / 100
    return {"interest": _round(interest), "total": _round(p + interest),
            "note": "Simple interest = P x R x T / 100. No compounding."}


def compound_interest(b):
    p = _num(b.get("principal"), "principal", 1, 1e10)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    years = _num(b.get("years"), "years", 0.01, 100)
    per = int(b["compoundsPerYear"]) if str(b.get("compoundsPerYear")) in ("1", "2", "4", "12") else 1
    total = p * (1 + rate / (100 * per)) ** (per * years)
    return {"interest": _round(total - p), "total": _round(total),
            "note": f"Compounded {per} time(s) per year at a fixed rate. Actual returns are not guaranteed."}


def savings(b):
    m = _num(b.get("monthly"), "monthly saving", 1, 1e8)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    years = _num(b.get("years"), "years", 0.1, 60)
    n = round(years * 12); r = rate / 1200
    total = m * n if r == 0 else m * (((1 + r) ** n - 1) / r) * (1 + r)
    return {"invested": _round(m * n), "interest": _round(total - m * n), "total": _round(total),
            "note": "Assumes deposit at the start of each month and a fixed return. Market returns vary and are not guaranteed."}


def budget(b):
    income = _num(b.get("income"), "monthly income", 1, 1e9)
    return {"needs": _round(income * 0.5), "wants": _round(income * 0.3),
            "savings": _round(income * 0.2),
            "note": "50-30-20 is a starting guide. Adjust honestly if rent or fees are higher."}


def monthly_budget(b):
    income = _num(b.get("income"), "monthly income", 1, 1e9)
    parts, spent = {}, 0
    for k in ("rent", "food", "travel", "bills", "education", "other"):
        parts[k] = _round(_num(b.get(k) or 0, k + " expense", 0, 1e9))
        spent += parts[k]
    rem = income - spent
    return {"income": _round(income), "expenses": parts, "totalExpenses": spent,
            "remaining": _round(rem),
            "savingsRatePercent": round(rem / income * 10000) / 100,
            "note": ("Positive balance. Move savings first next month." if rem >= 0 else
                     "Expenses are higher than income. Reduce wants or increase income; avoid new debt.")}


def loan_comparison(b):
    a = emi({"principal": b.get("principal"), "annualRate": b.get("rateA"), "months": b.get("months")})
    c = emi({"principal": b.get("principal"), "annualRate": b.get("rateB"), "months": b.get("months")})
    return {"loanA": a, "loanB": c, "cheaper": "A" if a["totalPayment"] <= c["totalPayment"] else "B",
            "saving": abs(a["totalPayment"] - c["totalPayment"]),
            "note": "Compares interest only. Also compare processing fees, late fees and prepayment charges."}


def debt_repayment(b):
    balance = _num(b.get("balance"), "debt balance", 1, 1e10)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    payment = _num(b.get("monthlyPayment"), "monthly payment", 1, 1e9)
    r = rate / 1200
    if not payment > balance * r:
        raise ValueError("Monthly payment must be more than the monthly interest, otherwise the debt never ends.")
    months, interest, bal = 0, 0.0, balance
    while bal > 0 and months < 1200:
        i = bal * r; interest += i
        bal = bal + i - min(payment, bal + i); months += 1
    return {"months": months, "totalInterest": _round(interest),
            "totalPaid": _round(balance + interest),
            "note": "Assumes the same payment every month and no new borrowing or fees."}


def fd(b):
    p = _num(b.get("principal"), "deposit amount", 1, 1e10)
    rate = _num(b.get("annualRate"), "interest rate", 0, 100)
    years = _num(b.get("years"), "years", 0.01, 30)
    total = p * (1 + rate / 400) ** (4 * years)
    return {"interest": _round(total - p), "maturity": _round(total),
            "note": "Assumes quarterly compounding at the stated fixed rate. Tax and premature-withdrawal penalties are not included."}


def inflation(b):
    amount = _num(b.get("amount"), "amount", 1, 1e10)
    rate = _num(b.get("inflationRate"), "inflation rate", 0, 50)
    years = _num(b.get("years"), "years", 0.1, 60)
    return {"futureCost": _round(amount * (1 + rate / 100) ** years),
            "purchasingPowerToday": _round(amount / (1 + rate / 100) ** years),
            "note": "Illustration only. Real inflation changes every year."}


def goal_savings(b):
    goal = _num(b.get("goal"), "goal amount", 1, 1e11)
    rate = _num(b.get("annualRate"), "expected return", 0, 100)
    years = _num(b.get("years"), "years", 0.1, 60)
    n = round(years * 12); r = rate / 1200
    monthly = goal / n if r == 0 else goal * r / (((1 + r) ** n - 1) * (1 + r))
    return {"monthlySaving": _round(monthly), "totalInvested": _round(monthly * n),
            "note": "Assumes a fixed return and monthly saving at month start. Returns are not guaranteed; review yearly."}


CALCULATORS = {
    "emi": emi, "simple-interest": simple_interest, "compound-interest": compound_interest,
    "savings": savings, "budget": budget, "monthly-budget": monthly_budget,
    "loan-comparison": loan_comparison, "debt-repayment": debt_repayment,
    "fd": fd, "rd": savings, "inflation": inflation, "goal-savings": goal_savings,
}
