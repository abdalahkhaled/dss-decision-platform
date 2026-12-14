"""
DSS Core Engine & Terminal Interface
------------------------------------
Implements two Decision Support System (DSS) techniques on a single
user-defined business problem:
  1. Analytic Hierarchy Process (AHP) with Consistency Ratio (CR) check
  2. Decision Analysis under Uncertainty & Risk (Payoff, EMV, Maximax,
     Maximin, Laplace, Hurwicz, Minimax Regret)

Also provides a Comparison & Recommendation Engine that explains why the
two methods agree or differ, and exports clean structured results for both
the terminal CLI and the Streamlit web interface.
"""

import numpy as np
import pandas as pd

# Configure pandas display so full tables print without column truncation
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

# Saaty's Random Index (RI) lookup table for matrix sizes n = 1..10
# Used to compute the Consistency Ratio: CR = CI / RI[n]
RI = {
    1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
}


# =====================================================================
# 1. METHOD 1: AHP (ANALYTIC HIERARCHY PROCESS) CORE LOGIC
# =====================================================================
def build_matrix(labels, judgments):
    """
    Build an n x n reciprocal pairwise comparison matrix from upper-triangle
    Saaty judgments.
      - Diagonal entries are 1.0 (a criterion compared with itself).
      - If judgment (i, j) = v, then mirror entry (j, i) = 1 / v.
    """
    n = len(labels)
    m = np.ones((n, n), dtype=float)
    for (i, j), value in judgments.items():
        m[i, j] = float(value)
        m[j, i] = 1.0 / float(value)
    return m


def ahp(matrix):
    """
    Compute priority weights and consistency metrics for a pairwise matrix:
      1. Sum each column.
      2. Normalize each cell by dividing by its column sum.
      3. Priority weight vector w = row-wise mean of the normalized matrix.
      4. Estimate principal eigenvalue lambda_max = mean((A @ w) / w).
      5. Consistency Index CI = (lambda_max - n) / (n - 1).
      6. Consistency Ratio CR = CI / RI[n]. Judgments are consistent if CR < 0.10.
    """
    m = np.asarray(matrix, dtype=float)
    n = len(m)
    col_sums = m.sum(axis=0)
    norm = m / col_sums
    w = norm.mean(axis=1)
    lmax = float((m @ w / w).mean())
    ci = (lmax - n) / (n - 1) if n > 1 else 0.0
    cr = ci / RI[n] if RI.get(n) else 0.0
    return w, lmax, ci, cr


