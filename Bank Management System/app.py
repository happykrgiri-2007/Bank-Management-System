import json
import random
import re
import string
from datetime import datetime
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
DB = Path(__file__).parent / "data.json"
st.set_page_config(page_title="Bank Management System", page_icon="🏦", layout="wide")

# ---------------------------------------------------------------- styling
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem;}
    .hero {
        background: linear-gradient(120deg, #1e3a8a 0%, #4f46e5 55%, #7c3aed 100%);
        border-radius: 18px; padding: 26px 30px; margin-bottom: 18px;
        box-shadow: 0 10px 30px rgba(79,70,229,0.25);
    }
    .hero h1 {color: #fff; margin: 0; font-size: 2.1rem;}
    .hero p {color: rgba(255,255,255,0.8); margin: 6px 0 0 0;}
    div[data-testid="stMetric"] {
        background: rgba(120,120,140,0.08);
        border: 1px solid rgba(120,120,140,0.25);
        border-radius: 14px; padding: 14px 18px;
        transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: #6366f1;
        box-shadow: 0 8px 22px rgba(99,102,241,0.25);
    }
    button[data-baseweb="tab"] {font-size: 1rem; padding: 8px 16px;}
    .hint {opacity: .65; font-size: .85rem; margin-top: -6px;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- data layer
def load_data():
    if not DB.exists():
        return []
    try:
        data = json.loads(DB.read_text(encoding="utf-8") or "[]")
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def save_data(data):
    DB.write_text(json.dumps(data, indent=4), encoding="utf-8")


def generate_account_no(data):
    existing = {str(u.get("accountNo")) for u in data}
    while True:
        acc = "".join(random.choices(string.ascii_uppercase, k=3)) + "".join(
            random.choices(string.digits, k=5)
        )
        if acc not in existing:
            return acc


# main.py and app.py may name fields differently ("pin" / "Pin", "phone" / "phone no" ...)
PIN_KEYS = {"pin", "pinno", "pinnumber"}
PHONE_KEYS = {"phone", "phoneno", "phonenumber", "contact", "contactno",
              "contactnumber", "mobile", "mobileno", "mobilenumber"}
ACC_KEYS = {"accountno", "accno", "accountnumber", "accnumber"}


def _norm_key(k):
    return re.sub(r"[^a-z]", "", str(k).lower())


def get_field(user, keys, default=None):
    for k, v in user.items():
        if _norm_key(k) in keys:
            return v
    return default


def set_field(user, keys, value, fallback_key):
    for k in user:
        if _norm_key(k) in keys:
            user[k] = value
            return
    user[fallback_key] = value


def _norm_acc(a):
    # treat letter O and digit 0 the same, ignore case and spaces
    return str(a).strip().upper().replace("O", "0")


def find_user(data, acc_no, pin=None):
    for u in data:
        if _norm_acc(get_field(u, ACC_KEYS, "")) != _norm_acc(acc_no):
            continue
        if pin is None or str(get_field(u, PIN_KEYS, "")).strip() == str(pin).strip():
            return u
    return None


def add_transaction(user, kind, amount):
    user.setdefault("transactions", []).append(
        {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": kind,
            "amount": amount,
            "balance": user["balance"],
        }
    )


# ---------------------------------------------------------------- validation (same rules as main.py)
def validate(name, age, phone, email, pin):
    errors = []
    if not name.strip():
        errors.append("Name cannot be empty.")
    if age < 18:
        errors.append("Age must be 18 or above.")
    if not re.fullmatch(r"\d{10}", phone):
        errors.append("Phone must be exactly 10 digits.")
    if not re.fullmatch(r"[\w.+-]+@[\w-]+\.[\w.]+", email):
        errors.append("Enter a valid email (e.g. name@gmail.com).")
    if not re.fullmatch(r"\d{4}", pin):
        errors.append("PIN must be exactly 4 digits.")
    return errors


# ---------------------------------------------------------------- session
if "acc" not in st.session_state:
    st.session_state.acc = None
if "pin" not in st.session_state:
    st.session_state.pin = None


def logout():
    st.session_state.acc = None
    st.session_state.pin = None


# ---------------------------------------------------------------- sidebar
st.sidebar.title("🏦 Bank System")
page = st.sidebar.radio("Navigate", ["📊 Dashboard", "➕ Create Account", "👤 My Account"])

if st.session_state.acc:
    st.sidebar.success(f"Logged in: {st.session_state.acc}")
    st.sidebar.button("Logout", on_click=logout, use_container_width=True)

data = load_data()


# ================================================================ DASHBOARD
if page == "📊 Dashboard":
    st.markdown(
        f"""<div class="hero"><h1>🏦 Bank Overview</h1>
        <p>Live view of every account and transaction · {datetime.now().strftime('%d %b %Y, %I:%M %p')}</p></div>""",
        unsafe_allow_html=True,
    )

    if not data:
        st.info("No accounts yet. Create one from the sidebar.")
        st.stop()

    # ---------- build tables
    accounts = pd.DataFrame(
        [
            {
                "accountNo": str(get_field(u, ACC_KEYS, "")),
                "name": str(u.get("name", "")),
                "age": u.get("age"),
                "phone": str(get_field(u, PHONE_KEYS, "") or ""),
                "email": str(u.get("email", "") or ""),
                "balance": pd.to_numeric(u.get("balance", 0), errors="coerce"),
            }
            for u in data
        ]
    )
    accounts["balance"] = accounts["balance"].fillna(0).astype(float)
    accounts["label"] = accounts["name"] + " (" + accounts["accountNo"] + ")"

    rows = []
    for u in data:
        for t in u.get("transactions", []):
            rows.append(
                {
                    "date": t.get("date"),
                    "type": t.get("type"),
                    "amount": t.get("amount", 0),
                    "balance": t.get("balance"),
                    "accountNo": str(get_field(u, ACC_KEYS, "")),
                    "name": str(u.get("name", "")),
                }
            )
    tx = pd.DataFrame(rows, columns=["date", "type", "amount", "balance", "accountNo", "name"])
    if not tx.empty:
        tx["date"] = pd.to_datetime(tx["date"], errors="coerce")
        tx["amount"] = pd.to_numeric(tx["amount"], errors="coerce").fillna(0)
        tx["balance"] = pd.to_numeric(tx["balance"], errors="coerce")
        tx = tx.dropna(subset=["date"])

    # ---------- sidebar filters
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔎 Filters")
    search = st.sidebar.text_input("Search name / account no.")

    bmin, bmax = float(accounts["balance"].min()), float(accounts["balance"].max())
    if bmin < bmax:
        lo, hi = st.sidebar.slider("Balance range (₹)", bmin, bmax, (bmin, bmax), step=100.0)
    else:
        lo, hi = bmin, bmax

    all_types = sorted(tx["type"].dropna().unique()) if not tx.empty else []
    types = st.sidebar.multiselect("Transaction type", all_types, default=all_types)

    date_from = date_to = None
    if not tx.empty:
        dmin, dmax = tx["date"].min().date(), tx["date"].max().date()
        picked = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
        if isinstance(picked, (list, tuple)) and len(picked) == 2:
            date_from, date_to = picked

    f_acc = accounts[accounts["balance"].between(lo, hi)]
    if search:
        s = search.strip().lower()
        f_acc = f_acc[
            f_acc["name"].str.lower().str.contains(s, regex=False)
            | f_acc["accountNo"].str.lower().str.contains(s, regex=False)
        ]

    f_tx = tx[tx["accountNo"].isin(f_acc["accountNo"])] if not tx.empty else tx
    if not f_tx.empty:
        f_tx = f_tx[f_tx["type"].isin(types)]
        if date_from and date_to:
            f_tx = f_tx[(f_tx["date"].dt.date >= date_from) & (f_tx["date"].dt.date <= date_to)]

    if f_acc.empty:
        st.warning("No accounts match your filters.")
        st.stop()

    # ---------- KPI cards
    dep = f_tx.loc[f_tx["type"] == "Deposit", "amount"].sum() if not f_tx.empty else 0
    wd = f_tx.loc[f_tx["type"] == "Withdraw", "amount"].sum() if not f_tx.empty else 0
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("👥 Accounts", len(f_acc), help="Accounts matching the filters")
    k2.metric("💰 Total Balance", f"₹{f_acc['balance'].sum():,.0f}")
    k3.metric("⬆️ Deposits", f"₹{dep:,.0f}")
    k4.metric("⬇️ Withdrawals", f"₹{wd:,.0f}")
    k5.metric("📈 Net Flow", f"₹{dep - wd:,.0f}", delta=f"{dep - wd:,.0f}")

    st.write("")
    tab_over, tab_acc, tab_tx, tab_drill = st.tabs(
        ["📈 Overview", "👥 Accounts", "💳 Transactions", "🔍 Account Drill-down"]
    )

    GREEN, RED = "#22c55e", "#ef4444"
    type_color = alt.Color(
        "type:N",
        scale=alt.Scale(domain=["Deposit", "Withdraw"], range=[GREEN, RED]),
        legend=alt.Legend(title=None, orient="top"),
    )

    # ================= Overview
    with tab_over:
        c1, c2 = st.columns([3, 2])

        with c1:
            st.subheader("Balance by Account")
            st.markdown('<p class="hint">Hover for details · click a bar to highlight · double-click to reset</p>', unsafe_allow_html=True)
            pick = alt.selection_point(fields=["label"], on="click", clear="dblclick")
            bar = (
                alt.Chart(f_acc)
                .mark_bar(cornerRadiusEnd=6)
                .encode(
                    x=alt.X("balance:Q", title="Balance (₹)"),
                    y=alt.Y("label:N", sort="-x", title=None),
                    color=alt.condition(
                        pick,
                        alt.Color("balance:Q", scale=alt.Scale(scheme="purpleblue"), legend=None),
                        alt.value("#3a3f4b"),
                    ),
                    tooltip=[
                        alt.Tooltip("name:N", title="Name"),
                        alt.Tooltip("accountNo:N", title="Account"),
                        alt.Tooltip("balance:Q", title="Balance ₹", format=",.0f"),
                        alt.Tooltip("email:N", title="Email"),
                    ],
                )
                .add_params(pick)
                .properties(height=max(220, 55 * len(f_acc)))
            )
            st.altair_chart(bar, use_container_width=True)

        with c2:
            st.subheader("Share of Total Balance")
            st.markdown('<p class="hint">Click a name in the legend to highlight it</p>', unsafe_allow_html=True)
            pos = f_acc[f_acc["balance"] > 0]
            if pos.empty:
                st.caption("No positive balances to show.")
            else:
                leg = alt.selection_point(fields=["label"], bind="legend")
                donut = (
                    alt.Chart(pos)
                    .mark_arc(innerRadius=70, cornerRadius=4, padAngle=0.02)
                    .encode(
                        theta=alt.Theta("balance:Q"),
                        color=alt.Color("label:N", legend=alt.Legend(title=None, orient="bottom", columns=1)),
                        opacity=alt.condition(leg, alt.value(1), alt.value(0.2)),
                        tooltip=[
                            alt.Tooltip("label:N", title="Account"),
                            alt.Tooltip("balance:Q", title="Balance ₹", format=",.0f"),
                        ],
                    )
                    .add_params(leg)
                    .properties(height=320)
                )
                st.altair_chart(donut, use_container_width=True)

        st.subheader("Cash Flow Over Time")
        if f_tx.empty:
            st.caption("No transactions for these filters yet. Deposit or withdraw from **My Account**.")
        else:
            st.markdown('<p class="hint">Drag across the top chart to select a time window — the totals below update</p>', unsafe_allow_html=True)
            daily = (
                f_tx.assign(day=f_tx["date"].dt.floor("D"))
                .groupby(["day", "type"], as_index=False)["amount"]
                .sum()
            )
            brush = alt.selection_interval(encodings=["x"])
            base = alt.Chart(daily)
            top = (
                base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("day:T", title=None),
                    y=alt.Y("sum(amount):Q", title="Amount (₹)"),
                    color=type_color,
                    opacity=alt.condition(brush, alt.value(1), alt.value(0.35)),
                    tooltip=[
                        alt.Tooltip("day:T", title="Date"),
                        alt.Tooltip("type:N", title="Type"),
                        alt.Tooltip("amount:Q", title="Amount ₹", format=",.0f"),
                    ],
                )
                .add_params(brush)
                .properties(height=240)
            )
            bottom = (
                base.mark_bar(cornerRadiusEnd=4)
                .encode(
                    x=alt.X("sum(amount):Q", title="Total in selected window (₹)"),
                    y=alt.Y("type:N", title=None),
                    color=type_color,
                    tooltip=[alt.Tooltip("sum(amount):Q", title="Total ₹", format=",.0f")],
                )
                .transform_filter(brush)
                .properties(height=90)
            )
            st.altair_chart(alt.vconcat(top, bottom).resolve_scale(color="shared"), use_container_width=True)

    # ================= Accounts
    with tab_acc:
        left, right = st.columns([3, 1])
        with left:
            st.subheader("All Accounts")
            max_bal = max(float(f_acc["balance"].max()), 1.0)
            st.dataframe(
                f_acc[["accountNo", "name", "age", "phone", "email", "balance"]].sort_values("balance", ascending=False),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "accountNo": "Account No.",
                    "name": "Name",
                    "age": "Age",
                    "phone": "Phone",
                    "email": "Email",
                    "balance": st.column_config.ProgressColumn(
                        "Balance", format="₹%.0f", min_value=0, max_value=max_bal
                    ),
                },
            )
        with right:
            st.subheader("🏆 Top 3")
            medals = ["🥇", "🥈", "🥉"]
            for i, (_, r) in enumerate(f_acc.nlargest(3, "balance").iterrows()):
                st.markdown(f"{medals[i]} **{r['name']}**  \n`{r['accountNo']}` · ₹{r['balance']:,.0f}")

    # ================= Transactions
    with tab_tx:
        st.subheader("Transactions")
        if f_tx.empty:
            st.caption("No transactions match your filters.")
        else:
            show = f_tx.sort_values("date", ascending=False)[["date", "name", "accountNo", "type", "amount", "balance"]]
            st.dataframe(
                show,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "date": st.column_config.DatetimeColumn("Date", format="DD MMM YYYY, hh:mm a"),
                    "name": "Name",
                    "accountNo": "Account No.",
                    "type": "Type",
                    "amount": st.column_config.NumberColumn("Amount", format="₹%.0f"),
                    "balance": st.column_config.NumberColumn("Balance after", format="₹%.0f"),
                },
            )
            st.download_button(
                "⬇️ Download as CSV",
                show.to_csv(index=False).encode("utf-8"),
                file_name="transactions.csv",
                mime="text/csv",
            )

    # ================= Drill-down
    with tab_drill:
        label = st.selectbox("Choose an account", f_acc["label"].tolist())
        acc_row = f_acc[f_acc["label"] == label].iloc[0]
        acc_tx = tx[tx["accountNo"] == acc_row["accountNo"]].sort_values("date") if not tx.empty else tx

        a_dep = acc_tx.loc[acc_tx["type"] == "Deposit", "amount"].sum() if not acc_tx.empty else 0
        a_wd = acc_tx.loc[acc_tx["type"] == "Withdraw", "amount"].sum() if not acc_tx.empty else 0
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Balance", f"₹{acc_row['balance']:,.0f}")
        d2.metric("Deposited", f"₹{a_dep:,.0f}")
        d3.metric("Withdrawn", f"₹{a_wd:,.0f}")
        d4.metric("Transactions", len(acc_tx))

        if acc_tx.empty:
            st.caption("This account has no transactions yet.")
        else:
            line = (
                alt.Chart(acc_tx)
                .mark_line(point=alt.OverlayMarkDef(size=80, filled=True), interpolate="step-after", color="#6366f1")
                .encode(
                    x=alt.X("date:T", title=None),
                    y=alt.Y("balance:Q", title="Balance (₹)"),
                    tooltip=[
                        alt.Tooltip("date:T", title="Date", format="%d %b %Y %H:%M"),
                        alt.Tooltip("type:N", title="Type"),
                        alt.Tooltip("amount:Q", title="Amount ₹", format=",.0f"),
                        alt.Tooltip("balance:Q", title="Balance ₹", format=",.0f"),
                    ],
                )
                .properties(height=300, title="Balance history")
                .interactive()
            )
            st.altair_chart(line, use_container_width=True)
            st.caption("Scroll to zoom, drag to pan, double-click to reset.")


