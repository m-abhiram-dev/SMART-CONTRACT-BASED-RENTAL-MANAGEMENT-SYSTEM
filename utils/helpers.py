from datetime import date


def money(value):
    return f"${float(value or 0):,.2f}"


def months_between(start_date, end_date):
    start = date.fromisoformat(str(start_date))
    end = date.fromisoformat(str(end_date))
    return max(1, (end.year - start.year) * 12 + end.month - start.month + (end.day >= start.day))


def short_wallet(wallet):
    if not wallet:
        return "Not connected"
    return f"{wallet[:7]}…{wallet[-5:]}" if len(wallet) > 16 else wallet