def run_ahp(data, custom_weights=None):
    """
    Execute AHP on the user-defined problem and score all alternatives.
    Supports both:
      - 1-level flat criteria (standard user input: 2..10 criteria)
      - 2-level hierarchy (groups -> within-group criteria)
    Optional `custom_weights` dict allows sensitivity analysis (what-if sliders).
    """
    alternatives = data["locations_df"]["Alternative"].tolist()
    scores = data["scores"]

    if data.get("ahp_mode") == "2-level":
        # Level 1: Pairwise comparison among criteria groups
        groups = data["groups"]
        m_groups = build_matrix(groups, data["group_judgments"])
        w_groups, lmax_g, ci_g, cr_g = ahp(m_groups)

        level1 = {
            "labels": groups, "matrix": m_groups,
            "weights": dict(zip(groups, w_groups)),
            "lmax": lmax_g, "ci": ci_g, "cr": cr_g,
            "consistent": cr_g < 0.10,
        }

        # Level 2: Pairwise comparison within each group; global weight = group * local
        level2 = {}
        final_weights = {}
        all_consistent = cr_g < 0.10

        for name, group_weight in zip(groups, w_groups):
            crits = data["criteria"][name]
            m_in = build_matrix(crits, data["within_judgments"][name])
            w_in, lmax_in, ci_in, cr_in = ahp(m_in)
            if cr_in >= 0.10:
                all_consistent = False
            level2[name] = {
                "labels": crits, "matrix": m_in,
                "weights": dict(zip(crits, w_in)),
                "lmax": lmax_in, "ci": ci_in, "cr": cr_in,
                "consistent": cr_in < 0.10,
            }
            for criterion, share in zip(crits, w_in):
                final_weights[criterion] = float(group_weight) * float(share)

        order = [c for g in groups for c in data["criteria"][g]]
    else:
        # 1-level flat AHP (compare all criteria directly)
        crits = data["flat_criteria"]
        m = build_matrix(crits, data["flat_judgments"])
        w, lmax, ci, cr = ahp(m)
        level1 = {
            "labels": crits, "matrix": m,
            "weights": dict(zip(crits, w)),
            "lmax": lmax, "ci": ci, "cr": cr,
            "consistent": cr < 0.10,
        }
        level2 = {}
        final_weights = dict(zip(crits, [float(x) for x in w]))
        all_consistent = cr < 0.10
        order = crits

    # Apply sensitivity-adjusted weights if provided (normalized to sum to 1.0)
    if custom_weights is not None:
        total_cw = sum(custom_weights.values())
        if total_cw > 0:
            final_weights = {k: float(v) / total_cw for k, v in custom_weights.items()}

    # Weighted Scoring Model: multiply each 1-5 score by global weight, scaled to 500
    rows = []
    for alt in alternatives:
        alt_scores = scores[alt]
        contrib = {c: final_weights[c] * s * 100.0 for c, s in zip(order, alt_scores)}
        total = sum(contrib.values())
        rows.append({"Alternative": alt, **contrib, "Total (out of 500)": total})

    ranking_df = pd.DataFrame(rows).set_index("Alternative")
    ranking_df = ranking_df.sort_values("Total (out of 500)", ascending=False)
    ranking_df["Rank"] = ranking_df["Total (out of 500)"].rank(ascending=False, method="min").astype(int)

    winner = ranking_df.index[0]
    runner_up = ranking_df.index[1] if len(ranking_df) > 1 else None
    margin_gap = (
        ranking_df.loc[winner, "Total (out of 500)"] - ranking_df.loc[runner_up, "Total (out of 500)"]
        if runner_up else 0.0
    )

    return {
        "mode": data.get("ahp_mode", "1-level"),
        "level1": level1,
        "level2": level2,
        "final_weights": final_weights,
        "order": order,
        "ranking": ranking_df,
        "winner": winner,
        "runner_up": runner_up,
        "margin_gap": float(margin_gap),
        "all_consistent": all_consistent,
    }


# =====================================================================
# 2. METHOD 2: DECISION ANALYSIS (UNCERTAINTY & EMV) CORE LOGIC
# =====================================================================
def run_uncertainty_emv(data):
    """
    Build the financial Payoff Table across all demand scenarios and compute:
      - EMV (Expected Monetary Value): probability-weighted average profit
      - Maximax: optimistic criterion (best of best)
      - Maximin: pessimistic criterion (best of worst)
      - Laplace: equally likely criterion (simple row mean)
      - Hurwicz: weighted optimism alpha * best + (1 - alpha) * worst
      - Minimax Regret: minimize the maximum opportunity loss across scenarios
    """
    loc_df = data["locations_df"].dropna().copy()
    scen_df = data["scenarios_df"].dropna().copy()
    margin = float(data["margin"])
    years = int(data["years"])
    alpha = float(data["alpha"])

    # Validate inputs before running calculations
    if loc_df.empty or scen_df.empty:
        raise ValueError("Enter at least one alternative and one scenario.")
    if loc_df["Alternative"].duplicated().any() or scen_df["State"].duplicated().any():
        raise ValueError("Alternative and scenario names must be unique.")
    if (scen_df["Probability"] < 0).any() or abs(scen_df["Probability"].sum() - 1.0) > 0.001:
        raise ValueError("Probabilities must be non-negative and sum to 1.0.")

    # Compute annual net profit (Payoff) for each alternative under each scenario
    # Profit = (Revenue * Scenario% * GrossMargin%) - AnnualCost - (SetupCost / HorizonYears)
    payoff = pd.DataFrame(index=loc_df.index)
    for _, s in scen_df.iterrows():
        revenue = loc_df["Revenue"] * s["Revenue %"] / 100.0
        payoff[s["State"]] = (
            revenue * margin / 100.0
            - loc_df["Annual Cost"]
            - loc_df["Setup Cost"] / years
        )
    payoff.index = loc_df["Alternative"].values

    # Compute decision criteria under risk (EMV) and uncertainty
    p = pd.Series(scen_df["Probability"].values, index=scen_df["State"].values)
    best = payoff.max(axis=1)
    worst = payoff.min(axis=1)
    regret = payoff.max() - payoff  # Opportunity loss = column max - cell value

    results = pd.DataFrame({
        "EMV":        payoff.dot(p),
        "Maximax":    best,
        "Maximin":    worst,
        "Laplace":    payoff.mean(axis=1),
        "Hurwicz":    alpha * best + (1.0 - alpha) * worst,
        "Max Regret": regret.max(axis=1),
    })

    # Identify the winning alternative for each criterion (lowest for Max Regret, highest for others)
    winners = results.idxmax()
    winners["Max Regret"] = results["Max Regret"].idxmin()

    # Rank alternatives by EMV (descending)
    ranking = results[["EMV"]].sort_values("EMV", ascending=False).copy()
    ranking["Rank"] = ranking["EMV"].rank(ascending=False, method="min").astype(int)
    top = ranking.index[0]
    loss_states = payoff.columns[payoff.loc[top] < 0].tolist()

    return {
        "payoff": payoff,
        "regret": regret,
        "results": results,
        "winners": winners,
        "ranking": ranking,
        "winner": top,
        "loss_states": loss_states,
    }