elif page == "➕ Create Account":
    st.title("➕ Create New Account")

    with st.form("create", clear_on_submit=False):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name")
        age = c2.number_input("Age", min_value=0, max_value=120, value=18, step=1)
        phone = c1.text_input("Phone number (10 digits)")
        email = c2.text_input("Email")
        pin = c1.text_input("4 digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create Account", type="primary")

    if submitted:
        errors = validate(name, int(age), phone.strip(), email.strip(), pin.strip())
        if errors:
            for e in errors:
                st.error(e)
        else:
            acc_no = generate_account_no(data)
            user = {
                "name": name.strip(),
                "age": int(age),
                "phone": phone.strip(),
                "email": email.strip(),
                "pin": pin.strip(),
                "accountNo": acc_no,
                "balance": 0,
                "transactions": [],
            }
            data.append(user)
            save_data(data)
            st.success("Account created successfully! 🎉")
            st.info(f"Your account number is **{acc_no}** — save it, you need it to log in.")
            st.balloons()


# ================================================================ MY ACCOUNT
elif page == "👤 My Account":
    st.title("👤 My Account")

    # ---------- login
    if not st.session_state.acc:
        with st.form("login"):
            acc_no = st.text_input("Account number")
            pin = st.text_input("PIN", type="password", max_chars=4)
            if st.form_submit_button("Login", type="primary"):
                if find_user(data, acc_no.strip(), pin.strip()):
                    st.session_state.acc = acc_no.strip()
                    st.session_state.pin = pin.strip()
                    st.rerun()
                else:
                    st.error("Invalid account number or PIN.")
        st.stop()

    user = find_user(data, st.session_state.acc, st.session_state.pin)
    if user is None:
        logout()
        st.warning("Session expired. Please log in again.")
        st.stop()

    c1, c2, c3 = st.columns(3)
    c1.metric("Account Holder", user["name"])
    c2.metric("Account No.", get_field(user, ACC_KEYS))
    c3.metric("Balance", f"₹{float(user['balance']):,.2f}")

    t_dep, t_wd, t_hist, t_det, t_upd, t_del = st.tabs(
        ["💰 Deposit", "💸 Withdraw", "📜 History", "ℹ️ Details", "✏️ Update", "🗑️ Delete"]
    )

    # ---------- deposit
    with t_dep:
        with st.form("deposit", clear_on_submit=True):
            amt = st.number_input("Amount to deposit", min_value=0.0, step=100.0)
            if st.form_submit_button("Deposit", type="primary"):
                if amt <= 0:
                    st.error("Enter an amount greater than 0.")
                else:
                    user["balance"] = float(user["balance"]) + amt
                    add_transaction(user, "Deposit", amt)
                    save_data(data)
                    st.success(f"₹{amt:,.2f} deposited.")
                    st.rerun()

    # ---------- withdraw
    with t_wd:
        with st.form("withdraw", clear_on_submit=True):
            amt = st.number_input("Amount to withdraw", min_value=0.0, step=100.0)
            if st.form_submit_button("Withdraw", type="primary"):
                if amt <= 0:
                    st.error("Enter an amount greater than 0.")
                elif amt > float(user["balance"]):
                    st.error("Insufficient balance.")
                else:
                    user["balance"] = float(user["balance"]) - amt
                    add_transaction(user, "Withdraw", amt)
                    save_data(data)
                    st.success(f"₹{amt:,.2f} withdrawn.")
                    st.rerun()

    # ---------- history
    with t_hist:
        txns = user.get("transactions", [])
        if not txns:
            st.caption("No transactions yet.")
        else:
            h = pd.DataFrame(txns)
            h["date"] = pd.to_datetime(h["date"])
            st.line_chart(h.set_index("date")["balance"])
            st.dataframe(h.sort_values("date", ascending=False), use_container_width=True, hide_index=True)

    # ---------- details
    with t_det:
        st.write(f"**Name:** {user['name']}")
        st.write(f"**Age:** {user.get('age')}")
        st.write(f"**Phone:** {get_field(user, PHONE_KEYS)}")
        st.write(f"**Email:** {user.get('email')}")
        st.write(f"**Account No:** {get_field(user, ACC_KEYS)}")
        st.write(f"**Balance:** ₹{float(user['balance']):,.2f}")

    # ---------- update
    with t_upd:
        with st.form("update"):
            new_name = st.text_input("Name", value=user["name"])
            new_phone = st.text_input("Phone", value=str(get_field(user, PHONE_KEYS, "")))
            new_email = st.text_input("Email", value=str(user.get("email", "")))
            new_pin = st.text_input("New PIN (leave blank to keep)", type="password", max_chars=4)
            if st.form_submit_button("Save changes", type="primary"):
                pin_to_check = new_pin.strip() or str(get_field(user, PIN_KEYS, ""))
                errors = validate(new_name, int(user.get("age", 18)), new_phone.strip(), new_email.strip(), pin_to_check)
                if errors:
                    for e in errors:
                        st.error(e)
                else:
                    user["name"] = new_name.strip()
                    set_field(user, PHONE_KEYS, new_phone.strip(), "phone")
                    user["email"] = new_email.strip()
                    old_pin = get_field(user, PIN_KEYS)
                    set_field(user, PIN_KEYS, int(pin_to_check) if isinstance(old_pin, int) else pin_to_check, "pin")
                    st.session_state.pin = pin_to_check
                    save_data(data)
                    st.success("Details updated.")
                    st.rerun()

    # ---------- delete
    with t_del:
        st.warning("Deleting your account is permanent.")
        confirm = st.checkbox("I understand, delete my account")
        if st.button("Delete account", type="primary", disabled=not confirm):
            data.remove(user)
            save_data(data)
            logout()
            st.success("Account deleted.")
            st.rerun()