# =====================================================================
# 3. COMPARISON & RECOMMENDATION ENGINE
# =====================================================================
def compare_techniques(ahp_res, emv_res):
    """
    Compare AHP and Uncertainty/EMV outcomes on the same problem, diagnose
    why they agree or disagree, and generate actionable recommendations.
    """
    ahp_winner = ahp_res["winner"]
    emv_winner = emv_res["winner"]
    agreed = (ahp_winner == emv_winner)

    # Merge AHP and EMV rankings + key uncertainty metrics into one comparison table
    ahp_rank = ahp_res["ranking"][["Total (out of 500)", "Rank"]].rename(
        columns={"Total (out of 500)": "AHP Score (/500)", "Rank": "AHP Rank"}
    )
    emv_rank = emv_res["ranking"][["EMV", "Rank"]].rename(
        columns={"EMV": "EMV (Profit)", "Rank": "EMV Rank"}
    )
    other_crit = emv_res["results"][["Maximax", "Maximin", "Max Regret"]]
    comp_df = ahp_rank.join(emv_rank).join(other_crit)

    # Extract top-weighted AHP criterion and conservative uncertainty winners
    sorted_weights = sorted(ahp_res["final_weights"].items(), key=lambda kv: -kv[1])
    top_crit, top_w = sorted_weights[0]
    maximin_winner = emv_res["winners"]["Maximin"]
    minimax_regret_winner = emv_res["winners"]["Max Regret"]

    # Build diagnostic explanation of agreement or disagreement
    reasons = []
    if agreed:
        reasons.append(f"Both techniques AGREE on '{ahp_winner}' as the #1 choice.")
        reasons.append(
            f"In AHP, '{ahp_winner}' scored highest ({ahp_res['ranking'].loc[ahp_winner, 'Total (out of 500)']:.1f}/500), "
            f"led by the top-weighted criterion '{top_crit}' ({top_w*100:.1f}%)."
        )
        reasons.append(
            f"In EMV, '{emv_winner}' also achieved the highest expected profit "
            f"({emv_res['results'].loc[emv_winner, 'EMV']:,.1f}) across the demand probabilities."
        )
    else:
        reasons.append(
            f"The two techniques DISAGREE: AHP recommends '{ahp_winner}', "
            f"whereas EMV recommends '{emv_winner}'."
        )
        reasons.append("Why this difference happens:")
        reasons.append(
            "  1) Scope of criteria: EMV & Uncertainty evaluate PURELY financial payoff "
            "(Revenue x Margin - Annual Cost - Setup Cost/Years) under demand probabilities, "
            "while AHP incorporates all qualitative and strategic criteria you entered."
        )
        reasons.append(
            f"  2) Weighting vs. Probabilities: In AHP, '{top_crit}' holds {top_w*100:.1f}% weight "
            f"from pairwise judgments, whereas EMV weights outcomes by scenario probabilities."
        )

    # Highlight if conservative uncertainty criteria favor a different option than EMV
    if maximin_winner != emv_winner or minimax_regret_winner != emv_winner:
        reasons.append(
            f"Risk Profile Note: Conservative uncertainty criteria (Maximin -> '{maximin_winner}', "
            f"Minimax Regret -> '{minimax_regret_winner}') differ from EMV ('{emv_winner}'), "
            f"showing a trade-off between expected profit and downside safety."
        )

    # Build final actionable recommendations
    recommendations = []
    if not ahp_res["all_consistent"]:
        recommendations.append(
            "WARNING (AHP Consistency): CR >= 0.10 detected! Revise your pairwise judgments "
            "because they contain contradictions."
        )

    if agreed:
        recommendations.append(
            f"Primary Recommendation: Select '{ahp_winner}'. Both multi-criteria (AHP) and "
            f"risk-adjusted financial (EMV) analyses confirm it as the best choice."
        )
    else:
        recommendations.append(
            f"Balanced Recommendation: Choose '{ahp_winner}' if non-financial/strategic criteria "
            f"matter most; choose '{emv_winner}' if maximizing expected financial profit is the priority."
        )

    if emv_res["loss_states"]:
        recommendations.append(
            f"Financial Risk Alert: '{emv_winner}' incurs a loss in scenario(s): "
            f"{', '.join(emv_res['loss_states'])}."
        )

    if ahp_res["margin_gap"] < 15.0 and ahp_res["runner_up"]:
        recommendations.append(
            f"Sensitivity Alert (AHP): Gap between #1 '{ahp_winner}' and #2 '{ahp_res['runner_up']}' "
            f"is only {ahp_res['margin_gap']:.1f} points. Small weight changes could flip the winner."
        )

    return {
        "agreed": agreed,
        "ahp_winner": ahp_winner,
        "emv_winner": emv_winner,
        "comparison_table": comp_df,
        "reasons": reasons,
        "recommendations": recommendations,
    }


# =====================================================================
# 4. INTERACTIVE TERMINAL INPUT COLLECTION (User-Driven Only)
# =====================================================================
def prompt_non_empty(msg):
    """Prompt until the user enters a non-empty string."""
    while True:
        val = input(msg).strip()
        if val:
            return val
        print("  Input cannot be empty. Try again.")


def prompt_int(msg, min_val=1, max_val=None):
    """Prompt until the user enters an integer within [min_val, max_val]."""
    while True:
        try:
            val = int(input(msg).strip())
            if val < min_val or (max_val is not None and val > max_val):
                raise ValueError
            return val
        except ValueError:
            hi = f" and <= {max_val}" if max_val is not None else ""
            print(f"  Please enter an integer >= {min_val}{hi}.")


def prompt_float(msg, min_val=None, max_val=None):
    """Prompt until the user enters a float within [min_val, max_val]."""
    while True:
        try:
            val = float(input(msg).strip())
            if (min_val is not None and val < min_val) or (max_val is not None and val > max_val):
                raise ValueError
            return val
        except ValueError:
            print("  Invalid number. Try again.")


def prompt_saaty(msg):
    """Prompt for a valid Saaty scale value (1/9 to 9, supports fractions like '1/3')."""
    while True:
        raw = input(msg).strip()
        try:
            if "/" in raw:
                num, den = raw.split("/", 1)
                val = float(num) / float(den)
            else:
                val = float(raw)
            if val <= 0 or val > 9 or val < 1 / 9:
                raise ValueError
            return val
        except ValueError:
            print("  Enter a Saaty value between 1/9 and 9 (e.g. 3, 5, or 1/3).")


def collect_problem_definition():
    """Step A: Collect company name, business problem, and unique alternative names."""
    print("\n" + "=" * 60)
    print("STEP A: PROBLEM DEFINITION")
    print("=" * 60)
    company = prompt_non_empty("Company / Organization Name: ")
    problem = prompt_non_empty("Business Problem to Solve: ")
    n_alts = prompt_int("Number of Alternatives (min 2): ", min_val=2)

    alternatives = []
    for i in range(n_alts):
        while True:
            name = prompt_non_empty(f"  Alternative {i+1} Name: ")
            if name not in alternatives:
                alternatives.append(name)
                break
            print("  Alternative names must be unique.")

    return {
        "company": company,
        "problem": problem,
        "alternatives": alternatives,
        "locations_df": pd.DataFrame({"Alternative": alternatives}),
        "scenarios_df": pd.DataFrame(),
        "margin": None,
        "years": None,
        "alpha": None,
        "ahp_mode": "1-level",
        "groups": [],
        "group_judgments": {},
        "criteria": {},
        "within_judgments": {},
        "flat_criteria": [],
        "flat_judgments": {},
        "scores": {},
    }


def collect_emv_inputs(data):
    """Collect financial figures and demand scenarios for Uncertainty & EMV."""
    alternatives = data["locations_df"]["Alternative"].tolist()
    print("\n" + "=" * 60)
    print("FINANCIAL & UNCERTAINTY INPUTS (for Method 2: Uncertainty & EMV)")
    print("=" * 60)
    margin = prompt_float("Gross Margin % (e.g. 35): ", min_val=0.1, max_val=100.0)
    years = prompt_int("Project / Lease Horizon (years, min 1): ", min_val=1)
    alpha = prompt_float("Hurwicz Optimism Alpha (0.0 to 1.0): ", min_val=0.0, max_val=1.0)

    alt_rows = []
    for alt in alternatives:
        print(f"\nFinancial data for '{alt}':")
        rev = prompt_float("  Expected Annual Revenue: ", min_val=0.0)
        cost = prompt_float("  Annual Fixed Cost (e.g. Rent): ", min_val=0.0)
        setup = prompt_float("  Initial Setup / Fit-out Cost: ", min_val=0.0)
        alt_rows.append({"Alternative": alt, "Revenue": rev, "Annual Cost": cost, "Setup Cost": setup})
    locations_df = pd.DataFrame(alt_rows)

    n_scen = prompt_int("\nNumber of Demand Scenarios (min 1): ", min_val=1)
    while True:
        scen_rows = []
        scen_names = set()
        for i in range(n_scen):
            print(f"\nScenario {i+1}:")
            while True:
                sname = prompt_non_empty("  State Name (e.g. High, Medium, Low): ")
                if sname not in scen_names:
                    scen_names.add(sname)
                    break
                print("  Scenario names must be unique.")
            rev_pct = prompt_float("  Revenue % in this state (e.g. 120 for 120%): ", min_val=0.0)
            prob = prompt_float("  Probability (0.0 to 1.0): ", min_val=0.0, max_val=1.0)
            scen_rows.append({"State": sname, "Revenue %": rev_pct, "Probability": prob})

        scenarios_df = pd.DataFrame(scen_rows)
        total_p = scenarios_df["Probability"].sum()
        if abs(total_p - 1.0) <= 0.001:
            break
        print(f"\nERROR: Probabilities sum to {total_p:.3f}, but MUST sum to 1.0. Please re-enter scenarios.")

    data["margin"] = margin
    data["years"] = years
    data["alpha"] = alpha
    data["locations_df"] = locations_df
    data["scenarios_df"] = scenarios_df


def collect_ahp_inputs(data):
    """Collect decision criteria, pairwise Saaty comparisons, and 1-5 scores for AHP."""
    alternatives = data["locations_df"]["Alternative"].tolist()
    print("\n" + "=" * 60)
    print("AHP CRITERIA & PAIRWISE COMPARISONS (for Method 1: AHP)")
    print("=" * 60)
    n_crit = prompt_int("Number of Decision Criteria (2 to 10): ", min_val=2, max_val=10)
    flat_criteria = []
    for i in range(n_crit):
        while True:
            cname = prompt_non_empty(f"  Criterion {i+1} Name: ")
            if cname not in flat_criteria:
                flat_criteria.append(cname)
                break
            print("  Criterion names must be unique.")

    print("\nPairwise Comparisons (Saaty Scale 1-9):")
    print("  Tip: Enter >1 if FIRST criterion is more important, or a fraction like 1/3 if SECOND is more important.")
    flat_judgments = {}
    for i in range(n_crit):
        for j in range(i + 1, n_crit):
            val = prompt_saaty(f"  {flat_criteria[i]} vs {flat_criteria[j]}: ")
            flat_judgments[(i, j)] = val

    print("\nAlternative Performance Scores (1 to 5 scale, 5 = best):")
    scores = {}
    for alt in alternatives:
        print(f"\nScores for '{alt}':")
        scores[alt] = [prompt_float(f"  {c} (1-5): ", min_val=1.0, max_val=5.0) for c in flat_criteria]

    data["ahp_mode"] = "1-level"
    data["flat_criteria"] = flat_criteria
    data["flat_judgments"] = flat_judgments
    data["scores"] = scores


def has_ahp_inputs(data):
    """Check whether AHP inputs have already been collected."""
    if data.get("ahp_mode") == "2-level":
        return bool(data.get("groups")) and bool(data.get("scores"))
    return bool(data.get("flat_criteria")) and bool(data.get("scores"))


def has_emv_inputs(data):
    """Check whether Uncertainty & EMV inputs have already been collected."""
    return (
        data.get("margin") is not None
        and not data["scenarios_df"].empty
        and "Revenue" in data["locations_df"].columns
    )


# =====================================================================
# 5. TERMINAL DISPLAY & MENU
# =====================================================================
def print_ahp_results(res):
    """Pretty-print AHP matrices, weights, consistency check, and ranking."""
    print("\n" + "=" * 60)
    print("METHOD 1: AHP (Analytic Hierarchy Process)")
    print("=" * 60)

    l1 = res["level1"]
    title = "Level 1 - Criteria Groups" if res["mode"] == "2-level" else "Criteria Pairwise Matrix"
    print(f"\n[{title}]")
    print(pd.DataFrame(l1["matrix"], index=l1["labels"], columns=l1["labels"]).round(3))
    print("Weights:", {k: round(float(v), 3) for k, v in l1["weights"].items()})
    status = "CONSISTENT" if l1["consistent"] else "REVISE (CR >= 0.10)"
    print(f"lambda_max = {l1['lmax']:.4f} | CI = {l1['ci']:.4f} | CR = {l1['cr']:.4f} -> {status}")

    if res["level2"]:
        print("\n[Level 2 - Within-Group Criteria]")
        for name, l2 in res["level2"].items():
            status2 = "CONSISTENT" if l2["consistent"] else "REVISE"
            w_str = {k: round(float(v), 3) for k, v in l2["weights"].items()}
            print(f"  {name}: weights = {w_str} | CR = {l2['cr']:.4f} ({status2})")

    print("\n[Final Global Criteria Weights]")
    for k, v in res["final_weights"].items():
        print(f"  {k:<22s}: {v:.3f} ({v*100:.1f}%)")

    print("\n[AHP Ranking (out of 500)]")
    print(res["ranking"][["Total (out of 500)", "Rank"]].round(1))

    print("\n[AHP Recommendation]")
    if not res["all_consistent"]:
        print("  WARNING: Consistency Ratio >= 0.10 detected. Review your pairwise judgments!")
    print(f"  Best Alternative: {res['winner']} (Score: {res['ranking'].loc[res['winner'], 'Total (out of 500)']:.1f}/500)")
    if res["runner_up"]:
        print(f"  Margin over #2 ({res['runner_up']}): {res['margin_gap']:.1f} points")


def print_emv_results(res):
    """Pretty-print Payoff Table, Regret Table, all 6 criteria, and EMV ranking."""
    print("\n" + "=" * 60)
    print("METHOD 2: Decision Analysis (Uncertainty & EMV)")
    print("=" * 60)

    print("\n[Payoff Table]")
    print(res["payoff"].round(1))

    print("\n[Regret (Opportunity Loss) Table]")
    print(res["regret"].round(1))

    print("\n[All Decision Criteria Results]")
    print(res["results"].round(1))

    print("\n[Best Alternative by Criterion]")
    for crit, alt in res["winners"].items():
        print(f"  {crit:<12s}: {alt}")

    print("\n[EMV Ranking]")
    print(res["ranking"].round(1))

    print("\n[EMV Recommendation]")
    top = res["winner"]
    print(f"  Best Alternative: {top} (EMV = {res['results'].loc[top, 'EMV']:,.1f})")
    if res["loss_states"]:
        print(f"  Risk Alert: '{top}' incurs a loss in scenario(s): {', '.join(res['loss_states'])}")


def print_comparison(comp):
    """Pretty-print side-by-side comparison, difference reasons, and recommendations."""
    print("\n" + "=" * 60)
    print("COMPARISON & FINAL DSS RECOMMENDATIONS")
    print("=" * 60)

    print("\n[Side-by-Side Comparison]")
    print(comp["comparison_table"].round(1))

    print("\n[Why Do the Two Methods Agree or Differ?]")
    for line in comp["reasons"]:
        print(f"  {line}")

    print("\n[Final Recommendations]")
    for rec in comp["recommendations"]:
        print(f"  * {rec}")


def execute_method(data, mode):
    """Run the selected method(s), collecting missing inputs and printing each result immediately."""
    if mode == "1":
        if not has_ahp_inputs(data):
            collect_ahp_inputs(data)
        ahp_res = run_ahp(data)
        print_ahp_results(ahp_res)

    elif mode == "2":
        if not has_emv_inputs(data):
            collect_emv_inputs(data)
        emv_res = run_uncertainty_emv(data)
        print_emv_results(emv_res)

    elif mode == "3":
        # Run Method 1 first and display its results immediately
        if not has_ahp_inputs(data):
            collect_ahp_inputs(data)
        ahp_res = run_ahp(data)
        print_ahp_results(ahp_res)

        # Run Method 2 second and display its results immediately
        if not has_emv_inputs(data):
            collect_emv_inputs(data)
        emv_res = run_uncertainty_emv(data)
        print_emv_results(emv_res)

        # Compare both methods and show final recommendations
        comp = compare_techniques(ahp_res, emv_res)
        print_comparison(comp)


def main():
    """Main terminal entry point for live user-driven DSS execution."""
    print("=" * 60)
    print("  WELCOME TO THE DECISION SUPPORT SYSTEM (DSS) PLATFORM")
    print("=" * 60)

    data = collect_problem_definition()
    print("\nWhich method would you like to apply?")
    print("1. Method 1 Only: AHP")
    print("2. Method 2 Only: Uncertainty & EMV")
    print("3. BOTH Methods & Compare")
    m_choice = input("Choose (1, 2, or 3): ").strip()
    if m_choice in ("1", "2", "3"):
        execute_method(data, m_choice)

    while True:
        print("\n" + "#" * 60)
        print(f"  DSS PLATFORM - {data['company']}")
        print(f"  Problem: {data['problem']}")
        print(f"  Alternatives: {', '.join(data['locations_df']['Alternative'].tolist())}")
        print("#" * 60)
        print("1. Run Method 1: AHP")
        print("2. Run Method 2: Uncertainty & EMV")
        print("3. Run BOTH Methods & Compare (Explanation & Recommendations)")
        print("4. Start a NEW Problem & Inputs")
        print("0. Exit")

        choice = input("\nSelect an option: ").strip()

        if choice in ("1", "2", "3"):
            try:
                execute_method(data, choice)
            except ValueError as e:
                print(f"\nInput Error: {e}")

        elif choice == "4":
            data = collect_problem_definition()
            print("\nWhich method would you like to apply?")
            print("1. Method 1 Only: AHP")
            print("2. Method 2 Only: Uncertainty & EMV")
            print("3. BOTH Methods & Compare")
            m_choice = input("Choose (1, 2, or 3): ").strip()
            if m_choice in ("1", "2", "3"):
                try:
                    execute_method(data, m_choice)
                except ValueError as e:
                    print(f"\nInput Error: {e}")

        elif choice == "0":
            print("Goodbye!")
            break

        else:
            print("Invalid option. Please choose 0-4.")


if __name__ == "__main__":
    main()
